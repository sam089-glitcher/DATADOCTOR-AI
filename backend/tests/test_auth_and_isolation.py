from tests.conftest import register_and_login
from tests.fixtures.datasets import df_to_csv_bytes, make_small_df


def test_register_login_me_and_retention(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "full_name": "Alice Smith", "password": "Password123!"},
    )
    assert reg.status_code == 201
    body = reg.json()
    assert body["user"]["email"] == "alice@example.com"
    assert "access_token" in body

    # Duplicate email conflict
    dup = client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "full_name": "Alice", "password": "Password123!"},
    )
    assert dup.status_code == 409

    # Wrong password
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    # Valid login + /me + retention
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "Password123!"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["full_name"] == "Alice Smith"

    ret = client.patch("/api/v1/settings/retention", json={"retention_days": 90}, headers=headers)
    assert ret.status_code == 200
    assert ret.json()["retention_days"] == 90


def test_user_dataset_isolation_and_unauthorized_access(client):
    # Unauthenticated access blocked
    assert client.get("/api/v1/datasets").status_code == 401

    headers_a = register_and_login(client, "user_a@example.com")
    headers_b = register_and_login(client, "user_b@example.com")

    csv_bytes = df_to_csv_bytes(make_small_df())
    up = client.post(
        "/api/v1/datasets/upload",
        headers=headers_a,
        files={"file": ("small.csv", csv_bytes, "text/csv")},
    )
    assert up.status_code == 201
    ds_id = up.json()["id"]

    # User B cannot view, preview, profile, download, or delete User A's dataset
    assert client.get(f"/api/v1/datasets/{ds_id}", headers=headers_b).status_code == 404
    assert client.get(f"/api/v1/datasets/{ds_id}/preview", headers=headers_b).status_code == 404
    assert client.post(f"/api/v1/datasets/{ds_id}/profile", json={}, headers=headers_b).status_code == 404
    assert client.get(f"/api/v1/datasets/{ds_id}/download", headers=headers_b).status_code == 404
    assert client.delete(f"/api/v1/datasets/{ds_id}", headers=headers_b).status_code == 404

    # User A can list and delete own dataset
    assert len(client.get("/api/v1/datasets", headers=headers_a).json()) >= 1
    assert client.delete(f"/api/v1/datasets/{ds_id}", headers=headers_a).status_code == 200
    assert client.get(f"/api/v1/datasets/{ds_id}", headers=headers_a).status_code == 404
