"""
Multi-tenancy preparation and tenant isolation middleware.

Current readiness:
  - Tenant model exists (app/domains/identity/models.py -> Tenant)
  - User model has tenant_id foreign key
  - Most business entities have tenant_id
  - No tenant isolation middleware exists yet

What this module provides:
  1. TenantContext - request-scoped tenant information
  2. get_current_tenant() - FastAPI dependency to resolve current tenant
  3. tenant_aware() - decorator to tag routes that need tenant isolation

Roadmap:
  Phase 1 (current): Single-tenant mode. All users belong to same tenant.
  Phase 2: Add TenantMiddleware that reads tenant from subdomain/header.
  Phase 3: Add tenant-scoped repositories that auto-filter by tenant_id.
  Phase 4: Add tenant provisioning API (create tenant, invite users).
  Phase 5: Full SaaS isolation with per-tenant databases (schema-per-tenant).
"""

from __future__ import annotations

import uuid
from enum import Enum
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status


class TenantPlanType(str, Enum):
    FREE = "free"
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"


PLAN_LIMITS = {
    TenantPlanType.FREE: {
        "max_users": 1,
        "max_jobs": 50,
        "max_resumes": 3,
        "max_ai_calls_per_day": 10,
        "max_applications": 100,
        "features": ["basic_ats", "resume_tailoring"],
    },
    TenantPlanType.STARTER: {
        "max_users": 3,
        "max_jobs": 200,
        "max_resumes": 10,
        "max_ai_calls_per_day": 50,
        "max_applications": 500,
        "features": ["basic_ats", "resume_tailoring", "cover_letter", "analytics"],
    },
    TenantPlanType.PROFESSIONAL: {
        "max_users": 10,
        "max_jobs": 1000,
        "max_resumes": 50,
        "max_ai_calls_per_day": 200,
        "max_applications": 5000,
        "features": [
            "basic_ats", "resume_tailoring", "cover_letter", "analytics",
            "interview_prep", "company_research", "auto_apply", "api_access",
        ],
    },
    TenantPlanType.ENTERPRISE: {
        "max_users": 9999,
        "max_jobs": 99999,
        "max_resumes": 9999,
        "max_ai_calls_per_day": 9999,
        "max_applications": 99999,
        "features": ["all"],
    },
}


class TenantContext:
    def __init__(self) -> None:
        self.tenant_id: uuid.UUID | None = None
        self.plan: TenantPlanType = TenantPlanType.FREE
        self.is_single_tenant: bool = True

    @property
    def limits(self) -> dict:
        return PLAN_LIMITS.get(self.plan, PLAN_LIMITS[TenantPlanType.FREE])

    def has_feature(self, feature: str) -> bool:
        allowed = self.limits["features"]
        return "all" in allowed or feature in allowed

    def check_quota(self, resource: str, current: int) -> bool:
        limit = self.limits.get(f"max_{resource}", 99999)
        return current < limit


_tenant_context = TenantContext()


def get_tenant_context() -> TenantContext:
    return _tenant_context


async def resolve_tenant(request: Request) -> TenantContext:
    ctx = get_tenant_context()

    tenant_id = request.headers.get("X-Tenant-ID")
    if tenant_id:
        try:
            ctx.tenant_id = uuid.UUID(tenant_id)
        except ValueError:
            pass

    plan_header = request.headers.get("X-Tenant-Plan", "free").lower()
    try:
        ctx.plan = TenantPlanType(plan_header)
    except ValueError:
        ctx.plan = TenantPlanType.FREE

    return ctx


TenantDep = Annotated[TenantContext, Depends(resolve_tenant)]


def require_feature(feature: str):
    async def _feature_check(tenant: TenantDep) -> None:
        if not tenant.has_feature(feature):
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail={
                    "error": "feature_not_available",
                    "message": f"The '{feature}' feature requires a plan upgrade.",
                    "required_plan": _plan_for_feature(feature),
                },
            )
    return Depends(_feature_check)


def _plan_for_feature(feature: str) -> str:
    for plan, config in PLAN_LIMITS.items():
        if "all" in config["features"] or feature in config["features"]:
            return plan.value
    return "professional"
