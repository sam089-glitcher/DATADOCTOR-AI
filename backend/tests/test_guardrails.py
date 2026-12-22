from io import BytesIO
from openpyxl import load_workbook
import pytest
from tests.conftest import register_and_login


@pytest.mark.parametrize("sep,codec", [(";", "utf-8-sig"), ("\t", "utf-16"), ("|", "utf-8")])
def test_roundtrip(client, sep, codec):
    headers = register_and_login(client, "formats@example.com")
    data = f" city {sep}value\nKolkata{sep}3\nMumbai{sep}4\n".encode(codec)
    res = client.post("/api/v1/datasets/upload", headers=headers, files={"file": ("cities.csv", data, "text/csv")})
    assert res.status_code == 201, res.text
    path = "/api/v1/datasets/" + res.json()["id"]
    assert client.get(path + "/preview", headers=headers).json()["rows"][0] == {"city": "Kolkata", "value": 3}
    assert client.get(path + "/download?version_id=wrong", headers=headers).status_code == 404
    parts = client.get(path + "/profile", headers=headers).json()["profile"]["health_score_breakdown"]["components"]
    assert sum(p["weight"] for p in parts) == pytest.approx(1)
    assert parts[3]["score"] is None
    assert all(p["calculation"] for p in parts)


def test_malformed_and_exports(client):
    h = register_and_login(client, "safe-files@example.com")
    def upload(data, ext="csv"):
        return client.post("/api/v1/datasets/upload", headers=h, files={"file": ("input." + ext, data)})
    assert upload(b"a,b\n1,2,3\n").status_code == 400
    assert upload(b'[{"a":{"b":1}}]', "json").status_code == 400
    path = "/api/v1/datasets/" + upload(b"=header,value\n=1+1,-5\n@sum,12\n").json()["id"]
    csv = client.get(path + "/download", headers=h).text
    assert "'=header" in csv and "'=1+1,-5" in csv
    sheet = load_workbook(BytesIO(client.get(path + "/download?export_format=xlsx", headers=h).content)).active
    assert sheet["A2"].data_type == "s" and sheet["B2"].value == -5
    assert client.get(path + "/download?export_format=json", headers=h).json()[0]["=header"] == "=1+1"
    rep = client.post(path + "/reports", headers=h, json={"title": "=1+1", "report_type": "quality", "report_format": "csv"})
    assert "'=1+1" in client.get("/api/v1/reports/" + rep.json()["id"] + "/download", headers=h).text


def test_preview_receipt_and_historical_score(client):
    h = register_and_login(client, "confirm@example.com")
    ds = client.post("/api/v1/datasets/upload", headers=h, files={"file": ("v.csv", b"a,b\n1,2\n1,2\n2,3\n")}).json()
    path = "/api/v1/datasets/" + ds["id"]
    body = {"steps": [{"category": "deduplication", "method": "remove_exact_duplicates"}]}
    def apply(config):
        return client.post(path + "/optimization/apply", headers=h, json=config)
    assert apply(body).status_code == 409
    body["preview_token"] = client.post(path + "/optimization/preview", headers=h, json=body).json()["preview_token"]
    assert apply({**body, "strategy_name": "changed"}).status_code == 409
    assert apply(body).status_code == 200
    assert apply(body).status_code == 409
    score = client.get(path, headers=h).json()["health_score"]
    assert score != ds["health_score"]
    client.post(path + "/quality-analysis", headers=h, json={"version_id": ds["active_version_id"]})
    assert client.get(path, headers=h).json()["health_score"] == score

def test_evaluation_compatibility():
    from app.services.comparison import best_compatible, matched_audits
    baseline = dict(target_column="price", task_type="regression", random_seed=42, validation_score=0.0,
                    primary_metric_name="r2", split_info={"strategy": "time", "split_column": "at", "cv_folds": 3})
    foreign = [{**baseline, "validation_score": .99, **overrides} for overrides in [
        {"target_column": "income"}, {"task_type": "classification"}, {"random_seed": 1},
        {"split_info": {"strategy": "group", "split_column": "at", "cv_folds": 3}},
        {"split_info": {"strategy": "time", "split_column": "at", "cv_folds": 5}},
    ]]
    assert best_compatible(foreign, baseline) is None
    assert best_compatible(foreign + [baseline], baseline) == baseline

    def audit(version, group, label):
        return {"version_id": version, "sensitive_column": group, "result_json": {
            "target_column": "purchased", "model_fairness": {"positive_label_used": label}}}
    selected = audit("v1", "region", "yes")
    history = [selected, audit("v0", "age", "yes"), audit("v0", "region", "no")]
    assert matched_audits(history, "v0", "v1") is None
    original = audit("v0", "region", "yes")
    assert matched_audits(history + [original], "v0", "v1") == (original, selected)
    assert matched_audits([original, original], "v0", "v0") is None
