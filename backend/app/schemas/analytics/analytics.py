from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class DashboardSummary(BaseModel):
    total_applications: int = 0
    active_applications: int = 0
    interviews_scheduled: int = 0
    offers_received: int = 0
    average_ats_score: float | None = None


class MetricsTrend(BaseModel):
    period: str
    value: float | None = None
