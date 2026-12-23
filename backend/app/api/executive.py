from collections import Counter, defaultdict
from datetime import timedelta
from statistics import mean
from typing import Literal
import math

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_user, get_owned_dataset
from app.models.entities import Dataset, utcnow
from app.models.monitoring import Monitor, Incident, Scan, Source
from app.models.tenancy import Workspace, DatasetScope, Membership
from app.services.job_runner import load_dataset_df
from app.services.plans import as_utc, require, history_days

router = APIRouter(prefix="/executive", tags=["reporting"])


def owner(user=Depends(get_current_user)):
    if user.role != "owner":
        raise HTTPException(403, "Owner access required for organization reporting.")
    return user


@router.get("")
def report(days:int=Query(30,ge=1,le=180), user=Depends(owner), db:Session=Depends(get_db)):
    require(db, user.organization_id, "advanced_reports")
    days = min(days,history_days(db, user.organization_id))
    start = utcnow()-timedelta(days=days)
    ws = db.query(Workspace.id).join(Membership).filter(Workspace.organization_id==user.organization_id,
         Membership.user_id==user.id, Membership.role=="owner")
    scores = db.query(Dataset.health_score).join(DatasetScope).filter(DatasetScope.workspace_id.in_(ws)).all()
    known = [s for s, in scores if s is not None]
    monitors = db.query(Monitor.id).filter(Monitor.workspace_id.in_(ws))
    scheduled = db.query(Monitor.source_id).filter(Monitor.workspace_id.in_(ws),Monitor.interval>0,
                                                 Monitor.paused.is_(False)).distinct().count()
    sources = db.query(Source).filter(Source.workspace_id.in_(ws)).count()
    incidents = db.query(Incident).filter(Incident.monitor_id.in_(monitors))
    opened = incidents.filter(Incident.resolved_at.is_(None)).all()
    durations = [(i.resolved_at-i.first_seen).total_seconds()/3600 for i in incidents.filter(Incident.resolved_at>=start)]
    scans = db.query(Scan).filter(Scan.monitor_id.in_(monitors),Scan.created_at>=start).order_by(Scan.created_at.desc()).limit(1001)
    by_day, problems = defaultdict(list), Counter()
    checks = passed = failed = unavailable = total = 0
    for scan in scans.yield_per(25):
        total += 1
        if total>1000:
            break
        failed += scan.status == "failed"
        if scan.summary.get("quality") is not None:
            by_day[as_utc(scan.created_at).date().isoformat()].append(scan.summary["quality"])
        for test in scan.summary.get("results",[]):
            if test["failures"] is None:
                unavailable+=1
            else:
                checks+=1
                passed+=test["failures"]==0
        problems.update(set(f["metric"] for f in scan.changes))
    return {"period_days":days,"datasets":len(scores),"profiled":len(known),
            "mean_health":round(mean(known),2) if known else None,"sources":sources,"scheduled_sources":scheduled,
            "open":len(opened),"critical":sum(any(f["severity"]=="critical" for f in i.evidence["findings"]) for i in opened),
            "resolved":len(durations),"mean_resolution_hours":round(mean(durations),2) if durations else None,
            "scans":min(total,1000),"truncated":total>1000,"failed":failed,"checks":checks,"passed":passed,
            "unavailable":unavailable,"pass_rate":round(100*passed/checks,2) if checks else None,
            "daily":[{"day":d,"score":round(mean(by_day[d]),2),"observations":len(by_day[d])} for d in sorted(by_day)],
            "recurring":[{"metric":k,"scans":v} for k,v in problems.most_common(10) if v>1]}


class Metric(BaseModel):
    model_config=ConfigDict(extra="forbid",allow_inf_nan=False)
    dataset: str
    version: str
    column: str
    operation: Literal["mean","sum","median","count","missing_pct"]
    comparison: Literal["at_least","at_most"]
    threshold: float = Field(ge=-1e15,le=1e15)


@router.post("/metric")
def metric(body:Metric, user=Depends(owner), db:Session=Depends(get_db)):
    require(db,user.organization_id,"advanced_reports")
    ds=get_owned_dataset(body.dataset,user,db)
    frame,_=load_dataset_df(db,ds,body.version)
    if body.column not in frame:
        raise HTTPException(422,"Select a column from this version.")
    s=frame[body.column]
    if body.operation=="count":
        value=int(s.count())
    elif body.operation=="missing_pct":
        value=100*float(s.isna().mean())
    else:
        if not pd.api.types.is_numeric_dtype(s) or s.dropna().empty:
            raise HTTPException(422,"Select a numeric field with observed values.")
        numeric=s.astype(float)
        value=float({"mean":numeric.mean,"sum":numeric.sum,"median":numeric.median}[body.operation]())
    if not math.isfinite(value):
        raise HTTPException(422,"Non-finite result. Check numeric inputs.")
    return {**body.model_dump(),"value":value,"observed":int(s.count()),"rows":len(s),
            "passed":value>=body.threshold if body.comparison=="at_least" else value<=body.threshold}
