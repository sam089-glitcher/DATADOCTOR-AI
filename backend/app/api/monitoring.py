from datetime import date, datetime, time, timedelta, timezone
from typing import Literal
from fastapi import Query
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator
from sqlalchemy.orm import Session
from sqlalchemy import String, cast
from app.services.lifecycle import visible_reports
from app.services.observations import compare
from sqlalchemy.exc import IntegrityError
from app.api.workspaces import audit
from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.entities import utcnow
from app.models.contracts import RuleVersion
from app.models.monitoring import Source, Monitor, Scan, Incident
from app.services.plans import require, can_scan, history_days, plan
from app.services.postgres_source import credentials
from app.services.sources import catalog, endpoints

router = APIRouter(prefix="/monitoring", tags=["monitoring"])


class Connection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=100)
    endpoint: str = Field(min_length=1, max_length=80)
    password: SecretStr | None = Field(None, min_length=1, max_length=512)


class Rule(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=80)
    kind: Literal["not_null", "unique", "min", "max", "allowed", "missing_pct", "row_min", "row_max",
                  "required_if", "less_equal", "date_before", "unique_pair", "member_of", "fresh_hours",
                  "mean_min", "mean_max"]
    other: str = Field(default="", max_length=128)
    column: str = Field(default="", max_length=128)
    limit: float | None = None
    allowed: list[str] = Field(default_factory=list, max_length=50)
    active: bool = True
    severity: Literal["warning", "critical"] = "warning"

    @model_validator(mode="after")
    def valid(self):
        if self.kind in {"min", "max", "missing_pct", "row_min", "row_max", "mean_min", "mean_max", "fresh_hours"} and self.limit is None:
            raise ValueError("This check needs a limit.")
        if self.kind == "missing_pct" and not 0 <= self.limit <= 100:
            raise ValueError("Missing percentage must be 0 to 100.")
        if self.kind in {"less_equal", "date_before", "required_if", "unique_pair", "member_of"} and (
                not self.other or self.column == self.other):
            raise ValueError("Choose two different columns.")
        if self.kind == "fresh_hours" and not 0 < self.limit <= 87600:
            raise ValueError("Use positive hours up to ten years.")
        if self.kind in {"row_min", "row_max"} and (self.limit < 0 or not self.limit.is_integer()):
            raise ValueError("Row count must be a nonnegative integer.")
        if (self.kind in {"allowed", "required_if"} and not self.allowed) or any(len(s) > 256 for s in self.allowed):
            raise ValueError("Supply up to 50 allowed values, each at most 256 characters.")
        return self


class Schedule(BaseModel):
    source_id: str
    relation: str = Field(min_length=1, max_length=128)
    interval: int = Field(default=1440, ge=0, le=43200)
    row_limit: int = Field(default=500, ge=1, le=2000)
    mode: Literal["fixed", "rolling"] = "fixed"
    threshold: float = Field(default=.2, gt=0, le=1, allow_inf_nan=False)
    rules: list[Rule] = Field(default_factory=list, max_length=25)


def operator(user=Depends(get_current_user)):
    if user.role not in {"owner", "administrator", "data_engineer"}:
        raise HTTPException(403, "Only engineers and workspace administrators can configure sources.")
    return user


def scoped(db, model, key, user):
    row = db.query(model).filter_by(id=key, workspace_id=user.workspace_id).first()
    if not row:
        raise HTTPException(404, "Resource unavailable in this workspace.")
    return row


def check_source(source):
    try:
        return catalog(source)
    except Exception:
        raise HTTPException(422, "Cannot read this source. Check the endpoint, reader privileges, password and schema limits.") from None


def save(db):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A matching configuration already exists or is in use.")


