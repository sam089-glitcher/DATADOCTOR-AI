"""Offline, bounded workspace cleanup for a quiesced installation.

Run as a trusted operator with the owner's recorded approval. The default is a
count-only preview. Originals, linked versions, reports and incident evidence
are never candidates. Subscription changes never trigger this program.
"""
import argparse
from datetime import timedelta
from hashlib import sha256
import json
import re

from app.core.database import SessionLocal
from app.core.storage import get_storage, LocalPrivateStorage
from app.models.entities import AnalysisJob, DatasetVersion, Report, Dataset, utcnow
from app.models.lifecycle import PendingRemoval
from app.models.tenancy import Audit, Membership, DatasetScope
from app.models.monitoring import Scan, Incident, Monitor
from app.services.lifecycle import enqueue
from app.services.plans import history_days

UUID = r"[0-9a-f-]{36}"
KEY = re.compile(rf"(reports|versions)/{UUID}/({UUID})/(?:v[0-9]+-)?{UUID}\.(?:csv|xlsx|json|pdf)(?:\.meta\.json)?")


def objects(store, older_than):
    for category in ("reports", "versions"):
        if isinstance(store, LocalPrivateStorage):
            folder = store.root / category
            if folder.is_symlink():
                continue
            for path in folder.glob("*/*/*"):
                if any(p.is_symlink() for p in (path, path.parent, path.parent.parent)):
                    continue
                if path.is_file() and path.stat().st_mtime < older_than.timestamp():
                    yield path.relative_to(store.root).as_posix()
        else:
            pages = store.client.get_paginator("list_objects_v2").paginate(Bucket=store.bucket, Prefix=category+"/")
            for page in pages:
                for item in page.get("Contents", []):
                    if item["LastModified"] < older_than:
                        yield item["Key"]


def review(db, workspace, owner, days, confirm=None):
    if not 1 <= days <= 3650:
        raise ValueError("Choose a retention window of 1 to 3650 days.")
    member = db.query(Membership).filter_by(user_id=owner, workspace_id=workspace, role="owner").first()
    if not member:
        raise ValueError("The approving owner must match the selected workspace.")
    from app.models.tenancy import Workspace
    org = db.get(Workspace, workspace).organization_id
    now = utcnow()
    before = now - timedelta(days=days)
    keep = now - timedelta(days=max(days, history_days(db, org)))
    ids = {k for k, in db.query(DatasetScope.dataset_id).filter_by(workspace_id=workspace)}
    jobs = db.query(AnalysisJob).filter(AnalysisJob.status.in_(["failed","cancelled"]),
        AnalysisJob.completed_at < before, AnalysisJob.dataset_id.in_(ids)).order_by(AnalysisJob.id).limit(100).all()
    scans = []
    for monitor in db.query(Monitor).filter_by(workspace_id=workspace, paused=True).order_by(Monitor.id):
        # Leave any monitor with incident evidence intact, including its clean comparison samples.
        if db.query(Incident.id).filter_by(monitor_id=monitor.id).first():
            continue
        rows = db.query(Scan).filter_by(monitor_id=monitor.id)
        successful = rows.filter_by(status="success").order_by(Scan.created_at)
        protected = {s.id for s in (successful.first(), successful.order_by(None).order_by(Scan.created_at.desc()).first(),
                                    rows.order_by(Scan.created_at.desc()).first()) if s}
        references = db.query(Scan.reference_id).filter(Scan.reference_id.isnot(None))
        scans.extend(rows.filter(Scan.created_at < keep, ~Scan.id.in_(references), ~Scan.id.in_(protected))
                     .order_by(Scan.id).limit(100-len(scans)).all())
        if len(scans) >= 100:
            break
    keys = []
    for key in objects(get_storage(), before):
        match = KEY.fullmatch(key)
        if not match or match[2] not in ids:
            continue
        if db.query(Dataset.id).filter_by(raw_storage_key=key).first():
            continue
        if db.query(DatasetVersion.id).filter_by(storage_key=key.removesuffix(".meta.json")).first():
            continue
        if db.query(Report.id).filter_by(storage_key=key).first() or db.query(PendingRemoval.id).filter_by(key=key).first():
            continue
        keys.append(key)
        if len(keys) >= 100:
            break
    evidence = [workspace, owner, days, sorted(j.id for j in jobs), sorted(s.id for s in scans), sorted(keys)]
    receipt = sha256(json.dumps(evidence).encode()).hexdigest()
    result = dict(jobs=len(jobs), scans=len(scans), unlinked_objects=len(keys), receipt=receipt)
    if confirm is not None:
        if confirm != receipt:
            raise ValueError("Selection changed. Review again.")
        if jobs or scans or keys:
            for row in jobs + scans:
                db.delete(row)
            enqueue(db, keys)
            db.add(Audit(workspace_id=workspace, actor_id=owner, action="Owner-approved retention batch",
                         resource=receipt))
            db.commit()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace",required=True)
    parser.add_argument("--owner",required=True)
    parser.add_argument("--days",required=True,type=int)
    parser.add_argument("--confirm",help="Apply the exact reviewed receipt after quiescing writers and backing up.")
    args = parser.parse_args()
    with SessionLocal() as db:
        print(json.dumps(review(db, args.workspace, args.owner, args.days, args.confirm)))
