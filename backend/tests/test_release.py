from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from unittest.mock import patch

from cryptography.fernet import Fernet
import pandas as pd
import pytest
from sqlalchemy.orm import Session

from app.core.config import Settings, settings
from app.core.database import SessionLocal
from app.core.storage import get_storage
from app.models.billing import Subscription
from app.models.entities import Dataset, Report, utcnow
from app.models.lifecycle import PendingRemoval
from app.services.lifecycle import drain, expire_reports
from app.services.profiling import profile_dataset
from tests.conftest import register_and_login

API = "/api/v1"


def upload(client, h):
    return client.post(API + "/datasets/upload", headers=h,
                       files={"file": ("example.csv", b"a,b\n1,2\n2,4\n")})


def test_deletion_commit_and_storage_outage(client):
    h = register_and_login(client, "rollback-release@example.com")
    ident = upload(client, h).json()["id"]
    url = API + "/datasets/" + ident
    with SessionLocal() as db:
        key = db.get(Dataset, ident).raw_storage_key
    storage = get_storage()
    with patch.object(Session, "commit", side_effect=RuntimeError("Synthetic SQL fault")):
        assert client.delete(url, headers=h).status_code == 500
    assert storage.exists(key)
    assert client.get(url + "/download", headers=h).is_success
    with patch.object(storage, "delete", side_effect=OSError("Synthetic outage")):
        assert client.delete(url, headers=h).json()["cleanup_pending"] == 1
    assert client.get(url, headers=h).status_code == 404
    with SessionLocal() as db:
        row = db.query(PendingRemoval).filter_by(key=key).one()
        assert row.attempts == 1
        row.due = utcnow() - timedelta(seconds=1)
        db.commit()
    assert drain() == 0
    assert not storage.exists(key)


def test_expiration_does_not_touch_original(client, monkeypatch):
    h = register_and_login(client, "expiration-release@example.com")
    path = API + "/datasets/" + upload(client, h).json()["id"]
    report = client.post(path + "/reports", headers=h, json={"report_type":"quality", "report_format":"json"}).json()
    download = API + "/reports/" + report["id"] + "/download"
    with SessionLocal() as db:
        record = db.get(Report, report["id"])
        key = record.storage_key
        record.created_at = utcnow() - timedelta(days=3)
        db.commit()
        assert expire_reports(db) == 0
        assert client.get(download, headers=h).is_success
        monkeypatch.setattr(settings, "report_retention_days", 2)
        assert client.get(download, headers=h).status_code == 404
        assert client.get(path + "/reports", headers=h).json() == []
        assert expire_reports(db) == 1
        assert drain() == 0
    assert not get_storage().exists(key)
    assert client.get(path + "/download", headers=h).is_success


def test_trial_and_concurrent_slots(client, monkeypatch):
    monkeypatch.setattr(settings, "trial_days", 9)
    monkeypatch.setattr(settings, "plan_overrides", {"trial":{"datasets":1, "workspaces":2, "members":1}})
    h = register_and_login(client, "limit-release@example.com")
    prices = client.get(API + "/plans").json()
    assert prices["trial"]["trial_days"] == 9
    assert [prices[name]["annual_price"] for name in ("starter","professional","business")] == [9990,29990,79990]
    org = client.get(API + "/subscription", headers=h).json()["id"]
    with SessionLocal() as db:
        sub = db.get(Subscription, org)
        assert sub.ends - sub.starts == timedelta(days=9)
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: upload(client,h).status_code, range(2)))
    assert sorted(results) == [201,402]
    assert client.post(API + "/workspaces", headers=h, json={"name":"Second"}).is_success
    assert client.post(API + "/workspaces", headers=h, json={"name":"Third"}).status_code == 402
    user = register_and_login(client, "seat-release@example.com")
    invite = client.post(API + "/workspaces/invite", headers=h,
                         json={"email":"seat-release@example.com","role":"viewer"}).json()
    assert client.post(API + "/workspaces/join", headers=user, json=invite).status_code == 402
    assert client.get(API + "/subscription", headers=h).json()["usage"]["members"] == 1


def test_closure_request_is_reversible_and_scoped(client):
    owner = register_and_login(client, "closure-release@example.com")
    org = client.post(API + "/organizations", headers=owner, json={"name":"Synthetic Org"}).json()["id"]
    h = {**owner, "X-Workspace-Id":org}
    url = API + "/organizations/closure"
    data = {"organization_id":client.get(API + "/subscription", headers=h).json()["id"], "request":True}
    assert client.post(url, headers=owner, json=data).status_code == 403
    for value in (True, False):
        data["request"] = value
        assert client.post(url, headers=h, json=data).is_success
        assert client.get(API + "/workspaces", headers=h).json()["closure_requested"] is value