@router.get("/summary")
def summary(user=Depends(get_current_user), db: Session = Depends(get_db)):
    active = db.query(Monitor).filter_by(workspace_id=user.workspace_id, paused=False)
    incidents = db.query(Incident).join(Monitor).filter(Monitor.workspace_id == user.workspace_id,
                                                      Incident.resolved_at.is_(None)).all()
    from app.models.entities import Dataset, Report
    from app.models.tenancy import DatasetScope
    ids = db.query(DatasetScope.dataset_id).filter_by(workspace_id=user.workspace_id)
    progress = {
        "connected": db.query(Source.id).filter_by(workspace_id=user.workspace_id).first() is not None,
        "diagnosed": db.query(Dataset.id).filter(Dataset.id.in_(ids), Dataset.health_score.isnot(None)).first() is not None
                     or db.query(Scan.id).join(Monitor).filter(Monitor.workspace_id == user.workspace_id,
                                                               Scan.status == "success").first() is not None,
        "rule": any(rule.get("active", True) for rules, in active.with_entities(Monitor.rules) for rule in rules),
        "report": visible_reports(db.query(Report.id)).filter(Report.dataset_id.in_(ids)).first() is not None,
    }
    latest_status = (db.query(Scan.status).filter(Scan.monitor_id == Monitor.id)
                     .order_by(Scan.created_at.desc(), Scan.id.desc()).limit(1).correlate(Monitor).scalar_subquery())
    return {"sources": db.query(Source).filter_by(workspace_id=user.workspace_id).count(),
            "awaiting_scan": active.filter(latest_status.is_(None)).count(),
            "failed_scans": active.filter(latest_status == "failed").count(),
            "progress": progress, "enabled": active.count(), "scheduled": active.filter(Monitor.interval > 0).count(),
            "open": len(incidents), "unacknowledged": sum(i.acknowledged_by is None for i in incidents),
            "critical": sum(any(f["severity"] == "critical" for f in i.evidence["findings"]) for i in incidents)}


@router.get("")
def overview(user=Depends(get_current_user), db: Session = Depends(get_db)):
    sources = db.query(Source).filter_by(workspace_id=user.workspace_id).all()
    monitors = db.query(Monitor).filter_by(workspace_id=user.workspace_id).all()
    items = []
    window_start = cutoff(db, user)
    for m in monitors:
        scans = db.query(Scan).filter_by(monitor_id=m.id).filter(Scan.created_at >= window_start).order_by(Scan.created_at.desc()).limit(30).all()
        incidents = db.query(Incident).filter_by(monitor_id=m.id).order_by(Incident.first_seen.desc()).limit(20)
        items.append({"id": m.id, "source_id": m.source_id, "relation": m.relation, "mode": m.mode,
                      "interval": m.interval, "row_limit": m.row_limit, "threshold": m.threshold, "rules": m.rules,
                      "paused": m.paused, "running": bool(m.claim), "due": m.due,
                      "scans": [{"id": s.id, "at": s.created_at, "status": s.status, "reference": s.reference_id,
                                 "changes": s.changes, **{k: s.summary.get(k) for k in
                                 ("quality", "rows", "observed", "duplicates", "sampled", "results", "window")}} for s in scans],
                      "incidents": [{"id": i.id, "first": i.first_seen, "last": i.last_seen,
                                     "acknowledged": bool(i.acknowledged_by), "resolved": i.resolved_at,
                                     "occurrences": i.occurrences, **i.evidence} for i in incidents]})
    aliases = {k: v for k, v in endpoints(user.workspace_id).items() if settings.connector_key or v == "File"}
    return {"endpoints": list(aliases), "engines": aliases,
            "sources": [{"id": s.id, "name": s.name, "endpoint": s.endpoint, "healthy": s.healthy,
                         "checked_at": s.checked_at} for s in sources], "monitors": items}


def snapshot_info(scan):
    if not scan:
        return None
    return {"id": scan.id, "at": scan.created_at, "status": scan.status,
            **{key: scan.summary.get(key) for key in ("rows", "observed", "duplicates", "quality", "sampled", "window")}}


