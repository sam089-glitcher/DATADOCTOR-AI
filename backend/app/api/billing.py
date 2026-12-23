from typing import Literal
from pydantic import BaseModel
from app.models.commerce import PlanRequest
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.billing import BillingEvent, Subscription
from app.services.plans import as_utc, plan, status, usage, DEFAULTS

router = APIRouter(tags=["subscriptions"])


@router.get("/plans")
def prices():
    return {key: plan(key) for key in DEFAULTS}


@router.get("/subscription")
def subscription(user=Depends(get_current_user), db: Session = Depends(get_db)):
    sub = db.get(Subscription, user.organization_id)
    events = db.query(BillingEvent).filter_by(organization_id=user.organization_id).filter(BillingEvent.action != "Training request").order_by(BillingEvent.at.desc()).limit(20)
    pending = db.query(PlanRequest).filter_by(organization_id=user.organization_id, state="pending").first()
    limits, used = plan(sub.plan), usage(db, sub)
    warnings = [name for name, count, maximum in [
        ("Workspaces",used["workspaces"],limits["workspaces"]),
        ("Members",used["members"],limits["members"]),
        ("Datasets",used["datasets"],limits["datasets"]),
        ("Storage",used["stored_bytes"],limits["storage_mb"]*1024**2),
        ("Training jobs",used["training_jobs"],limits["training_jobs"]),
        ("Connections",used["sources"],limits["sources"]), ("Monitors",used["monitors"],limits["monitors"])]
        if count > 0 and count >= maximum * .8]
    return {"warnings":warnings, "pending":{"plan":pending.plan, "period":pending.period} if pending else None,
            "id": user.organization_id, "plan": sub.plan, "period": sub.period,
            "status": status(sub), "ends": as_utc(sub.ends), "usage": used, "limits": limits,
            "history": [{"plan": e.plan, "at": as_utc(e.at), "period": e.period, "action": e.action} for e in events] if user.role == "owner" else []}


@router.post("/subscription/cancel")
def cancel(user=Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role != "owner":
        raise HTTPException(403, "Only the owner may cancel.")
    sub = db.query(Subscription).filter_by(organization_id=user.organization_id).with_for_update().one()
    if not sub.cancel and status(sub) != "expired":
        db.query(PlanRequest).filter_by(organization_id=user.organization_id,state="pending").update({"state":"withdrawn"})
        sub.cancel = True
        db.add(BillingEvent(organization_id=user.organization_id, plan=sub.plan, period=sub.period,
                            action="Canceled at period end"))
        db.commit()
    return {"status": status(sub)}

class Change(BaseModel):
    plan: Literal["starter","professional","business","enterprise"] | None = None
    period: Literal["monthly","annual"] = "monthly"


@router.post("/subscription/request")
def change(body: Change, user=Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role != "owner":
        raise HTTPException(403, "Owner required.")
    org = user.organization_id
    db.query(Subscription).filter_by(organization_id=org).with_for_update().one()
    old = db.query(PlanRequest).filter_by(organization_id=org,state="pending").first()
    if old and (old.plan,old.period) == (body.plan,body.period):
        return {"pending": True}
    if old:
        old.state = "withdrawn"
    if body.plan:
        db.add(PlanRequest(organization_id=org,plan=body.plan,period=body.period))
    if old or body.plan:
        db.add(BillingEvent(organization_id=org,plan=body.plan or old.plan,period=body.period if body.plan else old.period,
                            action="Change requested" if body.plan else "Request withdrawn"))
    db.commit()
    return {"pending": bool(body.plan)}
