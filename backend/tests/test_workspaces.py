import pytest
from tests.conftest import register_and_login

API = "/api/v1"


@pytest.mark.parametrize("role", ["viewer", "analyst", "data_engineer", "administrator"])
def test_workspace_sharing_and_revocation(client, role):
    owner = register_and_login(client, "team-owner@example.com")
    email = role + "@example.com"
    member = register_and_login(client, email)
    member_id = client.get(API + "/auth/me", headers=member).json()["id"]
    wid = client.post(API + "/organizations", json={"name": "Acme"}, headers=owner).json()["id"]
    admin = {**owner, "X-Workspace-Id": wid}
    guest = {**member, "X-Workspace-Id": wid}
    assert client.get(API + "/datasets", headers=guest).status_code == 403
    ds = client.post(API + "/datasets/upload", headers=admin, files={"file": ("x.csv", b"a,b\n1,2\n3,4")}).json()
    base = API + "/datasets/" + ds["id"]
    report = client.post(base + "/reports", headers=admin, json={"report_type": "quality", "report_format": "json"}).json()
    download = API + "/reports/" + report["id"] + "/download"
    for path in [base, base + "/download", base + "/profile", download]:
        assert client.get(path, headers=owner).status_code == 404
    code = client.post(API + "/workspaces/invite", headers=admin, json={"role": role, "email": email}).json()["code"]
    join = API + "/workspaces/join"
    assert client.post(join, headers=owner, json={"code": code}).status_code == 404
    assert client.post(join, headers=member, json={"code": code}).status_code == 200
    assert client.post(join, headers=member, json={"code": code}).status_code == 404
    assert client.get(download, headers=guest).status_code == 200
    assert client.get(base, headers=member).status_code == 404
    assert client.get(base, headers=guest).status_code == 200
    assert client.post(base + "/profile", headers=guest, json={}).status_code == (403 if role == "viewer" else 200)
    status = client.patch(base, headers=guest, json={"name": "Updated"}).status_code
    assert status == (200 if role in {"data_engineer", "administrator"} else 403)
    assert client.post(API + "/workspaces", headers=guest, json={"name": "Other"}).status_code == 403
    assert client.delete(API + "/workspaces/members/" + member_id, headers=admin).status_code == 200
    assert client.get(download, headers=guest).status_code == 403
    assert client.post(API + "/auth/logout", headers=member).status_code == 200
    assert client.get(API + "/auth/me", headers=member).status_code == 401


def test_web_cookie_and_csrf(client):
    h = {"Origin": "http://localhost:3000", "X-DD-Browser": "1"}
    res = client.post(API + "/auth/register", headers=h, json={
        "email": "web@example.com", "password": "WebPassword123!", "full_name": "Web Test"})
    assert res.status_code == 201 and not res.json()["access_token"]
    assert "HttpOnly" in res.headers["set-cookie"]
    assert client.get(API + "/auth/me").status_code == 200
    assert client.post(API + "/auth/logout").status_code == 403
    assert client.post(API + "/auth/logout", headers=h).status_code == 200
    assert client.get(API + "/auth/me").status_code == 401
