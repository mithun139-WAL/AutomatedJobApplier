import os
import tempfile

import pytest
from app.core.backup import BackupService, BackupResult


@pytest.mark.asyncio
async def test_backup_service_init():
    with tempfile.TemporaryDirectory() as tmpdir:
        service = BackupService(backup_dir=tmpdir)
        assert os.path.exists(service.backup_dir)


def test_backup_result():
    result = BackupResult()
    assert result.success is False
    assert result.backup_path is None

    result.success = True
    result.backup_path = "/tmp/test_backup.sql"
    result.size_bytes = 1024
    result.duration_ms = 500
    assert result.success is True


@pytest.mark.asyncio
async def test_list_backups_empty():
    with tempfile.TemporaryDirectory() as tmpdir:
        service = BackupService(backup_dir=tmpdir)
        backups = await service.list_backups()
        assert backups == []


def test_backup_types():
    service = BackupService()
    assert "hourly" in service.BACKUP_TYPES
    assert "daily" in service.BACKUP_TYPES
    assert "weekly" in service.BACKUP_TYPES
    assert "monthly" in service.BACKUP_TYPES
    assert service.BACKUP_TYPES["daily"]["retention_days"] == 7
    assert service.BACKUP_TYPES["monthly"]["retention_days"] == 365


def test_rpo_rto():
    service = BackupService()
    rpo = service.get_rpo_rto()
    assert "recovery_point_objective" in rpo
    assert "recovery_time_objective" in rpo
    assert "backup_schedule" in rpo
    assert "recommended_recovery_procedure" in rpo
