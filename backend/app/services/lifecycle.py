"""Commit object release with metadata removal. Consumers see only committed keys."""
from datetime import timedelta
import logging

from app.core.database import SessionLocal
from app.core.storage import get_storage
from app.models.entities import new_id, utcnow
from app.models.lifecycle import PendingRemoval


def enqueue(db, keys):
    batch = new_id()
    db.add_all(PendingRemoval(batch=batch, key=key) for key in set(keys))
    return batch


def drain(batch=None, limit=32):
    # Dedicated session so the caller cannot expose uncommitted deletion intents.
    with SessionLocal() as db:
        queue = db.query(PendingRemoval)
        if batch:
            queue = queue.filter_by(batch=batch)
        rows = (queue.filter(PendingRemoval.due <= utcnow()).order_by(PendingRemoval.due)
                .limit(limit).with_for_update(skip_locked=True).all())
        for row in rows:
            try:
                get_storage().delete(row.key)
            except Exception as error:
                logging.warning("Object cleanup deferred (%s)", type(error).__name__)
                row.attempts += 1
                row.due = utcnow() + timedelta(seconds=min(3600, 30 * 2 ** min(row.attempts, 7)))
            else:
                db.delete(row)
        db.commit()
        return queue.count()


def commit_removal(db, keys):
    batch = enqueue(db, keys)
    db.commit()
    try:
        return drain(batch)
    except Exception as error:
        logging.warning("Committed cleanup waiting for dispatcher (%s)", type(error).__name__)
        return len(keys)


def report_deadline():
    from app.core.config import settings
    if settings.report_retention_days:
        return utcnow() - timedelta(days=settings.report_retention_days)
    return None


def visible_reports(query):
    from app.models.entities import Report
    deadline = report_deadline()
    return query.filter(Report.created_at > deadline) if deadline else query


def expire_reports(db):
    """Opt-in only. Apply a bounded batch of the configured report policy."""
    from app.models.entities import Report
    from app.models.tenancy import DatasetScope, Audit
    deadline = report_deadline()
    if not deadline:
        return 0
    rows = (db.query(Report, DatasetScope.workspace_id).join(DatasetScope, DatasetScope.dataset_id == Report.dataset_id)
            .filter(Report.created_at <= deadline).order_by(Report.created_at)
            .limit(50).with_for_update(skip_locked=True).all())
    for report, workspace in rows:
        db.add(Audit(workspace_id=workspace, actor_id=report.user_id,
                     action="System expired report by policy", resource=report.id))
        enqueue(db, [report.storage_key])
        db.delete(report)
    db.commit()
    return len(rows)
