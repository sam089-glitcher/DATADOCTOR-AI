"""Account lifecycle. Never return, persist in plaintext or log emailed codes."""
from datetime import timedelta
from email.message import EmailMessage
import hashlib
import logging
import secrets
import smtplib
import ssl

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field, SecretStr
from sqlalchemy.orm import Session
from app.api.workspaces import audit
from app.core.config import settings
from app.core.database import SessionLocal, get_db
from app.core.security import get_current_user, hash_password, verify_password
from app.models.accounts import AccountControl, EmailCode
from app.models.entities import User, utcnow
from app.models.tenancy import LoginSession
from app.services.plans import as_utc

router = APIRouter(tags=["accounts"])


class Email(BaseModel):
    email: EmailStr


class Code(BaseModel):
    code: SecretStr = Field(min_length=32, max_length=100)


class Reset(Code):
    password: SecretStr = Field(min_length=8, max_length=128)


class Deletion(BaseModel):
    request_deletion: bool
    password: SecretStr = Field(min_length=1, max_length=128)


def enabled():
    return bool(settings.smtp_host and settings.smtp_sender)


def send(recipient, purpose, code):
    message = EmailMessage()
    message["To"] = recipient
    message["From"] = settings.smtp_sender
    message["Subject"] = "DataDoctor AI password reset" if purpose == "reset" else "Verify your DataDoctor AI email"
    message.set_content("Enter this single-use code within 15 minutes. Ignore this email if you did not request it.\n\n" + code)
    with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=10, context=ssl.create_default_context()) as smtp:
        if settings.smtp_user:
            smtp.login(settings.smtp_user, settings.smtp_password.get_secret_value())
        smtp.send_message(message)


def issue(email, purpose):
    try:
        with SessionLocal() as db:
            user = db.query(User).filter_by(email=email, is_active=True).with_for_update().first()
            if not user:
                return
            previous = db.get(EmailCode, (user.id, purpose))
            if previous and as_utc(previous.expires_at) > utcnow() + timedelta(minutes=14):
                return
            code = secrets.token_urlsafe(32)
            db.merge(EmailCode(user_id=user.id, purpose=purpose,
                               digest=hashlib.sha256(code.encode()).hexdigest(),
                               expires_at=utcnow() + timedelta(minutes=15)))
            db.commit()
        send(email, purpose, code)
    except Exception as exc:
        logging.getLogger("datadoctor").error("Account delivery failed (%s)", type(exc).__name__)


def consume(db, body, purpose, expected_user=None):
    digest = hashlib.sha256(body.code.get_secret_value().encode()).hexdigest()
    query = db.query(EmailCode).filter(EmailCode.digest == digest, EmailCode.purpose == purpose,
                                       EmailCode.expires_at > utcnow())
    if expected_user:
        query = query.filter_by(user_id=expected_user)
    match = query.first()
    if not match or query.delete(synchronize_session=False) != 1:
        raise HTTPException(400, "Invalid or expired code.")
    return match.user_id


def queue(background, email, purpose):
    if not enabled():
        raise HTTPException(503, "Email delivery is disabled.")
    background.add_task(issue, email, purpose)
    return {"accepted": True}


@router.get("/auth/options")
def options():
    return {"email": enabled()}


@router.post("/auth/recovery", status_code=202)
def recovery(body: Email, background: BackgroundTasks):
    return queue(background, body.email.lower(), "reset")


@router.post("/auth/reset")
def reset(body: Reset, db: Session = Depends(get_db)):
    uid = consume(db, body, "reset")
    user = db.get(User, uid)
    if not user.is_active:
        raise HTTPException(400, "Invalid or expired code.")
    user.hashed_password = hash_password(body.password.get_secret_value())
    db.query(LoginSession).filter_by(user_id=uid).delete()
    audit(db, user, "Password reset", uid, uid)
    db.commit()
    return {"sign_in_required": True}


@router.get("/account")
def account(user=Depends(get_current_user), db: Session = Depends(get_db)):
    state = db.get(AccountControl, user.id)
    return {"email": enabled(), "verified": bool(state and state.verified_at),
            "deletion_requested": bool(state and state.deletion_requested_at)}


@router.post("/account/verification", status_code=202)
def verification(background: BackgroundTasks, user=Depends(get_current_user)):
    return queue(background, user.email, "verify")


@router.post("/account/verify")
def verify(body: Code, user=Depends(get_current_user), db: Session = Depends(get_db)):
    consume(db, body, "verify", user.id)
    state = db.get(AccountControl, user.id) or AccountControl(user_id=user.id)
    state.verified_at = utcnow()
    db.add(state)
    audit(db, user, "Email verified", user.id, user.id)
    db.commit()
    return {"verified": True}


@router.post("/account/deletion")
def deletion(body: Deletion, user=Depends(get_current_user), db: Session = Depends(get_db)):
    if not verify_password(body.password.get_secret_value(), user.hashed_password):
        raise HTTPException(403, "Confirm your password to change this request.")
    state = db.get(AccountControl, user.id) or AccountControl(user_id=user.id)
    state.deletion_requested_at = utcnow() if body.request_deletion else None
    db.add(state)
    audit(db, user, "Deletion requested" if body.request_deletion else "Deletion request withdrawn", user.id, user.id)
    db.commit()
    return {"deletion_requested": bool(state.deletion_requested_at)}
