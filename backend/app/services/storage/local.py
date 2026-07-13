from __future__ import annotations

import os
import uuid
import shutil
from datetime import datetime, timezone
from typing import BinaryIO
from pathlib import Path

from app.config import settings

class LocalStorageService:
    """Local file system storage service for resume files (replaces MinIO)."""

    def __init__(self) -> None:
        self._bucket = settings.S3_BUCKET_RESUMES
        # Store files in backend/uploads directory
        self._base_path = Path(os.getcwd()) / "uploads"
        
    async def ensure_bucket_exists(self) -> None:
        """Create bucket (directory) if it doesn't exist."""
        bucket_path = self._base_path / self._bucket
        bucket_path.mkdir(parents=True, exist_ok=True)

    def _generate_object_key(self, user_id: uuid.UUID, original_filename: str) -> str:
        """Generate unique object key."""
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
        """Upload file to local filesystem."""
        file_path = self._base_path / self._bucket / object_key
        
        # Ensure parent directory exists (e.g. the user_id folder)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write binary content
        with open(file_path, "wb") as f:
            shutil.copyfileobj(file_obj, f)
            
        return {"bucket": self._bucket, "key": object_key}

    async def generate_presigned_url(
        self,
        object_key: str,
        ttl: int | None = None,
    ) -> str:
        """Generate local download URL."""
        # This assumes the backend serves files from /api/v1/resumes/download/...
        return f"/api/v1/resumes/download/{self._bucket}/{object_key}"

    async def delete_file(self, object_key: str) -> bool:
        """Delete file from local filesystem."""
        file_path = self._base_path / self._bucket / object_key
        try:
            if file_path.exists():
                file_path.unlink()
                return True
            return False
        except Exception:
            return False

    async def file_exists(self, object_key: str) -> bool:
        """Check if file exists in local filesystem."""
        file_path = self._base_path / self._bucket / object_key
        return file_path.exists()

local_storage = LocalStorageService()
