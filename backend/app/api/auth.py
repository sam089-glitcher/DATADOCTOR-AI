from app.api.workspaces import provision
from app.models.tenancy import LoginSession
from fastapi import Request, Response, APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.core.config import settings
from app.core.database import get_db
from app.core.security import create_access_token, get_current_user, hash_password, verify_password
from app.models.entities import User
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    RetentionUpdateRequest,
    TokenResponse,
    UserOut,
)

router = APIRouter(tags=["authentication"])


def _user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        retention_days=user.retention_days,
        created_at=user.created_at,
    )


@router.post("/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")
    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        retention_days=settings.default_retention_days,
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account with this email already exists.") from None
    provision(db, user, personal=True)
    return issue_session(request, response, user, db)


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled.")
    return issue_session(request, response, user, db)


def issue_session(request, response, user, db):
    browser = request.headers.get("X-DD-Browser") == "1"
    if browser and request.headers.get("origin") not in settings.cors_origins:
        raise HTTPException(403, "Untrusted sign-in origin.")
    token = create_access_token(db, user.id)
    db.commit()
    response.headers["Cache-Control"] = "no-store"
    if browser:
        production = settings.environment == "production"
        response.set_cookie("dd_session", token, httponly=True, secure=production,
                            samesite="none" if production else "lax", path="/api/v1",
                            max_age=settings.access_token_expire_minutes * 60)
    return TokenResponse(access_token="" if browser else token, user=_user_out(user))


@router.post("/auth/logout")
def logout(response: Response, user=Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(LoginSession).filter_by(id=user.session_id).delete()
    db.commit()
    response.delete_cookie("dd_session", path="/api/v1", secure=settings.environment == "production",
                           httponly=True, samesite="none" if settings.environment == "production" else "lax")
    return {"signed_out": True}


@router.get("/auth/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return _user_out(current_user)


@router.patch("/settings/retention", response_model=UserOut)
def update_retention(
    payload: RetentionUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.retention_days = payload.retention_days
    db.commit()
    db.refresh(current_user)
    return _user_out(current_user)