@router.get("/incidents/{key}/report")
def autopsy(key: str, user=Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.query(Incident, Monitor).join(Monitor).filter(Monitor.workspace_id == user.workspace_id,
                                                        Incident.id == key).first()
    if not row:
        raise HTTPException(404, "Incident unavailable.")
    incident, monitor = row
    evidence = incident.evidence
    scans = db.query(Scan).filter_by(monitor_id=monitor.id)
    latest = scans.filter_by(id=evidence["scan"]).one()
    healthy = scans.filter(Scan.created_at < incident.first_seen, Scan.status == "success",
                           cast(Scan.changes, String) == "[]").order_by(Scan.created_at.desc()).first()
    live_changes = compare(latest.summary, healthy.summary, monitor.threshold) if (
        healthy and latest.status == "success") else None
    return {"table": monitor.relation, "source": scoped(db, Source, monitor.source_id, user).name,
            "first_seen": incident.first_seen, "last_seen": incident.last_seen, "resolved": incident.resolved_at,
            "occurrences": incident.occurrences, "acknowledged": bool(incident.acknowledged_by),
            "reference_mode": monitor.mode, "reference_id": latest.reference_id, "threshold": monitor.threshold,
            "affected_scan": snapshot_info(latest), "last_clean_scan": snapshot_info(healthy),
            "changes_since_clean": live_changes, "findings": evidence["findings"],
            "scope": "Exact count within the configured scan scope. Other checks use bounded rows and supported fields. Causes are hypotheses."}


def cutoff(db, user):
    return utcnow() - timedelta(days=history_days(db, user.organization_id))


@router.get("/monitors/{key}/forecast")
def projection(key: str, user=Depends(get_current_user), db: Session = Depends(get_db)):
    from app.services.forecast import forecast
    scoped(db, Monitor, key, user)
    rows = db.query(Scan).filter(Scan.monitor_id == key, Scan.created_at >= cutoff(db, user)).order_by(
        Scan.created_at.desc()).limit(60).all()
    return forecast(rows[::-1])


@router.get("/monitors/{key}/timeline")
def timeline(key: str, start: date | None = None, end: date | None = None, offset: int = Query(0, ge=0),
             user=Depends(get_current_user), db: Session = Depends(get_db)):
    scoped(db, Monitor, key, user)
    if start and end and start > end:
        raise HTTPException(422, "The end date must be on or after the start date.")
    query = db.query(Scan).filter(Scan.monitor_id == key, Scan.created_at >= cutoff(db, user))
    if start:
        query = query.filter(Scan.created_at >= datetime.combine(start, time.min, timezone.utc))
    if end:
        query = query.filter(Scan.created_at <= datetime.combine(end, time.max, timezone.utc))
    first = query.filter(cast(Scan.changes, String) != "[]").order_by(Scan.created_at, Scan.id).first()
    scans = query.order_by(Scan.created_at.desc(), Scan.id).offset(offset).limit(51).all()
    return {"first_anomaly": snapshot_info(first), "days": history_days(db, user.organization_id), "more": len(scans) > 50,
            "items": [{**snapshot_info(s), "findings": len(s.changes),
                       "critical": any(f["severity"] == "critical" for f in s.changes),
                       "failed_rules": sum(r["failures"] != 0 for r in s.summary.get("results", []))}
                      for s in scans[:50]]}


def details(scan):
    fields = {}
    for name, schema in scan.summary["schema"].items():
        stats = scan.summary["fields"].get(name, {})
        q = stats.get("quantiles")
        fields[name] = {"schema": schema, "missing_fraction": stats.get("missing"),
                        "distinct": stats.get("cardinality"), "valid": stats.get("n"),
                        "quartiles": [q[i] for i in (25, 50, 75)] if q else None}
    return {**snapshot_info(scan), "fields": fields, "validation": [
        {k: result.get(k) for k in ("name", "column", "kind", "failures", "severity")}
        for result in scan.summary["results"]]}


@router.get("/monitors/{key}/compare")
def compare_scans(key: str, before: str, after: str, user=Depends(get_current_user), db: Session = Depends(get_db)):
    monitor = scoped(db, Monitor, key, user)
    scans = db.query(Scan).filter_by(monitor_id=key, status="success").filter(Scan.created_at >= cutoff(db, user))
    left, right = (scans.filter_by(id=ident).first() for ident in (before, after))
    if not left or not right:
        raise HTTPException(404, "Select two successful scans from this monitor.")
    if left.created_at >= right.created_at:
        raise HTTPException(422, "Select the earlier scan as the reference.")
    return {"before": details(left), "after": details(right), "monitor": key, "relation": monitor.relation,
            "scope": "Metadata only. Counts cover the configured scan scope. Statistics and rules may use bounded samples. No row restoration.",
            "rules_changed": left.rules != right.rules,
            "changes": compare(right.summary, left.summary, monitor.threshold)}


@router.post("/sources", status_code=201)
def add(body: Connection, user=Depends(operator), db: Session = Depends(get_db)):
    engine = endpoints(user.workspace_id).get(body.endpoint)
    if not engine or (engine != "File" and (not body.password or not settings.connector_key)):
        raise HTTPException(422, "Choose an approved source endpoint.")
    if not body.name.strip():
        raise HTTPException(422, "Choose a connection name.")
    require(db, user.organization_id, "sources")
    source = Source(workspace_id=user.workspace_id, name=body.name.strip(), endpoint=body.endpoint,
                    credential="file" if engine == "File" else credentials().encrypt(body.password.get_secret_value().encode()).decode())
    tables = check_source(source)
    db.add(source)
    audit(db, user, "Source connected", body.endpoint)
    save(db)
    return {"id": source.id, "tables": tables}


@router.post("/sources/{key}/discover")
def discover(key: str, user=Depends(operator), db: Session = Depends(get_db)):
    source = scoped(db, Source, key, user)
    if not can_scan(db, user.organization_id):
        raise HTTPException(402, "Connection access exceeds the current plan.")
    source.checked_at = utcnow()
    try:
        tables = check_source(source)
    except HTTPException:
        source.healthy = False
        db.commit()
        raise
    source.healthy = True
    db.commit()
    return {"tables": tables}


@router.delete("/sources/{key}")
def remove(key: str, user=Depends(operator), db: Session = Depends(get_db)):
    source = scoped(db, Source, key, user)
    if db.query(Monitor).filter_by(source_id=key).first():
        raise HTTPException(409, "Remove associated monitors first.")
    db.delete(source)
    audit(db, user, "Source disconnected", key)
    save(db)
    return {"removed": True}


def valid_columns(table, rules):
    return table and all((r.kind in {"row_min","row_max"} or r.column in table["columns"])
                         and (not r.other or r.other in table["columns"]) for r in rules)


class Contract(BaseModel):
    rules: list[Rule] = Field(max_length=25)
    revision: int = Field(ge=1)


@router.get("/monitors/{key}/rules")
def revisions(key: str, user=Depends(operator), db: Session = Depends(get_db)):
    m = scoped(db, Monitor, key, user)
    versions = db.query(RuleVersion).filter_by(monitor_id=key).order_by(RuleVersion.revision.desc()).limit(20)
    return [{"revision": r.revision, "rules": r.rules, "at": r.at} for r in versions] or [
            {"revision": 1, "rules":m.rules, "at":None}]


@router.post("/validate/{key}")
def test_contract(key: str, body: Contract, user=Depends(operator), db: Session = Depends(get_db)):
    from types import SimpleNamespace
    from app.services.sources import snapshot
    m = scoped(db, Monitor, key, user)
    require(db, user.organization_id, "rules")
    source = scoped(db, Source, m.source_id, user)
    if not valid_columns(check_source(source).get(m.relation), body.rules):
        raise HTTPException(422, "Check rule columns.")
    last = db.query(Scan).filter_by(monitor_id=key, status="success").order_by(Scan.created_at.desc()).first()
    trial = SimpleNamespace(relation=m.relation, row_limit=m.row_limit, rules=[r.model_dump() for r in body.rules],
                            previous_window=(last.summary.get("window") if last else None) or {})
    try:
        result = snapshot(source, trial)
    except Exception:
        raise HTTPException(422, "Could not test these rules on the source.") from None
    return {"observed":result["observed"], "results":result["results"]}


@router.put("/monitors/{key}/rules")
def replace_rules(key: str, body: Contract, user=Depends(operator), db: Session = Depends(get_db)):
    require(db, user.organization_id, "rules")
    m = scoped(db, Monitor, key, user)
    if not valid_columns(check_source(scoped(db, Source, m.source_id, user)).get(m.relation), body.rules):
        raise HTTPException(422, "Check rule columns.")
    m = db.query(Monitor).filter_by(id=key, workspace_id=user.workspace_id).populate_existing().with_for_update().one()
    versions = revisions(key, user, db)
    if m.claim or versions[0]["revision"] != body.revision:
        raise HTTPException(409, "Scan active or rules changed. Refresh before saving.")
    if not versions[0]["at"]:
        db.add(RuleVersion(monitor_id=key, revision=1, rules=m.rules))
    m.rules = [r.model_dump() for r in body.rules]
    db.add(RuleVersion(monitor_id=key, revision=body.revision+1, rules=m.rules, actor_id=user.id))
    audit(db, user, "Validation rules revised", key)
    save(db)
    return {"revision":body.revision+1}


@router.post("/monitors", status_code=201)
def schedule(body: Schedule, user=Depends(operator), db: Session = Depends(get_db)):
    if 0 < body.interval < 15:
        raise HTTPException(422, "Use manual scheduling or at least 15 minutes.")
    sub = require(db, user.organization_id, "monitors")
    minimum = plan(sub.plan)["min_interval"]
    if 0 < body.interval < minimum:
        raise HTTPException(402, f"Minimum plan interval is {minimum} minutes.")
    if body.rules:
        require(db, user.organization_id, "rules")
    source = scoped(db, Source, body.source_id, user)
    table = check_source(source).get(body.relation)
    if not valid_columns(table, body.rules):
        raise HTTPException(422, "Choose an available table and rule columns.")
    m = Monitor(workspace_id=user.workspace_id, due=utcnow(), **body.model_dump())
    db.add(m)
    audit(db, user, "Monitor scheduled", body.source_id)
    save(db)
    return {"id": m.id}


@router.post("/monitors/{key}/{action}")
def control(key: str, action: Literal["scan", "pause", "resume"], user=Depends(operator), db: Session = Depends(get_db)):
    m = scoped(db, Monitor, key, user)
    if action == "pause":
        m.paused = True
        m.due = m.claim = m.lease_until = None
    else:
        if not can_scan(db, user.organization_id, m.rules, m.interval):
            raise HTTPException(402, "This monitor exceeds your plan limits. Review Subscription.")
        if m.claim or (action == "scan" and m.paused):
            raise HTTPException(409, "Wait for the current run or resume this monitor.")
        m.paused, m.due, m.attempts = False, utcnow(), 0
    audit(db, user, "Monitor " + action, key)
    db.commit()
    return {"due": m.due, "paused": m.paused}


@router.delete("/monitors/{key}")
def remove_monitor(key: str, user=Depends(operator), db: Session = Depends(get_db)):
    m = scoped(db, Monitor, key, user)
    if not m.paused:
        raise HTTPException(409, "Pause the monitor before removing it.")
    db.delete(m)
    audit(db, user, "Monitor removed", key)
    db.commit()
    return {"removed": True}


@router.post("/incidents/{key}/acknowledge")
def acknowledge(key: str, user=Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role == "viewer":
        raise HTTPException(403, "Viewer access is read-only.")
    incident = db.query(Incident).join(Monitor).filter(Monitor.workspace_id == user.workspace_id,
                        Incident.id == key, Incident.resolved_at.is_(None)).first()
    if not incident:
        raise HTTPException(404, "Open incident unavailable.")
    if not incident.acknowledged_by:
        incident.acknowledged_by = user.id
        audit(db, user, "Incident acknowledged", key)
        db.commit()
    return {"acknowledged": True}
