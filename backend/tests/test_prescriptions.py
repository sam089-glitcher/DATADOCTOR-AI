from tests.conftest import register_and_login


def test_review_prescriptions(client):
    h = register_and_login(client, "prescribe@example.com")
    data = b"x,static,label\n1,2,A\n1,2,A\n,2,B\n3,2,A\n4,2,A\n5,2,A\n"
    upload = client.post("/api/v1/datasets/upload", headers=h,
                         files={"file": ("data.csv", data)}, data={"target_column": "label"})
    ds = upload.json()
    base = "/api/v1/datasets/" + ds["id"]
    path = base + "/optimization"
    report = client.get(path + "/recommendations", headers=h).json()
    findings = {f["issue"]: f for f in report["prescriptions"]}
    assert findings["Repeated rows"]["affected_records"] == 1
    assert findings["Missing values"]["affected_records"] == 1
    assert findings["Constant column"]["affected_records"] == 6
    assert findings["Unequal class frequencies"]["affected_records"] == 6
    assert all(f["side_effect"] and f["limitation"] and f["alternative"] for f in findings.values())
    body = {"steps": report["recommended_steps"]}
    assert client.post(path + "/apply", headers=h, json=body).status_code == 409
    preview = client.post(path + "/preview", headers=h, json=body).json()
    assert preview["after_summary"]["missing_cells"] == preview["after_summary"]["duplicate_rows"] == 0
    assert preview["after_summary"]["rows"] == 5 and "static" not in preview["preview_columns"]
    assert client.get(base, headers=h).json()["active_version_id"] == ds["active_version_id"]
    assert client.post(path + "/apply", headers=h, json={**body, "preview_token": preview["preview_token"]}).is_success
    usage = client.get("/api/v1/subscription",headers=h).json()["usage"]
    assert usage["stored_bytes"] > usage["raw_bytes"] == len(data) and usage["unmeasured_versions"] == 0
    original = client.get(base + "/download", headers=h, params={"version_id": ds["active_version_id"]})
    assert b"static" in original.content and len(original.content.splitlines()) == 7
