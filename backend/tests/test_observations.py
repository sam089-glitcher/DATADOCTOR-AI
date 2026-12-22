import pytest
from app.services.observations import compare, summarize
from app.api.monitoring import Rule
from app.models.monitoring import Monitor, Source, Scan, Incident
from app.monitor_worker import claim, finish, run_once
from app.core.database import SessionLocal
from app.models.entities import utcnow
from tests.conftest import register_and_login


def measurement(amount=1, n=40, region="East"):
    schema = {"amount": {"type": "int4", "nullable": True}, "area": {"type": "text", "nullable": True}}
    return summarize(schema, list(schema), [(str(amount), region)] * n, n,
                     [Rule(name="Positive", column="amount", kind="min", limit=0).model_dump()])


def test_drift_and_rules():
    base = measurement()
    now = measurement(-10, region="West")
    metrics = [c["metric"] for c in compare(now, base, .2)]
    assert len(metrics) == 3
    assert "Jensen–Shannon distance" in metrics
    assert now["results"][0]["failures"] == 40
    assert "West" not in str(now["fields"])
    assert not compare(measurement(10, 12), measurement(1, 12), .2)
    assert not compare(base, base, .2)
    with pytest.raises(ValueError):
        Rule(name="bad", kind="python", column="a")
    with pytest.raises(ValueError):
        Rule(name="bad", kind="min", column="a", limit=1, sql="SELECT")


def test_worker_leases_retries_and_recovery(client, monkeypatch):
    h = register_and_login(client, "worker@example.com")
    foreign = register_and_login(client, "other-worker@example.com")
    path = "/api/v1/monitoring"
    wid = client.get("/api/v1/workspaces", headers=h).json()["active"]
    with SessionLocal() as db:
        source = Source(workspace_id=wid, name="fixture", endpoint="test", credential="unused")
        db.add(source)
        db.flush()
        m = Monitor(workspace_id=wid, source_id=source.id, relation="orders", mode="fixed",
                    threshold=.2, interval=60, row_limit=100, due=utcnow())
        db.add(m)
        db.commit()
        key = m.id
        ticket = claim(db, key)
        assert ticket and not claim(db, key)
        finish(db, *ticket, measurement())
        finish(db, *ticket, measurement(100))
        assert db.query(Scan).filter_by(monitor_id=key).count() == 1
    control = path + "/monitors/" + key
    assert client.post(control + "/scan", headers=foreign).status_code == 404
    assert client.post(control + "/pause", headers=h).status_code == 200
    assert not run_once(key)
    assert client.post(control + "/resume", headers=h).status_code == 200
    monkeypatch.setattr("app.monitor_worker.snapshot", lambda *_: measurement(-10))
    assert run_once(key)
    client.post(control + "/scan", headers=h)
    assert run_once(key)
    r = client.get(path, headers=h).json()["monitors"][0]
    assert len(r["incidents"]) == 1 and r["incidents"][0]["occurrences"] == 2
    url = path + "/incidents/" + r["incidents"][0]["id"] + "/acknowledge"
    report = url.replace("/acknowledge", "/report")
    assert client.get(report, headers=foreign).status_code == 404
    evidence = client.get(report, headers=h).json()
    assert evidence["last_clean_scan"]["id"] == r["scans"][-1]["id"]
    assert evidence["affected_scan"]["id"] == r["scans"][0]["id"]
    assert evidence["changes_since_clean"][0]["metric"] == "Positive"
    timeline = control + "/compare"
    params = {"before": r["scans"][-1]["id"], "after": r["scans"][0]["id"]}
    assert client.get(timeline, params=params, headers=foreign).status_code == 404
    assert client.get(timeline, params=params, headers=h).json()["changes"] == evidence["changes_since_clean"]
    assert client.get(timeline, params={**params, "before": params["after"]}, headers=h).status_code == 422
    assert client.post(url, headers=foreign).status_code == 404
    assert client.post(url, headers=h).status_code == 200
    monkeypatch.setattr("app.monitor_worker.snapshot", lambda *_: measurement())
    client.post(control + "/scan", headers=h)
    assert run_once(key)
    with SessionLocal() as db:
        assert db.query(Incident).filter_by(monitor_id=key).one().resolved_at
    def fail(*_):
        raise RuntimeError("private-error")
    monkeypatch.setattr("app.monitor_worker.snapshot", fail)
    client.post(control + "/scan", headers=h)
    assert run_once(key)
    with SessionLocal() as db:
        assert db.get(Monitor, key).attempts == 1
    response = client.get(path, headers=h)
    assert "private-error" not in response.text and "unused" not in response.text
    assert response.json()["monitors"][0]["scans"][0]["status"] == "failed"
    notices = client.get("/api/v1/notifications", headers=h).json()
    assert notices["unread"] == 3
    assert notices["items"][0]["message"].startswith("Monitoring failed")
    assert notices["items"][1]["message"].startswith("Recovered")
    hist = control + "/timeline"
    assert client.get(hist, headers=foreign).status_code == 404
    history = client.get(hist, headers=h).json()
    assert len(history["items"]) == 5 and history["first_anomaly"]["id"] == r["scans"][1]["id"]
    assert client.get(hist + "?start=2025-01-01&end=2024-01-01", headers=h).status_code == 422
    assert not client.get(hist + "?end=2000-01-01", headers=h).json()["items"]
    result = client.get(timeline, params=params, headers=h).json()
    assert result["after"]["fields"]["amount"]["quartiles"] == [-10, -10, -10]
    assert result["after"]["validation"][0]["failures"] == 40
    assert "frequencies" not in str(result)
    from datetime import timedelta
    from app.core.config import settings
    monkeypatch.setattr(settings, "snapshot_history_days", 2)
    with SessionLocal() as db:
        db.get(Scan, params["before"]).created_at = utcnow() - timedelta(days=3)
        db.commit()
    assert len(client.get(hist, headers=h).json()["items"]) == 4
    assert client.get(timeline, params=params, headers=h).status_code == 404

    # A failed read and a critical rule breach are distinct alerts, even at equal severity.
    broken = measurement(-10)
    broken["results"][0]["severity"] = "critical"
    monkeypatch.setattr("app.monitor_worker.snapshot", lambda *_: broken)
    for _ in range(2):
        assert client.post(control + "/scan", headers=h).is_success
        assert run_once(key)
    notices = client.get("/api/v1/notifications", headers=h).json()
    assert notices["unread"] == 4
    assert notices["items"][0]["message"].startswith("Critical incident")


def test_extended_contracts():
    from app.services.observations import check
    sample = {"a":["1", "1", None, "5"], "b":["1", "1", "0", "2"],
              "c":["2020-01-01"], "d":["2019-01-01"]}
    def test(kind, col="a", other="b", **kw):
        rule = Rule(name=kind, column=col, kind=kind, other=other, **kw)
        return check(rule.model_dump(), sample, 4)
    assert test("less_equal") == test("unique_pair") == test("member_of") == 1
    assert test("date_before","c","d") == test("fresh_hours","c",limit=24) == 1
    assert test("required_if", allowed=["0"]) == test("row_max",limit=3) == 1
    assert test("mean_min",limit=2) == 0
    assert test("mean_max",limit=2) == 1
    with pytest.raises(ValueError):
        test("required_if",other="a")