def test_hosted_profile_rejects_incomplete_config():
    args = dict(environment="production", database_url="postgresql+psycopg://reader:synthetic@postgres/fixture",
                cors_origins=["https://pilot.example.com"], storage_backend="s3", s3_access_key="fixture",
                s3_secret_key="s"*32, connector_key=Fernet.generate_key().decode(), use_celery=True)
    assert Settings(**args).environment == "production"
    for change in [dict(connector_key=""),dict(storage_backend="local"),dict(use_celery=False),
                   dict(cors_origins=["https://pilot.example.com/path"]),dict(plan_overrides={"trial":{"members":-1}})]:
        with pytest.raises(ValueError):
            Settings(**{**args, **change})


def test_profile_moments_reference():
    profile = profile_dataset(pd.DataFrame({"x":[1,2,3,4,5], "z":[5,4,3,2,1]}))
    stats = profile["columns"][0]["stats"]
    for key, expected in dict(mean=3,median=3,std=2.5**.5,iqr=2,mad=1,skewness=0,kurtosis=-1.2).items():
        assert stats[key] == pytest.approx(expected, abs=0.0001)


def test_role_refresh_job_fence_and_report(client):
    from app.models.entities import AnalysisJob
    from app.core.tasks import execute_job_by_id
    owner = register_and_login(client,"r-owner@example.com")
    other = register_and_login(client,"r-member@example.com")
    uid = client.get(API + "/auth/me",headers=other).json()["id"]
    wid = client.get(API + "/workspaces",headers=owner).json()["active"]
    guest = {**other, "X-Workspace-Id":wid}
    code = client.post(API + "/workspaces/invite",headers=owner,
                       json={"email":"r-member@example.com","role":"analyst"}).json()
    assert client.post(API + "/workspaces/join",headers=other,json=code).is_success
    ds = upload(client,owner).json()
    with SessionLocal() as db:
        job = AnalysisJob(dataset_id=ds["id"],user_id=uid,job_type="profile",version_id=ds["active_version_id"])
        db.add(job)
        db.commit()
        key = job.id
    path = API + "/jobs/" + key
    assert client.post(path+"/cancel",headers=other).status_code == 404
    role_path = API + "/workspaces/members/"+uid
    assert client.patch(role_path,headers=guest,json={"role":"administrator"}).status_code == 403
    assert client.patch(role_path,headers=owner,json={"role":"viewer"}).is_success
    assert client.post(path+"/cancel",headers=guest).status_code == 403
    assert client.post(API+"/datasets/"+ds["id"]+"/profile",headers=guest,json={}).status_code == 403
    assert client.post(path+"/cancel",headers=owner).is_success
    execute_job_by_id(key)
    assert client.get(path,headers=owner).json()["status"] == "cancelled"
    assert client.post(path+"/cancel",headers=owner).status_code == 409
    pdf = client.get(API+"/demo/orders/report")
    assert pdf.content.startswith(b"%PDF") and "synthetic" in pdf.headers["content-disposition"]


def test_retention_review_is_workspace_scoped(client, monkeypatch):
    import os
    from retention_review import review
    from app.models.entities import AnalysisJob, new_id
    from app.models.monitoring import Scan, Monitor, Source

    owner = register_and_login(client, "maintenance-release@example.com")
    other = register_and_login(client, "other-maintenance@example.com")
    wid = client.get(API + "/workspaces",headers=owner).json()["active"]
    dataset = upload(client,owner).json()["id"]
    foreign = upload(client,other).json()["id"]
    storage = get_storage()
    yesterday = utcnow() - timedelta(days=200)
    keys = [f"reports/{wid}/{key}/{new_id()}.json" for key in (dataset,foreign)]
    for key in keys:
        storage.put_bytes(key,b"test")
        os.utime(storage.root / key, (yesterday.timestamp(),)*2)
    with SessionLocal() as db:
        source = Source(workspace_id=wid,name="Test",endpoint="none",credential="none")
        db.add(source)
        db.flush()
        monitor = Monitor(workspace_id=wid,source_id=source.id,relation="orders",interval=0,
                          row_limit=100,mode="fixed",threshold=.1,paused=True)
        db.add(monitor)
        db.flush()
        for i in range(3):
            db.add(Scan(monitor_id=monitor.id,created_at=yesterday+timedelta(hours=i),status="success"))
        db.add(AnalysisJob(user_id=wid,dataset_id=dataset,status="failed",job_type="profile",completed_at=yesterday))
        db.commit()
        value = review(db,wid,wid,30)
        assert [value[k] for k in ("jobs","scans","unlinked_objects")] == [1,1,1]
        with pytest.raises(ValueError):
            review(db,wid,wid,30,"wrong")
        assert storage.exists(keys[0])
        review(db,wid,wid,30,value["receipt"])
        assert drain() == 0
        assert not storage.exists(keys[0]) and storage.exists(keys[1])
        assert db.query(Scan).filter_by(monitor_id=monitor.id).count() == 2
    assert client.get(API+"/datasets/"+dataset+"/download",headers=owner).is_success
