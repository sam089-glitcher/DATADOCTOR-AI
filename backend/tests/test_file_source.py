import pytest
import pandas as pd
from app.core.config import settings
from app.monitor_worker import run_once
from tests.conftest import register_and_login


@pytest.mark.parametrize("ext", ["csv", "xlsx"])
def test_scheduled_file_measurements(client, monkeypatch, tmp_path, ext):
    h = register_and_login(client, f"{ext}@example.com")
    wid = client.get("/api/v1/workspaces", headers=h).json()["active"]
    path = tmp_path / ("batch." + ext)
    def write(values):
        df = pd.DataFrame({"amount": values, "private": "sensitive"})
        (df.to_csv if ext == "csv" else df.to_excel)(path, index=False)
    write([1, 2, 3])
    monkeypatch.setattr(settings, "file_sources", {"batch": {"workspace":wid, "path":str(path), "exclude":["private"]}})
    base = "/api/v1/monitoring"
    assert client.get(base, headers=h).json()["engines"]["batch"] == "File"
    source = client.post(base + "/sources", headers=h, json={"name":"Imports","endpoint":"batch"}).json()
    assert set(source["tables"]["import"]["columns"]) == {"amount"}
    m = client.post(base + "/monitors", headers=h, json={"relation":"import","source_id":source["id"],"interval":60}).json()["id"]
    assert run_once(m)
    path_rules = f"{base}/monitors/{m}/rules"
    body = {"revision":1, "rules":[{"name":"Mean","kind":"mean_min","column":"amount","limit":3}]}
    assert client.post(f"{base}/validate/{m}",headers=h,json=body).json()["results"][0]["failures"] == 1
    assert client.put(path_rules, headers=h, json=body).json()["revision"] == 2
    assert client.put(path_rules, headers=h, json=body).status_code == 409
    assert len(client.get(path_rules, headers=h).json()) == 2
    write([1, 2, 3, 4, 5])
    assert client.post(f"{base}/monitors/{m}/scan", headers=h).is_success
    assert run_once(m)
    data = client.get(base, headers=h)
    assert "sensitive" not in data.text and str(tmp_path) not in data.text
    assert data.json()["monitors"][0]["scans"][0]["changes"][0]["metric"] == "Row count"
    other = register_and_login(client, f"other-{ext}@example.com")
    assert "batch" not in client.get(base, headers=other).json()["endpoints"]
