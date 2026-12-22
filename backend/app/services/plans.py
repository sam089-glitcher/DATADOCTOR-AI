"""Single source of truth for organization access in HTTP and worker processes."""
from datetime import timedelta, timezone
from fastapi import HTTPException
from sqlalchemy import func
from app.models.entities import Dataset, DatasetVersion, Report, utcnow
from app.models.tenancy import Workspace, DatasetScope
from app.models.monitoring import Monitor, Source
from app.models.billing import Subscription, BillingEvent
from app.core.config import settings

# Monthly INR list price, raw MiB, monitor count, training jobs per term, team, rules
DEFAULTS = {
    "trial": (0, 75, 1, 10, True, True),
    "starter": (999, 250, 0, 0, False, False),
    "professional": (2999, 1024, 5, 75, False, False),
    "business": (7999, 4096, 20, 250, True, True),
    "enterprise": (None, 10240, 50, 500, True, True),
}


def plan(name):
    limits = dict(zip(("price", "storage_mb", "monitors", "training_jobs", "teams", "rules"), DEFAULTS[name]))
    limits.update(settings.plan_overrides.get(name, {}))
    limits["advanced_reports"] = name != "starter"
    limits["sources"] = limits["monitors"]
    return limits


def as_utc(dt):
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def status(sub):
    if utcnow() < as_utc(sub.ends):
        return "canceling" if sub.cancel else "active"
    if not sub.cancel and sub.plan != "trial" and utcnow() < as_utc(sub.ends) + timedelta(days=settings.grace_days):
        return "grace"
    return "expired"


def usage(db, sub):
    ws = db.query(Workspace.id).filter_by(organization_id=sub.organization_id)
    ids = db.query(DatasetScope.dataset_id).filter(DatasetScope.workspace_id.in_(ws))
    raw = db.query(func.coalesce(func.sum(Dataset.size_bytes), 0)).filter(Dataset.id.in_(ids)).scalar()
    reports = db.query(func.coalesce(func.sum(Report.size_bytes), 0)).filter(Report.dataset_id.in_(ids)).scalar()
    size = DatasetVersion.summary_json["stored_bytes"].as_integer()
    versions, unknown = db.query(func.coalesce(func.sum(size),0),func.count()-func.count(size)).filter(
        DatasetVersion.dataset_id.in_(ids), DatasetVersion.is_original.is_(False)).one()
    return {
        "raw_bytes":raw, "stored_bytes":raw+reports+versions, "unmeasured_versions":unknown,
        "monitors": db.query(Monitor).filter(Monitor.workspace_id.in_(ws)).count(),
        "sources": db.query(Source).filter(Source.workspace_id.in_(ws)).count(),
        "training_jobs": db.query(BillingEvent).filter(BillingEvent.organization_id == sub.organization_id,
            BillingEvent.action == "Training request", BillingEvent.at >= sub.starts).count(),
    }


def require(db, org, feature=None, extra_bytes=0):
    query = db.query(Subscription).filter_by(organization_id=org)
    if feature in {"monitors", "training_jobs", "storage_mb", "sources"}:
        query = query.populate_existing().with_for_update()
    sub = query.first()
    if not sub or status(sub) == "expired":
        raise HTTPException(402, "The subscription has expired. Contact the workspace owner.")
    limits = plan(sub.plan)
    if feature and not limits.get(feature):
        raise HTTPException(402, "This feature is unavailable on the current plan.")
    if feature in {"monitors", "training_jobs", "storage_mb", "sources"}:
        used = usage(db, sub)
        if feature == "storage_mb":
            exceeded = used["stored_bytes"] + extra_bytes > limits["storage_mb"] * 1024**2
        else:
            exceeded = used[feature] >= limits[feature]
        if exceeded:
            raise HTTPException(402, "Organization usage limit reached. Review Subscription.")
    if feature == "training_jobs":
        # Commit alongside the job. Dataset deletion must not replenish compute.
        db.add(BillingEvent(organization_id=org, plan=sub.plan, period=sub.period, action="Training request"))
    return sub


def can_scan(db, org, rules=False):
    sub = db.get(Subscription, org)
    if not sub or status(sub) == "expired":
        return False
    limits = plan(sub.plan)
    if not limits["monitors"] or (rules and not limits["rules"]):
        return False
    counts = usage(db, sub)
    return all(counts[key] <= limits[key] for key in ("monitors", "sources"))


def allow_job(db, workspace_id, kind, role):
    workspace = db.get(Workspace, workspace_id)
    sub = db.get(Subscription, workspace.organization_id)
    if not sub or status(sub) == "expired":
        return False
    limits = plan(sub.plan)
    if role != "owner" and not limits["teams"]:
        return False
    if kind in {"train_baseline", "train_models"}:
        return bool(limits["training_jobs"])
    return True
