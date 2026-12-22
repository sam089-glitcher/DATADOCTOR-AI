from abc import ABC, abstractmethod
from pathlib import Path
import shutil
import time
from app.core.config import settings


class StorageBackend(ABC):
    @abstractmethod
    def put_bytes(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        raise NotImplementedError

    @abstractmethod
    def get_bytes(self, key: str) -> bytes:
        raise NotImplementedError

    @abstractmethod
    def delete(self, key: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def delete_prefix(self, prefix: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def exists(self, key: str) -> bool:
        raise NotImplementedError


class LocalPrivateStorage(StorageBackend):
    """Stores private files outside static web directories with path traversal guards."""

    def __init__(self, root_dir: str):
        self.root = Path(root_dir).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def check_ready(self):
        import os
        if not self.root.is_dir() or not os.access(self.root, os.R_OK | os.W_OK):
            raise OSError("Storage unavailable.")

    def _resolve_key(self, key: str) -> Path:
        cleaned = key.lstrip("/\\").replace("\\", "/")
        target = (self.root / cleaned).resolve()
        if not target.is_relative_to(self.root):
            raise ValueError("Invalid storage key path.")
        return target

    def put_bytes(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        target = self._resolve_key(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return key

    def get_bytes(self, key: str) -> bytes:
        target = self._resolve_key(key)
        if not target.exists() or not target.is_file():
            raise FileNotFoundError(f"Stored object '{key}' not found.")
        return target.read_bytes()

    def delete(self, key: str) -> None:
        target = self._resolve_key(key)
        if target.exists() and target.is_file():
            target.unlink()

    def delete_prefix(self, prefix: str) -> None:
        target = self._resolve_key(prefix)
        if target.exists() and target.is_dir():
            shutil.rmtree(target, ignore_errors=True)

    def exists(self, key: str) -> bool:
        target = self._resolve_key(key)
        return target.exists() and target.is_file()


class S3PrivateStorage(StorageBackend):
    """S3-compatible private bucket storage (AWS S3, MinIO, Cloudflare R2, etc.)."""

    def __init__(self):
        import boto3
        from botocore.exceptions import ClientError

        self._client_error = ClientError
        self.bucket = settings.s3_bucket_name
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint_url,
            aws_access_key_id=settings.s3_access_key,
            aws_secret_access_key=settings.s3_secret_key,
            region_name=settings.s3_region,
        )
        try:
            self.client.head_bucket(Bucket=self.bucket)
        except ClientError as error:
            if error.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
                raise
            self.client.create_bucket(Bucket=self.bucket)

    def put_bytes(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        self.client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=data,
            ContentType=content_type,
        )
        return key

    def check_ready(self):
        self.client.head_bucket(Bucket=self.bucket)

    def get_bytes(self, key: str) -> bytes:
        resp = self.client.get_object(Bucket=self.bucket, Key=key)
        return resp["Body"].read()

    def delete(self, key: str) -> None:
        self.client.delete_object(Bucket=self.bucket, Key=key)

    def delete_prefix(self, prefix: str) -> None:
        paginator = self.client.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=self.bucket, Prefix=prefix):
            objs = [{"Key": item["Key"]} for item in page.get("Contents", [])]
            if objs:
                self.client.delete_objects(Bucket=self.bucket, Delete={"Objects": objs})

    def exists(self, key: str) -> bool:
        try:
            self.client.head_object(Bucket=self.bucket, Key=key)
            return True
        except self._client_error as error:
            if error.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
                raise
            return False


_storage_instance: StorageBackend | None = None


def get_storage() -> StorageBackend:
    global _storage_instance
    if _storage_instance is None:
        if settings.storage_backend == "s3":
            _storage_instance = S3PrivateStorage()
        else:
            _storage_instance = LocalPrivateStorage(settings.local_storage_path)
    return _storage_instance


def reset_storage_cache() -> None:
    global _storage_instance
    _storage_instance = None


def cleanup_temp_files(max_age_seconds: int = 3600) -> int:
    temp_root = Path(settings.temp_dir)
    if not temp_root.exists():
        return 0
    now = time.time()
    removed = 0
    for item in temp_root.iterdir():
        try:
            if now - item.stat().st_mtime > max_age_seconds:
                if item.is_dir():
                    shutil.rmtree(item, ignore_errors=True)
                else:
                    item.unlink(missing_ok=True)
                removed += 1
        except OSError:
            continue
    return removed
