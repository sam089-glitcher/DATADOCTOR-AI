"""Run only with disposable loopback SQL, Redis, S3 and a dedicated Celery worker."""
from unittest.mock import patch
from uuid import uuid4
from urllib.parse import urlsplit
import time

import httpx
import jwt
from fastapi.testclient import TestClient
from app.core.config import settings
from app.core.storage import get_storage
from app.main import app


def scenario():
    urls = [settings.database_url, settings.s3_endpoint_url, settings.celery_broker_url]
    if (settings.environment != "development" or settings.storage_backend != "s3" or not settings.use_celery
            or not settings.s3_bucket_name.startswith("ddqa-") or not all(urlsplit(u).hostname == "127.0.0.1" for u in urls)):
        raise RuntimeError("Use an isolated local development stack and ddqa- bucket.")
    base = "/api/v1/datasets"
    with TestClient(app) as client:
        assert client.get("/api/v1/ready").is_success
        def account():
            response = client.post("/api/v1/auth/register", json={"email": f"{uuid4()}@example.com",
                                   "password": uuid4().hex, "full_name": "QA User"})
            return {"Authorization": "Bearer " + response.json()["access_token"]}
        owner, other = account(), account()
        storage = get_storage()
        def upload():
            return client.post(base + "/upload", headers=owner, files={"file": ("data.csv", b"x,y\n1,2\n2,4\n3,6\n")})
        with patch.object(settings, "plan_overrides", {"trial": {"storage_mb": 0}}):
            assert upload().status_code == 402
        put = storage.put_bytes
        written = []
        def fail(key, *args, **kw):
            written.append(put(key, *args, **kw))
            raise OSError("Interrupted after write")
        with patch.object(storage, "put_bytes", side_effect=fail):
            assert upload().status_code == 500
        assert written and not storage.exists(written[0])
        dataset = upload().json()["id"]
        path = base + "/" + dataset
        key = next(item["Key"] for item in storage.client.list_objects_v2(Bucket=storage.bucket)["Contents"]
                   if dataset in item["Key"])
        assert httpx.get(f"{settings.s3_endpoint_url}/{storage.bucket}/{key}").status_code == 403
        assert client.get(path + "/download", headers=other).status_code == 404
        link = client.get(path + "/download-link", headers=owner).json()["path"]
        assert client.get(link, headers=other).status_code == 403
        assert b"1,2" in client.get(link, headers=owner).content
        prefix, token = link.rsplit("/", 1)
        claims = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm], audience="private-export")
        expired = jwt.encode({**claims, "exp": 1}, settings.secret_key, algorithm=settings.jwt_algorithm)
        assert client.get(prefix + "/" + expired, headers=owner).status_code == 403
        jobs = [client.post(path + "/profile", json={"run_async": True}, headers=owner).json()["job_id"] for _ in range(2)]
        for _ in range(90):
            states = [client.get("/api/v1/jobs/" + j, headers=owner).json()["status"] for j in jobs]
            if states == ["completed", "completed"]:
                break
            time.sleep(1)
        assert states == ["completed", "completed"], states
        assert client.delete(path, headers=owner).is_success
        assert not storage.exists(key)
        assert client.get(link, headers=owner).status_code == 404
        print("Private storage, two queued jobs, access, cleanup, quota, expiration and deletion passed.")


if __name__ == "__main__":
    scenario()
