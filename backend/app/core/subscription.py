"""
Subscription readiness and billing abstraction layer.

This module provides a provider-agnostic interface for subscription management.
The actual billing provider (Stripe, Paddle, LemonSqueezy) is abstracted away.

Usage:
    from app.core.subscription import SubscriptionService, FeatureGate

    # Check if a user has access to a feature
    if FeatureGate(user).can_use("resume_tailoring"):
        # proceed with tailoring

    # Get current plan details
    plan = await subscription_service.get_current_plan(user_id)

Design:
    - SubscriptionService: handles plan lookups, upgrades, downgrades, cancellations
    - FeatureGate: decorator/dependency for route-level feature enforcement
    - UsageTracker: tracks usage against plan limits
    - BillingProvider: abstract interface (to be implemented per provider)

Not tightly coupled to any billing provider.
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Callable

from fastapi import Depends, HTTPException, status


class PlanTier(str, Enum):
    FREE = "free"
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"


@dataclass
class PlanConfig:
    tier: PlanTier
    name: str
    price_monthly_cents: int
    price_yearly_cents: int
    max_users: int
    max_jobs: int
    max_resumes: int
    max_ai_calls_per_day: int
    max_applications: int
    features: list[str] = field(default_factory=list)
    storage_gb: int = 1
    api_rate_limit: str = "100/hour"


PLANS: dict[PlanTier, PlanConfig] = {
    PlanTier.FREE: PlanConfig(
        tier=PlanTier.FREE,
        name="Free",
        price_monthly_cents=0,
        price_yearly_cents=0,
        max_users=1,
        max_jobs=50,
        max_resumes=3,
        max_ai_calls_per_day=10,
        max_applications=100,
        features=[
            "ats_evaluation",
            "resume_tailoring_basic",
            "job_tracking",
        ],
        storage_gb=0.1,
        api_rate_limit="20/hour",
    ),
    PlanTier.STARTER: PlanConfig(
        tier=PlanTier.STARTER,
        name="Starter",
        price_monthly_cents=1500,
        price_yearly_cents=15000,
        max_users=3,
        max_jobs=500,
        max_resumes=10,
        max_ai_calls_per_day=50,
        max_applications=1000,
        features=[
            "ats_evaluation",
            "resume_tailoring",
            "cover_letter_generation",
            "analytics_dashboard",
            "job_alerts",
        ],
        storage_gb=1,
        api_rate_limit="100/hour",
    ),
    PlanTier.PROFESSIONAL: PlanConfig(
        tier=PlanTier.PROFESSIONAL,
        name="Professional",
        price_monthly_cents=4900,
        price_yearly_cents=49000,
        max_users=10,
        max_jobs=2000,
        max_resumes=50,
        max_ai_calls_per_day=200,
        max_applications=5000,
        features=[
            "ats_evaluation",
            "resume_tailoring_advanced",
            "cover_letter_generation",
            "analytics_dashboard",
            "job_alerts",
            "interview_preparation",
            "company_research",
            "auto_apply",
            "api_access",
            "priority_support",
        ],
        storage_gb=10,
        api_rate_limit="500/hour",
    ),
    PlanTier.ENTERPRISE: PlanConfig(
        tier=PlanTier.ENTERPRISE,
        name="Enterprise",
        price_monthly_cents=0,
        price_yearly_cents=0,
        max_users=99999,
        max_jobs=99999,
        max_resumes=9999,
        max_ai_calls_per_day=99999,
        max_applications=99999,
        features=["all"],
        storage_gb=100,
        api_rate_limit="10000/hour",
    ),
}


class BillingProvider(ABC):
    @abstractmethod
    async def create_customer(self, email: str, name: str) -> str: ...

    @abstractmethod
    async def get_subscription(self, customer_id: str) -> dict: ...

    @abstractmethod
    async def create_checkout_session(
        self, customer_id: str, price_id: str, success_url: str, cancel_url: str
    ) -> str: ...

    @abstractmethod
    async def cancel_subscription(self, subscription_id: str) -> bool: ...

    @abstractmethod
    async def handle_webhook(self, payload: dict) -> dict: ...


class StripeProvider(BillingProvider):
    def __init__(self, api_key: str | None = None):
        self._api_key = api_key

    async def create_customer(self, email: str, name: str) -> str:
        return "cus_mock"

    async def get_subscription(self, customer_id: str) -> dict:
        return {"status": "active", "plan": "free"}

    async def create_checkout_session(
        self, customer_id: str, price_id: str, success_url: str, cancel_url: str
    ) -> str:
        return "https://checkout.example.com/session"

    async def cancel_subscription(self, subscription_id: str) -> bool:
        return True

    async def handle_webhook(self, payload: dict) -> dict:
        return {"received": True}


class SubscriptionService:
    def __init__(self, provider: BillingProvider | None = None):
        self._provider = provider or StripeProvider()

    def get_plan(self, tier: PlanTier | str) -> PlanConfig:
        if isinstance(tier, str):
            tier = PlanTier(tier.lower())
        return PLANS.get(tier, PLANS[PlanTier.FREE])

    def get_plan_by_calls(self, daily_ai_calls: int) -> PlanConfig:
        for plan in [PlanTier.ENTERPRISE, PlanTier.PROFESSIONAL, PlanTier.STARTER]:
            config = PLANS[plan]
            if daily_ai_calls <= config.max_ai_calls_per_day:
                return config
        return PLANS[PlanTier.FREE]

    def get_available_plans(self) -> list[dict]:
        return [
            {
                "tier": config.tier.value,
                "name": config.name,
                "price_monthly": config.price_monthly_cents / 100,
                "price_yearly": config.price_yearly_cents / 100,
                "max_users": config.max_users,
                "max_jobs": config.max_jobs,
                "max_resumes": config.max_resumes,
                "max_ai_calls_per_day": config.max_ai_calls_per_day,
                "max_applications": config.max_applications,
                "features": config.features,
                "storage_gb": config.storage_gb,
            }
            for config in PLANS.values()
            if config.tier != PlanTier.ENTERPRISE or True
        ]


class FeatureGate:
    def __init__(self, user_plan: PlanTier | str = PlanTier.FREE):
        if isinstance(user_plan, str):
            user_plan = PlanTier(user_plan.lower())
        self._plan = user_plan

    def can_use(self, feature: str) -> bool:
        config = PLANS.get(self._plan, PLANS[PlanTier.FREE])
        return "all" in config.features or feature in config.features

    def require(self, feature: str) -> None:
        if not self.can_use(feature):
            required_plan = self._minimum_plan_for(feature)
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail={
                    "error": "plan_upgrade_required",
                    "message": f"Feature '{feature}' requires {required_plan.name} plan or higher.",
                    "current_plan": self._plan.value,
                    "required_plan": required_plan.tier.value,
                    "required_plan_price_monthly": required_plan.price_monthly_cents / 100,
                },
            )

    def _minimum_plan_for(self, feature: str) -> PlanConfig:
        for tier in [PlanTier.FREE, PlanTier.STARTER, PlanTier.PROFESSIONAL, PlanTier.ENTERPRISE]:
            config = PLANS[tier]
            if "all" in config.features or feature in config.features:
                return config
        return PLANS[PlanTier.PROFESSIONAL]


subscription_service = SubscriptionService()


def require_feature(feature: str):
    async def _check(plan_tier: str = "free"):
        FeatureGate(plan_tier).require(feature)
    return Depends(_check)


class UsageTracker:
    def __init__(self):
        pass

    async def check_daily_ai_calls(
        self, user_id: uuid.UUID, plan_tier: PlanTier = PlanTier.FREE
    ) -> tuple[bool, int, int]:
        config = PLANS.get(plan_tier, PLANS[PlanTier.FREE])
        max_calls = config.max_ai_calls_per_day
        from app.core.redis import redis_client

        key = f"usage:ai:daily:{user_id}:{datetime.now(timezone.utc).strftime('%Y%m%d')}"
        current = 0
        try:
            val = await redis_client.get(key)
            current = int(val) if val else 0
        except Exception:
            pass

        remaining = max(0, max_calls - current)
        return current < max_calls, current, max_calls

    async def increment_daily_ai_calls(self, user_id: uuid.UUID) -> int:
        from app.core.redis import redis_client

        key = f"usage:ai:daily:{user_id}:{datetime.now(timezone.utc).strftime('%Y%m%d')}"
        try:
            count = await redis_client.incr(key)
            await redis_client.expire(key, 86400)
            return count
        except Exception:
            return 0


usage_tracker = UsageTracker()
