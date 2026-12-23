"""Single-process durable scheduler. Run python -m app.monitor_worker separately."""
import logging
import time
from pathlib import Path
from tempfile import gettempdir
from datetime import timedelta
from sqlalchemy import or_, update
from app.core.database import SessionLocal
from app.models.entities import new_id, utcnow
from app.models.monitoring import Source, Monitor, Scan, Incident
from app.services.notifications import enqueue
from app.services.plans import can_scan
from app.models.tenancy import Workspace
from app.services.sources import snapshot
from app.services.observations import compare

logger = logging.getLogger("datadoctor.monitor")


def claim(db, ident=None):
    now = utcnow()
    due = [Monitor.paused.is_(False), Monitor.due <= now,
           or_(Monitor.claim.is_(None), Monitor.lease_until <= now)]
    query = db.query(Monitor).filter(*due)
    if ident:
        query = query.filter(Monitor.id == ident)
    for candidate in query.order_by(Monitor.due).limit(50):
        if not can_scan(db, db.get(Workspace, candidate.workspace_id).organization_id, candidate.rules, candidate.interval):
            candidate.paused = True
            candidate.due = None
            db.commit()
            continue
        source = db.query(Source).filter_by(id=candidate.source_id).with_for_update(skip_locked=True).first()
        if not source or source.workspace_id != candidate.workspace_id:
            continue
        if db.query(Monitor).filter(Monitor.source_id == source.id, Monitor.lease_until > now).first():
            continue
        token = new_id()
        changed = db.execute(update(Monitor).where(Monitor.id == candidate.id, *due).values(
            claim=token, lease_until=now + timedelta(minutes=3)).execution_options(synchronize_session=False))
        if changed.rowcount:
            key = candidate.id
            db.commit()
            return key, token
    db.rollback()
    return None


def finish(db, monitor_id, token, result, error=None):
    m = db.query(Monitor).filter_by(id=monitor_id, claim=token).with_for_update().first()
    if not m or m.paused:
        return
    now = utcnow()
    source = db.get(Source, m.source_id)
    source.checked_at, source.healthy = now, not error
    base = db.query(Scan).filter_by(monitor_id=m.id, status="success")
    ascending = m.mode == "fixed"
    ref = base.order_by(Scan.created_at.asc() if ascending else Scan.created_at.desc()).first()
    m.claim = m.lease_until = None
    m.due = now + timedelta(minutes=m.interval) if m.interval else None
    incremental = False
    if error:
        changes = [dict(metric="Scan failed", column=None, before=None, after=error, severity="critical",
                        possible="The table, reader permissions or network may have changed.",
                        next_step="Test the connection, confirm the table and review scan limits.")]
        m.attempts += 1
        if m.attempts <= 2:
            m.due = now + timedelta(minutes=m.attempts)
        else:
            m.attempts = 0
    else:
        incremental = (result.get("window") or {}).get("kind") == "incremental"
        changes = compare(result, ref.summary if ref else None, m.threshold)
        if incremental:
            # The backlog shrinks with every bounded read. It is not a volume drift signal.
            changes = [c for c in changes if c["metric"] != "Row count" or c["column"] is not None]
            if not result["observed"]:
                changes = [c for c in changes if c["metric"] == "Schema change"]
        m.attempts = 0
    scan = Scan(monitor_id=m.id, status="failed" if error else "success", summary=result or {},
                reference_id=ref.id if ref else None, changes=changes, rules=m.rules)
    db.add(scan)
    db.flush()
    incident = db.query(Incident).filter_by(monitor_id=m.id, resolved_at=None).first()
    if changes:
        evidence = {"scan": scan.id, "reference": scan.reference_id, "findings": changes}
        critical = any(f["severity"] == "critical" for f in changes)
        previous = incident.evidence["findings"] if incident else []
        was_failure = any(f["metric"] == "Scan failed" for f in previous)
        was_critical = any(f["severity"] == "critical" for f in previous)
        # A successful read can uncover a separate critical data incident.
        if not incident or bool(error) != was_failure or (critical and not was_critical):
            label = "Monitoring failed" if error else "Critical incident" if critical else "Validation or drift incident"
            enqueue(db, m.workspace_id, "scan:" + scan.id, "critical" if critical else "warning",
                    f"{label} on {m.relation}. Open Monitoring & incidents to review {len(changes)} findings.")
        if incident:
            incident.last_seen = now
            incident.evidence = evidence
            incident.occurrences += 1
        else:
            db.add(Incident(monitor_id=m.id, evidence=evidence))
    elif incident and (not incremental or result["observed"]):
        incident.resolved_at = now
        enqueue(db, m.workspace_id, "recovery:" + incident.id, "info",
                f"Recovered on {m.relation}. The latest scan passed after {incident.occurrences} affected scans.")
    db.commit()


def run_once(ident=None):
    with SessionLocal() as db:
        ticket = claim(db, ident)
        if not ticket:
            return False
        m = db.get(Monitor, ticket[0])
        source = db.get(Source, m.source_id)
        last = db.query(Scan).filter_by(monitor_id=m.id, status="success").order_by(Scan.created_at.desc()).first()
        m.previous_window = (last.summary.get("window") if last else None) or {}
        db.expunge_all()
        db.rollback()
    try:
        result = snapshot(source, m)
        error = None
    except Exception as exc:
        logger.warning("Source scan failed (%s)", type(exc).__name__)
        result, error = None, "Source unavailable or scan limit reached"
    with SessionLocal() as db:
        finish(db, *ticket, result, error)
    return True


if __name__ == "__main__":
    next_recovery = 0
    while True:
        try:
            if time.monotonic() >= next_recovery:
                from app.core.tasks import recover_jobs
                next_recovery = time.monotonic() + 60
                recover_jobs()
            (Path(gettempdir()) / "dd-monitor").touch()
            if not run_once():
                time.sleep(5)
        except Exception as exc:
            logger.error("Monitor worker iteration failed (%s)", type(exc).__name__)
            time.sleep(10)
