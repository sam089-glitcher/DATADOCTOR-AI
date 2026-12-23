import os
from pathlib import Path
import shutil
import tempfile
import pytest
from fastapi.testclient import TestClient

# Configure isolated test database and private storage BEFORE importing app
TEST_TMP_DIR = Path(tempfile.mkdtemp(prefix="datadoctor_test_"))
os.environ["DATABASE_URL"] = f"sqlite:///{(TEST_TMP_DIR / 'test.db').as_posix()}"
os.environ["LOCAL_STORAGE_PATH"] = (TEST_TMP_DIR / "private_storage").as_posix()
os.environ["TEMP_DIR"] = (TEST_TMP_DIR / "tmp").as_posix()
os.environ["SECRET_KEY"] = "test-secret-key-for-pytest-only-123456"
os.environ["ENVIRONMENT"] = "test"
os.environ["NOTIFICATION_HOOKS"] = "{}"
os.environ["SMTP_USER"] = ""
os.environ["SMTP_HOST"] = ""
os.environ["STORAGE_BACKEND"] = "local"
os.environ["MONGO_SOURCES"] = "{}"
os.environ["PLATFORM_OPERATORS"] = "[]"
os.environ["FILE_SOURCES"] = "{}"
os.environ["MYSQL_SOURCES"] = "{}"
os.environ["POSTGRES_SOURCES"] = "{}"
os.environ["REPORT_RETENTION_DAYS"] = "0"
os.environ["TRIAL_DAYS"] = "14"
os.environ["PLAN_OVERRIDES"] = "{}"
os.environ["USE_CELERY"] = "false"
os.environ["RATE_LIMIT_PER_MINUTE"] = "2000"

from app.core.database import Base, engine  # noqa: E402
from app.core.storage import reset_storage_cache  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def cleanup_test_dir():
    Base.metadata.create_all(bind=engine)
    reset_storage_cache()
    yield
    engine.dispose()
    shutil.rmtree(TEST_TMP_DIR, ignore_errors=True)


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def register_and_login(client: TestClient, email: str, password: str = "StrongPass123!", full_name: str = "Test User") -> dict[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": full_name, "password": password},
    )
    if reg.status_code == 409:
        login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
        token = login.json()["access_token"]
    else:
        assert reg.status_code == 201, reg.text
        token = reg.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def preview_and_apply(client, dataset_id, headers, json):
    base = f"/api/v1/datasets/{dataset_id}/optimization"
    preview = client.post(base + "/preview", headers=headers, json=json)
    assert preview.status_code == 200, preview.text
    return client.post(base + "/apply", headers=headers, json={**json, "preview_token": preview.json()["preview_token"]})
