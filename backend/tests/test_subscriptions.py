from datetime import timedelta

import pytest

from app.billing_admin import ManualProvider
from app.core.config import settings
from app.core.database import SessionLocal
from app.models.billing import Subscription
from app.models.entities import utcnow
from app.models.monitoring import Monitor, Source
from app.monitor_worker import claim
from app.services.plans import require
from tests.conftest import register_and_login

API = "/api/v1"


def test_terms_entitlements_and_expiration(client, monkeypatch):
    h = register_and_login(client, "billing@example.com")

    def read():
        return client.get(API + "/subscription", headers=h).json()

    org = read()["id"]
    assert read()["plan"] == "trial"
    assert client.get(API + "/plans").json()["professional"]["price"] == 2999
    with SessionLocal() as db:
        with pytest.raises(ValueError):
            ManualProvider(simulate=True)
        monkeypatch.setattr(settings, "environment", "development")
        provider = ManualProvider(simulate=True)
        provider.grant(db, org, "starter", "annual")
        sub = db.get(Subscription, org)
        assert (sub.ends - sub.starts).days in {365, 366}
        assert client.post(API + "/workspaces", json={"name": "Over quota"}, headers=h).status_code == 402
        assert client.post(API + "/datasets/x/models/train", headers=h, json={}).status_code == 402
        provider.grant(db, org, "business", "monthly")
        assert read()["limits"]["teams"]
        sub.ends = utcnow() - timedelta(hours=3)
        db.commit()
        assert read()["status"] == "grace"
        assert client.post(API + "/subscription/cancel", headers=h).json()["status"] == "expired"
        assert client.post(API + "/datasets/upload", headers=h,
                           files={"file": ("x.csv", b"a,b\n1,2")}).status_code == 402
        assert client.get(API + "/datasets", headers=h).status_code == 200
        assert len(read()["history"]) == 4
        monkeypatch.setattr(settings, "environment", "production")
        with pytest.raises(ValueError):
            ManualProvider(simulate=True)


def test_quota_and_scan_downgrade(client, monkeypatch):
    h = register_and_login(client, "quotas@example.com")
    org = client.get(API + "/subscription", headers=h).json()["id"]
    monkeypatch.setattr(settings, "plan_overrides", {"trial": {"training_jobs": 1}})
    with SessionLocal() as db:
        require(db, org, "training_jobs")
        source = Source(name="Demo", workspace_id=org, endpoint="demo", credential="unused")
        db.add(source)
        db.flush()
        monitor = Monitor(source_id=source.id, workspace_id=org, relation="orders", mode="fixed",
                          interval=15, row_limit=100, threshold=.2, due=utcnow())
        db.add(monitor)
        db.commit()
        assert client.post(API + "/datasets/x/train-baseline", headers=h, json={}).status_code == 402
        assert client.post(API + "/monitoring/monitors", headers=h,
                           json={"source_id": source.id, "relation": "table2"}).status_code == 402
        assert client.get(API + "/monitoring/summary", headers=h).json()["scheduled"] == 1
        ManualProvider().grant(db, org, "starter", "monthly")
        key = monitor.id
        assert not claim(db, key)
        db.refresh(monitor)
        assert monitor.paused
        assert client.post(f"{API}/monitoring/monitors/{key}/resume", headers=h).status_code == 402
        assert client.post(f"{API}/monitoring/sources/{source.id}/discover", headers=h).status_code == 402

def test_change_request_and_replayed_grant(client):
    h = register_and_login(client, "request@example.com")
    url = API + "/subscription"
    org = client.get(url,headers=h).json()["id"]
    body = {"plan":"business","period":"annual"}
    for _ in range(2):
        assert client.post(url+"/request",headers=h,json=body).is_success
    before = client.get(url,headers=h).json()
    assert before["pending"] == body and before["plan"] == "trial"
    with SessionLocal() as db:
        provider = ManualProvider()
        assert provider.grant(db,org,"business","annual","fixture-1")
        assert not provider.grant(db,org,"business","annual","fixture-1")
        with pytest.raises(ValueError):
            provider.grant(db,org,"starter","monthly","fixture-1")
    after = client.get(url,headers=h).json()
    assert after["pending"] is None and after["period"] == "annual" and len(after["history"]) == 3
    assert client.post(url+"/request",headers=h,json={"plan":"starter"}).is_success
    assert not client.post(url+"/request",headers=h,json={}).json()["pending"]
