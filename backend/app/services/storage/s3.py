from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import BinaryIO

import aioboto3
from botocore.exceptions import ClientError

from app.config import settings


class S3StorageService:
    """MinIO/S3 storage service for resume files."""

    def __init__(self) -> None:
        self._session = aioboto3.Session()
        self._endpoint_url = settings.S3_ENDPOINT_URL
        self._access_key = settings.S3_ACCESS_KEY
        self._secret_key = settings.S3_SECRET_KEY
        self._bucket = settings.S3_BUCKET_RESUMES

    async def _get_client(self):
        return self._session.client(
            "s3",
            endpoint_url=self._endpoint_url,
            aws_access_key_id=self._access_key,
            aws_secret_access_key=self._secret_key,
        )

    async def ensure_bucket_exists(self) -> None:
        """Create bucket if it doesn't exist."""
        async with await self._get_client() as client:
            try:
                await client.head_bucket(Bucket=self._bucket)
            except ClientError as e:
                if e.response["Error"]["Code"] == "404":
                    await client.create_bucket(Bucket=self._bucket)
                else:
                    raise

    def _generate_object_key(self, user_id: uuid.UUID, original_filename: str) -> str:
        """Generate unique S3 object key."""
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        ext = original_filename.split(".")[-1].lower() if "." in original_filename else "pdf"
        unique_id = uuid.uuid4().hex[:8]
        return f"{user_id}/{timestamp}_{unique_id}.{ext}"

    async def upload_file(
        self,
        file_obj: BinaryIO,
        object_key: str,
        content_type: str,
    ) -> dict:
        """Upload file to MinIO/S3."""
        async with await self._get_client() as client:
            await client.put_object(
                Bucket=self._bucket,
                Key=object_key,
                Body=file_obj,
                ContentType=content_type,
            )
        return {"bucket": self._bucket, "key": object_key}

    async def generate_presigned_url(
        self,
        object_key: str,
        ttl: int | None = None,
    ) -> str:
        """Generate presigned download URL."""
        ttl = ttl or settings.S3_PRESIGNED_URL_TTL
        async with await self._get_client() as client:
            url = await client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self._bucket, "Key": object_key},
                ExpiresIn=ttl,
            )
        return url

    async def delete_file(self, object_key: str) -> bool:
        """Delete file from MinIO/S3."""
        async with await self._get_client() as client:
            try:
                await client.delete_object(Bucket=self._bucket, Key=object_key)
                return True
            except ClientError:
                return False

    async def file_exists(self, object_key: str) -> bool:
        """Check if file exists in MinIO/S3."""
        async with await self._get_client() as client:
            try:
                await client.head_object(Bucket=self._bucket, Key=object_key)
                return True
            except ClientError as e:
                if e.response["Error"]["Code"] == "404":
                    return False
                raise


s3_storage = S3StorageService()
