from app.core.config import settings
from app.api import accounts
from tests.conftest import register_and_login


def test_codes_and_account_review(client, monkeypatch):
    email = "control@example.com"
    headers = register_and_login(client, email)
    other = register_and_login(client, "another-control@example.com")
    base = "/api/v1"
    post = lambda path, payload, h=headers: client.post(base + path, headers=h, json=payload)
    assert post("/auth/recovery", {"email": email}).status_code == 503
    outbox = {}
    monkeypatch.setattr(settings, "smtp_host", "test.invalid")
    monkeypatch.setattr(settings, "smtp_sender", "service@example.com")
    monkeypatch.setattr(accounts, "send", lambda recipient, purpose, code: outbox.update({purpose: code}))
    assert post("/account/verification", {}).status_code == 202
    verify = {"code": outbox["verify"]}
    assert post("/account/verify", verify, other).status_code == 400
    assert post("/account/verify", verify).json()["verified"]
    assert post("/account/verify", verify).status_code == 400
    assert client.get(base + "/account", headers=headers).json()["verified"]
    assert post("/account/deletion", {"request_deletion": True, "password": "wrong"}).status_code == 403
    for pending in [True, False]:
        assert post("/account/deletion", {"request_deletion": pending,
                    "password": "StrongPass123!"}).json()["deletion_requested"] == pending
    unknown = post("/auth/recovery", {"email": "unregistered@example.com"})
    assert "reset" not in outbox
    result = post("/auth/recovery", {"email": email})
    assert result.status_code == unknown.status_code == 202
    assert result.json() == unknown.json() and outbox["reset"] not in result.text
    new = "ChangedPassword123"
    body = {"code": outbox["reset"], "password": new}
    assert post("/auth/reset", body).json()["sign_in_required"]
    assert post("/auth/reset", body).status_code == 400
    assert client.get(base + "/auth/me", headers=headers).status_code == 401
    assert post("/auth/login", {"email":email, "password":"StrongPass123!"}).status_code == 401
    assert post("/auth/login", {"email":email, "password":new}).status_code == 200
