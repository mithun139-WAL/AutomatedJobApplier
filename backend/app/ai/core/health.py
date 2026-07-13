from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any

from app.ai.core.response import HealthStatus
from app.ai.providers.base import BaseProvider
from app.ai.providers.factory import ProviderFactory


@dataclass
class ProviderHealthReport:
    provider: str
    healthy: bool
    latency_ms: int
    error: str | None = None
    model: str | None = None
    version: str | None = None


@dataclass
class FullHealthReport:
    overall: bool
    reports: list[ProviderHealthReport] = field(default_factory=list)
    total_latency_ms: int = 0


class ProviderHealthService:
    def __init__(self) -> None:
        self._providers: dict[str, BaseProvider] = {}

    def _get_provider(self, name: str) -> BaseProvider | None:
        try:
            return ProviderFactory.get(name)
        except ValueError:
            return None

    async def check_provider(self, name: str) -> ProviderHealthReport:
        provider = self._get_provider(name)
        if provider is None:
            return ProviderHealthReport(
                provider=name,
                healthy=False,
                latency_ms=0,
                error="provider_not_configured",
            )
        try:
            status: HealthStatus = await provider.health()
            return ProviderHealthReport(
                provider=name,
                healthy=status.healthy,
                latency_ms=status.latency_ms,
                error=status.error,
                model=status.model,
                version=status.version,
            )
        except Exception as e:
            return ProviderHealthReport(
                provider=name,
                healthy=False,
                latency_ms=0,
                error=str(e),
            )

    async def check_all(self) -> FullHealthReport:
        provider_names = ["groq", "nvidia_nim", "ollama"]
        tasks = [self.check_provider(name) for name in provider_names]
        results = await asyncio.gather(*tasks)

        total_latency = sum(r.latency_ms for r in results)
        overall = all(r.healthy for r in results)

        return FullHealthReport(
            overall=overall,
            reports=results,
            total_latency_ms=total_latency,
        )

    async def check_markdown(self) -> str:
        report = await self.check_all()
        lines = [
            "# Provider Health Report",
            "",
            f"**Overall Status:** {'✅ Healthy' if report.overall else '❌ Degraded'}",
            f"**Total Latency:** {report.total_latency_ms}ms",
            f"**Providers Checked:** {len(report.reports)}",
            "",
            "| Provider | Status | Latency | Model | Error |",
            "|----------|--------|---------|-------|-------|",
        ]
        for r in report.reports:
            status = "✅" if r.healthy else "❌"
            model = r.model or "-"
            error = r.error or "-"
            lines.append(
                f"| {r.provider} | {status} | {r.latency_ms}ms | {model} | {error} |"
            )
        lines.append("")
        return "\n".join(lines)
