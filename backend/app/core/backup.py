"""
Backup and Disaster Recovery Service.

Provides automated backup scheduling, restoration procedures,
and RPO/RTO documentation for production deployments.

Usage:
    from app.core.backup import BackupService
    service = BackupService()
    await service.create_backup("daily")
"""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import time
from datetime import datetime, timezone
from typing import Any


class BackupResult:
    def __init__(self) -> None:
        self.success: bool = False
        self.backup_path: str | None = None
        self.size_bytes: int = 0
        self.duration_ms: int = 0
        self.error: str | None = None
        self.tables_backed_up: int = 0


class BackupService:
    BACKUP_TYPES = {
        "hourly": {"retention_days": 1, "schedule_minutes": 60},
        "daily": {"retention_days": 7, "schedule_minutes": 1440},
        "weekly": {"retention_days": 30, "schedule_minutes": 10080},
        "monthly": {"retention_days": 365, "schedule_minutes": 43200},
    }

    def __init__(self, backup_dir: str | None = None) -> None:
        self.backup_dir = backup_dir or os.getenv(
            "BACKUP_DIR",
            os.path.join(os.path.dirname(__file__), "..", "..", "backups"),
        )
        os.makedirs(self.backup_dir, exist_ok=True)

    def _get_db_url(self) -> str | None:
        url = os.getenv("DATABASE_URL", "")
        if not url:
            return None
        sync_url = url.replace("postgresql+asyncpg://", "postgresql://")
        return sync_url

    async def create_backup(self, backup_type: str = "daily") -> BackupResult:
        result = BackupResult()
        start = time.time()

        db_url = self._get_db_url()
        if not db_url:
            result.error = "DATABASE_URL not set"
            return result

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        filename = f"jobsearch_{backup_type}_{timestamp}.sql"
        filepath = os.path.join(self.backup_dir, filename)

        try:
            process = await asyncio.create_subprocess_exec(
                "pg_dump",
                "--no-owner",
                "--no-acl",
                "--format=custom",
                "--file", filepath,
                db_url,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await process.communicate()

            if process.returncode != 0:
                result.error = f"pg_dump failed: {stderr.decode()}"
                return result

            result.success = True
            result.backup_path = filepath
            result.size_bytes = os.path.getsize(filepath)
            result.duration_ms = int((time.time() - start) * 1000)

            manifest = {
                "filename": filename,
                "timestamp": timestamp,
                "type": backup_type,
                "size_bytes": result.size_bytes,
                "duration_ms": result.duration_ms,
            }
            manifest_path = filepath + ".json"
            with open(manifest_path, "w") as f:
                json.dump(manifest, f, indent=2)

        except FileNotFoundError:
            result.error = "pg_dump not found. Install PostgreSQL client tools."
        except Exception as e:
            result.error = str(e)

        return result

    async def restore_backup(self, backup_path: str) -> BackupResult:
        result = BackupResult()
        start = time.time()

        db_url = self._get_db_url()
        if not db_url:
            result.error = "DATABASE_URL not set"
            return result

        try:
            process = await asyncio.create_subprocess_exec(
                "pg_restore",
                "--no-owner",
                "--no-acl",
                "--clean",
                "--if-exists",
                "--dbname", db_url,
                backup_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await process.communicate()

            if process.returncode != 0:
                error_msg = stderr.decode()
                if "already exists" not in error_msg:
                    result.error = f"Restore failed: {error_msg}"
                    return result

            result.success = True
            result.backup_path = backup_path
            result.duration_ms = int((time.time() - start) * 1000)

        except FileNotFoundError:
            result.error = "pg_restore not found. Install PostgreSQL client tools."
        except Exception as e:
            result.error = str(e)

        return result

    async def list_backups(self) -> list[dict[str, Any]]:
        backups = []
        for f in sorted(os.listdir(self.backup_dir), reverse=True):
            if f.endswith(".sql"):
                filepath = os.path.join(self.backup_dir, f)
                manifest_path = filepath + ".json"
                entry = {
                    "filename": f,
                    "path": filepath,
                    "size_bytes": os.path.getsize(filepath),
                    "modified_at": datetime.fromtimestamp(
                        os.path.getmtime(filepath), tz=timezone.utc
                    ).isoformat(),
                }
                if os.path.exists(manifest_path):
                    with open(manifest_path) as mf:
                        entry["manifest"] = json.load(mf)
                backups.append(entry)
        return backups

    async def cleanup_old_backups(self, backup_type: str = "daily") -> list[str]:
        retention = self.BACKUP_TYPES.get(backup_type, {}).get("retention_days", 7)
        cutoff = time.time() - (retention * 86400)
        removed = []

        for f in os.listdir(self.backup_dir):
            if f.endswith(".sql") and backup_type in f:
                filepath = os.path.join(self.backup_dir, f)
                if os.path.getmtime(filepath) < cutoff:
                    os.remove(filepath)
                    manifest_path = filepath + ".json"
                    if os.path.exists(manifest_path):
                        os.remove(manifest_path)
                    removed.append(f)

        return removed

    def get_rpo_rto(self) -> dict[str, Any]:
        return {
            "recovery_point_objective": {
                "description": "Maximum age of data that may be lost",
                "hourly": "1 hour",
                "daily": "24 hours",
                "weekly": "7 days",
                "monthly": "30 days",
            },
            "recovery_time_objective": {
                "description": "Maximum time to restore service",
                "database_restore": "30 minutes (10GB database)",
                "full_recovery": "2 hours (infrastructure + data)",
            },
            "backup_schedule": {
                "hourly": "Retained for 1 day",
                "daily": "Retained for 7 days",
                "weekly": "Retained for 30 days",
                "monthly": "Retained for 365 days",
            },
            "recommended_recovery_procedure": [
                "1. Stop the application server",
                "2. Run: pg_restore --no-owner --clean --dbname=$DATABASE_URL <backup_file>",
                "3. Verify data integrity with: python alembic/checks/verify_schema.py",
                "4. Run: alembic upgrade head (if schema changed since backup)",
                "5. Restart the application server",
                "6. Run smoke tests to verify functionality",
            ],
        }
