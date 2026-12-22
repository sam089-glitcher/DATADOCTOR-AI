"""Transactional notices, one workspace webhook and user-specific email."""
from datetime import timedelta
from email.message import EmailMessage
from typing import Literal
import smtplib
import ssl
from urllib.parse import urlsplit

import httpx
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.core.config import settings
from app.models.accounts import AccountControl
from app.models.billing import Subscription
from app.models.entities import User, utcnow
from app.models.monitoring import Monitor, Scan, Incident
from app.models.notifications import Notice, Preferences
from app.models.tenancy import Membership, Workspace
from app.services.plans import as_utc, status, plan

LEVEL = {"info": 0, "warning": 1, "critical": 2}


class Options(BaseModel):
    model_config = ConfigDict(extra="forbid")
    inbox: bool = True
    email: bool = False
    webhook: bool = False
    daily: bool = False
    weekly: bool = False
    minimum: Literal["info", "warning", "critical"] = "info"
    quiet_from: int | None = Field(None, ge=0, le=23)
    quiet_until: int | None = Field(None, ge=0, le=23)

    @model_validator(mode="after")
    def hours(self):
        if (self.quiet_from is None) != (self.quiet_until is None):
            raise ValueError("Set both hours or neither.")
        return self


def options(db, uid, wid):
    row = db.get(Preferences, (uid, wid))
    return Options(**row.choices) if row else Options()


def available(db, uid, wid, role):
    account = db.get(AccountControl, uid)
    return {"email": bool(settings.smtp_host and settings.smtp_sender and account and account.verified_at),
            "webhook": bool(role == "owner" and settings.notification_hooks.get(wid))}


def enqueue(db, wid, event, severity, message, recipient=None):
    insert = pg_insert if db.get_bind().dialect.name == "postgresql" else sqlite_insert
    members = db.query(Membership).filter_by(workspace_id=wid)
    if recipient:
        members = members.filter_by(user_id=recipient)
    for member in members:
        uid = member.user_id
        pref = options(db, uid, wid)
        if LEVEL[severity] < LEVEL[pref.minimum]:
            continue
        for channel in ("inbox", "email", "webhook"):
            if not getattr(pref, channel) or (channel == "webhook" and member.role != "owner"):
                continue
            db.execute(insert(Notice).values(user_id=uid, workspace_id=wid, event=event, severity=severity,
                message=message, channel=channel, status="delivered" if channel == "inbox" else "pending",
                due=None if channel == "inbox" else utcnow()).on_conflict_do_nothing(
                    index_elements=["user_id", "workspace_id", "channel", "event"]))


def summaries(db, now):
    for ws, sub in db.query(Workspace, Subscription).join(Subscription, Workspace.organization_id == Subscription.organization_id):
        end = as_utc(sub.ends)
        days = (end.date() - now.date()).days
        if days in (7, 3, 1, 0) and end > now:
            name = "Trial" if sub.plan == "trial" else "Subscription"
            enqueue(db, ws.id, f"term:{end.isoformat()}:{days}", "warning",
                    f"{name} ends on {end:%Y-%m-%d %H:%M} UTC. Review access in Usage & subscription.")
        if now.hour < 8:
            continue
        for cadence, span in [("daily", 1), ("weekly", 7)]:
            if span == 7 and now.weekday() != 0:
                continue
            users = [p.user_id for p in db.query(Preferences).filter_by(workspace_id=ws.id) if p.choices.get(cadence)]
            if not users:
                continue
            stop = now.replace(hour=0, minute=0, second=0, microsecond=0)
            start = stop - timedelta(days=span)
            counts = dict(db.query(Scan.status, func.count()).join(Monitor).filter(
                Monitor.workspace_id == ws.id, Scan.created_at >= start, Scan.created_at < stop
            ).group_by(Scan.status).all())
            opened = db.query(Incident).join(Monitor).filter(Monitor.workspace_id == ws.id,
                Incident.first_seen >= start, Incident.first_seen < stop).count()
            for uid in users:
                enqueue(db, ws.id, f"{cadence}:{stop.date()}", "info",
                        f"{cadence.title()} health report · {span} days ending {stop:%Y-%m-%d} 00:00 UTC. "
                        f"{counts.get('success', 0)} successful scans, {counts.get('failed', 0)} failed, "
                        f"{opened} incidents opened.", uid)
    db.commit()


def send(row, user):
    if row.channel == "email":
        mail = EmailMessage()
        mail["From"], mail["To"] = settings.smtp_sender, user.email
        mail["Subject"] = "DataDoctor AI · " + row.severity
        mail["Message-ID"] = f"<{row.id}@datadoctor.local>"
        mail.set_content(row.message)
        if settings.environment == "test" and settings.smtp_host == "127.0.0.1":
            server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, local_hostname="localhost", timeout=5)
        else:
            server = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=8, context=ssl.create_default_context())
        try:
            if settings.smtp_user:
                server.login(settings.smtp_user, settings.smtp_password.get_secret_value())
            server.send_message(mail)
        finally:
            # A failed QUIT after a successful DATA response must not requeue delivered mail.
            try:
                server.quit()
            except (OSError, smtplib.SMTPException):
                server.close()
    else:
        url = settings.notification_hooks[row.workspace_id].get_secret_value()
        if urlsplit(url).scheme != "https" and not (settings.environment == "test" and urlsplit(url).hostname == "127.0.0.1"):
            raise ValueError("Use an operator-approved HTTPS destination.")
        with httpx.Client(timeout=8, follow_redirects=False, trust_env=False) as client:
            with client.stream("POST", url, headers={"Idempotency-Key": row.id}, json={
                "id": row.id, "event": row.event, "severity": row.severity, "message": row.message,
                "workspace": row.workspace_id}) as response:
                response.raise_for_status()


def deliver_one(db, now):
    row = db.query(Notice).filter(Notice.due <= now).order_by(Notice.due).with_for_update(skip_locked=True).first()
    if not row:
        return False
    uid, wid = row.user_id, row.workspace_id
    pref = options(db, uid, wid)
    member = db.get(Membership, (uid, wid))
    user = db.get(User, uid)
    sub = db.get(Subscription, db.get(Workspace, wid).organization_id)
    a, b = pref.quiet_from, pref.quiet_until
    row.due = None
    if (not member or not user.is_active or not getattr(pref, row.channel)
            or not available(db, uid, wid, member.role)[row.channel]
            or (member.role != "owner" and (status(sub) == "expired" or not plan(sub.plan)["teams"]))
            or LEVEL[row.severity] < LEVEL[pref.minimum]
            or any(row.event.startswith(c + ":") and not getattr(pref, c) for c in ["daily", "weekly"])):
        row.status, row.diagnostic = "skipped", "Access, channel availability or preferences changed."
    elif a is not None and (now.hour - a) % 24 < (b - a) % 24:
        row.due = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=(b - now.hour) % 24)
    else:
        row.attempts += 1
        try:
            send(row, user)
            row.status, row.diagnostic = "delivered", None
        except Exception as exc:
            row.diagnostic = type(exc).__name__
            if isinstance(exc, httpx.HTTPStatusError):
                row.diagnostic += f" {exc.response.status_code}"
            row.status = "failed"
            if row.attempts < 5:
                row.status = "retry"
                row.due = now + timedelta(minutes=2 ** row.attempts)
    db.commit()
    return True
