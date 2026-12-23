import hashlib
import secrets
from datetime import timedelta
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.lifecycle import ClosureRequest
from app.models.billing import Subscription, BillingEvent
from app.services.plans import require, as_utc
from app.models.entities import User, utcnow
from app.models.tenancy import Audit, Invitation, Membership, Organization, Workspace

router = APIRouter(tags=["workspaces"])


class Name(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=100)


class Invite(BaseModel):
    email: EmailStr
    role: Literal["administrator", "data_engineer", "analyst", "viewer"]


class Acceptance(BaseModel):
    code: str = Field(min_length=30, max_length=100)


def audit(db, user, action, resource, workspace_id=None):
    db.add(Audit(workspace_id=workspace_id or user.workspace_id, actor_id=user.id,
                 action=action, resource=resource))


def provision(db, user, name="Personal", personal=False):
    ident = user.id if personal else None
    org = Organization(id=ident, name=name, owner_id=user.id)
    db.add(org)
    db.flush()
    # Additional organizations share the initial trial window, so creation cannot reset it.
    start = utcnow() if personal else as_utc(db.get(Organization, user.id).created_at)
    db.add(Subscription(organization_id=org.id, starts=start, ends=start + timedelta(days=settings.trial_days)))
    db.add(BillingEvent(organization_id=org.id, action="Trial provisioned", plan="trial", period="trial"))
    ws = Workspace(id=ident, organization_id=org.id, name="Main")
    db.add(ws)
    db.flush()
    db.add(Membership(user_id=user.id, workspace_id=ws.id, role="owner"))
    audit(db, user, "Organization created", org.id, ws.id)
    return ws.id


