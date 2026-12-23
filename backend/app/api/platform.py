from collections import Counter
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, SecretStr
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.billing_admin import ManualProvider
from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_user, verify_password
from app.models.lifecycle import PendingRemoval, ClosureRequest
from app.models.operations import OperatorEvent
from app.models.tenancy import Organization
from app.models.accounts import AccountControl
from app.models.entities import AnalysisJob
from app.models.billing import Subscription
from app.models.commerce import PlanRequest
from app.models.monitoring import Source
from app.models.notifications import Notice
from app.services.plans import status, usage, plan, DEFAULTS

router = APIRouter(prefix="/platform",tags=["platform"])
errors = Counter()


def operator(user=Depends(get_current_user), db: Session = Depends(get_db)):
    account = db.get(AccountControl, user.id)
    if (user.id not in settings.platform_operators or user.workspace_id != user.id or
            not account or not account.verified_at):
        db.add(OperatorEvent(actor_id=user.id,action="access denied"))
        db.commit()
        raise HTTPException(403,"Verified platform operator in personal workspace required.")
    return user


@router.get("")
def overview(offset:int=Query(0,ge=0), user=Depends(operator), db: Session = Depends(get_db)):
    from app.api.router import readiness
    try:
        health = readiness()["status"]
    except HTTPException:
        health = "degraded"
    db.add(OperatorEvent(actor_id=user.id,action="view platform"))
    db.commit()
    rows = db.query(Organization,Subscription).join(Subscription,Subscription.organization_id==Organization.id).order_by(
        Organization.created_at.desc(),Organization.id).offset(offset).limit(26).all()
    deletion = db.query(AccountControl).filter(AccountControl.deletion_requested_at.isnot(None))
    return {"pending_cleanup":db.query(PendingRemoval).count(),
            "closures":[{"organization_id": c.organization_id, "at": c.requested_at}
                        for c in db.query(ClosureRequest).order_by(ClosureRequest.requested_at).limit(100)],
            "health":health,"api_errors":dict(errors),"organizations":db.query(Organization).count(),"more":len(rows)>25,
            "jobs":dict(db.query(AnalysisJob.status,func.count()).group_by(AnalysisJob.status).all()),
            "failed_jobs":[{"id":j,"kind":k,"at":at} for j,k,at in db.query(AnalysisJob.id, AnalysisJob.job_type,
                 AnalysisJob.completed_at).filter_by(status="failed").order_by(AnalysisJob.created_at.desc()).limit(20)],
            "sources":db.query(Source).count(),"unhealthy":db.query(Source).filter_by(healthy=False).count(),
            "delivery_failures":db.query(Notice).filter_by(status="failed").count(),
            "deletion_requests":[{"user":a.user_id,"at":a.deletion_requested_at} for a in deletion.limit(50)],
            "accounts":[{"id":o.id,"name":o.name,"plan":s.plan,"status":status(s),"ends":s.ends,
                         "usage":usage(db,s)} for o,s in rows[:25]],
            "pending":[{"id":p.id,"organization":p.organization_id,"plan":p.plan,"period":p.period}
                       for p in db.query(PlanRequest).filter_by(state="pending").order_by(PlanRequest.created).limit(50)],
            "plans":{k:plan(k) for k in DEFAULTS}}


class Review(BaseModel):
    password: SecretStr
    approve: bool


@router.post("/requests/{key}")
def review(key: str, body: Review, user=Depends(operator), db: Session = Depends(get_db)):
    event = OperatorEvent(actor_id=user.id, reference=key[:36], action="review denied")
    db.add(event)
    if not verify_password(body.password.get_secret_value(), user.hashed_password):
        db.commit()
        raise HTTPException(403,"Reauthentication failed.")
    org = db.query(PlanRequest.organization_id).filter_by(id=key).scalar()
    if org:
        db.query(Subscription).filter_by(organization_id=org).with_for_update().one()
    request = db.query(PlanRequest).filter_by(id=key,state="pending").with_for_update().first()
    if not request:
        db.commit()
        raise HTTPException(409,"Request is no longer pending.")
    if body.approve:
        event.action="grant requested plan"
        ManualProvider().grant(db,org,request.plan,request.period,"request-"+request.id)
    else:
        event.action="decline request"
        request.state="declined"
        db.commit()
    return {"ok":True}
