import io
import os
from pathlib import Path
import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

from app.config import get_settings


class ObjectStorageService:
    """S3-compatible object storage (MinIO / AWS S3) with resilient local mirror."""

    def __init__(self):
        self.settings = get_settings()
        self.local_root = Path(self.settings.local_storage_dir)
        self.local_root.mkdir(parents=True, exist_ok=True)
        self._client = None

    @property
    def client(self):
        if self._client is None:
            self._client = boto3.client(
                "s3",
                endpoint_url=self.settings.s3_endpoint_url or None,
                aws_access_key_id=self.settings.s3_access_key,
                aws_secret_access_key=self.settings.s3_secret_key,
                region_name=self.settings.s3_region,
                config=Config(signature_version="s3v4", connect_timeout=2, read_timeout=5, retries={"max_attempts": 1}),
            )
        return self._client

    def ensure_bucket(self) -> bool:
        try:
            self.client.head_bucket(Bucket=self.settings.s3_bucket_name)
            return True
        except Exception:
            try:
                self.client.create_bucket(Bucket=self.settings.s3_bucket_name)
                return True
            except Exception:
                return False

    def put_bytes(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> dict:
        local_path = self.local_root / key
        local_path.parent.mkdir(parents=True, exist_ok=True)
        local_path.write_bytes(data)

        s3_stored = False
        if self.ensure_bucket():
            try:
                self.client.put_object(
                    Bucket=self.settings.s3_bucket_name,
                    Key=key,
                    Body=io.BytesIO(data),
                    ContentType=content_type,
                )
                s3_stored = True
            except Exception:
                s3_stored = False

        return {"key": key, "s3_stored": s3_stored, "local_path": str(local_path)}

    def get_bytes(self, key: str) -> bytes:
        try:
            resp = self.client.get_object(Bucket=self.settings.s3_bucket_name, Key=key)
            return resp["Body"].read()
        except Exception:
            local_path = self.local_root / key
            if local_path.exists():
                return local_path.read_bytes()
            raise FileNotFoundError(f"Object {key} not found in S3 or local cache")

    def get_local_path(self, key: str) -> Path:
        local_path = self.local_root / key
        if not local_path.exists():
            data = self.get_bytes(key)
            local_path.parent.mkdir(parents=True, exist_ok=True)
            local_path.write_bytes(data)
        return local_path


storage_service = ObjectStorageService()