@router.get("/workspaces")
def workspaces(user=Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (db.query(Workspace, Organization, Membership).select_from(Membership)
            .join(Workspace, Workspace.id == Membership.workspace_id)
            .join(Organization, Organization.id == Workspace.organization_id)
            .filter(Membership.user_id == user.id).order_by(Organization.name, Workspace.name))
    members = (db.query(User.id, User.full_name, Membership.role).join(Membership, User.id == Membership.user_id)
               .filter(Membership.workspace_id == user.workspace_id))
    events = db.query(Audit).filter_by(workspace_id=user.workspace_id).order_by(Audit.created_at.desc()).limit(30)
    return {"closure_requested": user.role == "owner" and db.get(ClosureRequest, user.organization_id) is not None,
            "operator": user.id in settings.platform_operators and user.workspace_id == user.id, "active": user.workspace_id, "role": user.role,
            "items": [{"id": w.id, "name": w.name, "organization": o.name, "organization_id": o.id,
                       "role": m.role} for w, o, m in rows],
            "members": [dict(r._mapping) for r in members],
            "events": [{"at": e.created_at, "action": e.action, "actor_id": e.actor_id, "resource": e.resource} for e in events]}


@router.post("/organizations", status_code=201)
def organization(body: Name, user=Depends(get_current_user), db: Session = Depends(get_db)):
    ident = provision(db, user, body.name)
    db.commit()
    return {"id": ident}


@router.post("/workspaces", status_code=201)
def workspace(body: Name, user=Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role != "owner":
        raise HTTPException(403, "Only the organization owner can create workspaces.")
    require(db, user.organization_id, "teams")
    require(db, user.organization_id, "workspaces")
    ws = Workspace(organization_id=user.organization_id, name=body.name)
    db.add(ws)
    try:
        db.flush()
        db.add(Membership(user_id=user.id, workspace_id=ws.id, role="owner"))
        audit(db, user, "Workspace created", ws.id, ws.id)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Choose a different workspace name.")
    return {"id": ws.id}


@router.post("/workspaces/invite", status_code=201)
def invite(body: Invite, user=Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role not in ("owner", "administrator") or (body.role == "administrator" and user.role != "owner"):
        raise HTTPException(403, "You cannot grant this role.")
    require(db, user.organization_id, "teams")
    code = secrets.token_urlsafe(32)
    db.add(Invitation(digest=hashlib.sha256(code.encode()).hexdigest(), workspace_id=user.workspace_id,
                      email=body.email.lower(), role=body.role, issuer_id=user.id, expires_at=utcnow() + timedelta(days=2)))
    audit(db, user, "Invitation created", body.role)
    db.commit()
    return {"code": code}


@router.post("/workspaces/join")
def join(body: Acceptance, user=Depends(get_current_user), db: Session = Depends(get_db)):
    inv = db.query(Invitation).filter(Invitation.digest == hashlib.sha256(body.code.encode()).hexdigest(),
                                     Invitation.email == user.email, Invitation.expires_at > utcnow()).with_for_update().first()
    if not inv:
        raise HTTPException(404, "Invitation invalid, expired or for a different account.")
    issuer = db.get(Membership, (inv.issuer_id, inv.workspace_id))
    if not issuer or issuer.role not in ("owner", "administrator") or (inv.role == "administrator" and issuer.role != "owner"):
        raise HTTPException(403, "Invitation is no longer active.")
    ident = inv.workspace_id
    require(db, db.get(Workspace, ident).organization_id, "teams")
    require(db, db.get(Workspace, ident).organization_id, "members", member_id=user.id)
    if db.get(Membership, (user.id, ident)):
        raise HTTPException(409, "You are already a member.")
    db.add(Membership(workspace_id=ident, user_id=user.id, role=inv.role))
    audit(db, user, "Member joined", inv.role, ident)
    db.delete(inv)
    db.commit()
    return {"id": ident}


@router.delete("/workspaces/members/{member_id}")
def remove(member_id: str, user=Depends(get_current_user), db: Session = Depends(get_db)):
    member = db.get(Membership, (member_id, user.workspace_id))
    if not member or member.role == "owner" or user.role != "owner":
        raise HTTPException(403, "Only an owner can remove a non-owner member.")
    db.query(Invitation).filter_by(workspace_id=user.workspace_id, issuer_id=member_id).delete()
    db.query(Invitation).filter_by(workspace_id=user.workspace_id, email=db.get(User, member_id).email).delete()
    db.delete(member)
    audit(db, user, "Member removed", member_id)
    db.commit()
    return {"removed": True}


class Closure(BaseModel):
    organization_id: str
    request: bool


@router.post("/organizations/closure")
def closure(body: Closure, user=Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role != "owner" or user.organization_id != body.organization_id:
        raise HTTPException(403, "Confirm the selected organization as its owner.")
    if user.id == user.organization_id:
        raise HTTPException(409, "Use account deletion for a personal workspace.")
    db.query(Organization).filter_by(id=user.organization_id, owner_id=user.id).with_for_update().one()
    prior = db.get(ClosureRequest, user.organization_id)
    if body.request and not prior:
        db.add(ClosureRequest(organization_id=user.organization_id, requested_by=user.id))
        audit(db, user, "Organization deletion requested", user.organization_id)
    elif not body.request and prior:
        db.delete(prior)
        audit(db, user, "Organization deletion withdrawn", user.organization_id)
    db.commit()
    return {"closure_requested": body.request}


class RoleChange(BaseModel):
    role: Literal["administrator", "data_engineer", "analyst", "viewer"]


@router.patch("/workspaces/members/{member_id}")
def change_role(member_id: str, body: RoleChange, user=Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role != "owner":
        raise HTTPException(403, "Only owners can change member roles.")
    member = db.query(Membership).filter_by(user_id=member_id, workspace_id=user.workspace_id).with_for_update().first()
    if not member or member.role == "owner":
        raise HTTPException(404, "Changeable member not found.")
    if member.role != body.role:
        require(db, user.organization_id, "teams")
        db.query(Invitation).filter_by(workspace_id=user.workspace_id, issuer_id=member_id).delete()
        audit(db, user, f"Role {member.role} to {body.role}", member_id)
        member.role = body.role
        db.commit()
    return {"role": body.role}
