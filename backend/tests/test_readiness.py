from tests.conftest import register_and_login


def test_purposes_and_evidence(client):
    h = register_and_login(client, "ready@example.com")
    other = register_and_login(client, "ready2@example.com")
    data = b"when,y,copy,x\n2025-02-01,1,1,3\n2025-01-01,1,1,4\n2025-03-01,2,2,5"
    ds = client.post("/api/v1/datasets/upload", headers=h, files={"file": ("ready.csv", data)}).json()
    path = "/api/v1/datasets/" + ds["id"] + "/readiness"
    assert client.get(path + "?purpose=bi", headers=other).status_code == 404

    def assess(purpose, **kwargs):
        r = client.get(path, headers=h, params={"purpose": purpose, **kwargs}).json()
        assert "score" not in r and r["version_id"] == ds["active_version_id"]
        assert all(c["evidence"] and (c["status"] == "pass" or c["suggestion"]) for c in r["checks"])
        return {c["name"]: c["status"] for c in r["checks"]}
    assert assess("classification")["Target"] == "missing"
    assert assess("classification", target="y")["Class support"] == "fail"
    assert assess("regression", target="y")["Target copies"] == "fail"
    assert assess("forecasting", target="y", timestamp="when")["Temporal ordering"] == "warning"
    assert assess("bi")["Numeric measures"] == "pass"
    assert assess("clustering")["Distance inputs"] == "pass"
    assert assess("reporting")["Completeness"] == "pass"
