import uuid
from decimal import Decimal

import pytest

from app.services.ai.cost_monitoring import CostMonitoringService


class MockUOW:
    class MockSession:
        def __init__(self):
            self._results = []

        async def execute(self, stmt):
            return self

        def all(self):
            return self._results

        def __iter__(self):
            return iter(self._results)

    def __init__(self):
        self._session = self.MockSession()


@pytest.mark.asyncio
async def test_cost_monitoring_empty():
    uow = MockUOW()
    service = CostMonitoringService(uow)
    result = await service.get_user_costs(user_id=uuid.uuid4(), days=30)
    assert result.success
    data = result.data
    assert data["total_cost"] == 0.0
    assert data["total_calls"] == 0


@pytest.mark.asyncio
async def test_get_monthly_report():
    uow = MockUOW()
    service = CostMonitoringService(uow)
    result = await service.get_monthly_report(user_id=uuid.uuid4())
    assert result.success
    data = result.data
    assert "budget_thresholds" in data
    assert "daily_warning" in data["budget_thresholds"]
    assert "monthly_critical" in data["budget_thresholds"]
