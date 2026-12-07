import os
from typing import Optional
from app.config import settings


class ArtifactStorageService:
    """
    Stores uploaded engineering artifacts and generated reports in Amazon S3
    when S3_BUCKET_NAME is configured, or falls back to structured local storage.
    """

    def __init__(self):
        self.bucket_name = settings.s3_bucket_name
        self.local_root = settings.upload_dir
        os.makedirs(self.local_root, exist_ok=True)
        self._s3_client = None
        if self.bucket_name:
            try:
                import boto3
                from botocore.config import Config
                session = boto3.Session(region_name=settings.aws_region)
                if session.get_credentials() is not None:
                    self._s3_client = session.client(
                        "s3",
                        config=Config(connect_timeout=2, read_timeout=10, retries={"max_attempts": 1}),
                    )
            except Exception:
                self._s3_client = None

    def store_artifact(self, project_id: str, category: str, filename: str, data: bytes) -> str:
        safe_name = os.path.basename(filename) or "artifact.bin"
        s3_key = f"projects/{project_id}/{category}/{safe_name}"

        if self._s3_client and self.bucket_name:
            try:
                self._s3_client.put_object(Bucket=self.bucket_name, Key=s3_key, Body=data)
                return f"s3://{self.bucket_name}/{s3_key}"
            except Exception:
                pass

        local_dir = os.path.join(self.local_root, project_id, category)
        os.makedirs(local_dir, exist_ok=True)
        local_path = os.path.join(local_dir, safe_name)
        with open(local_path, "wb") as f:
            f.write(data)
        return local_path

    def load_artifact_bytes(self, storage_uri: str) -> Optional[bytes]:
        if storage_uri.startswith("s3://") and self._s3_client:
            try:
                _, _, rest = storage_uri.partition("s3://")
                bucket, _, key = rest.partition("/")
                obj = self._s3_client.get_object(Bucket=bucket, Key=key)
                return obj["Body"].read()
            except Exception:
                return None

        if os.path.exists(storage_uri):
            with open(storage_uri, "rb") as f:
                return f.read()
        return None


storage_service = ArtifactStorageService()
