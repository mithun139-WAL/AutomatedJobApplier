from __future__ import annotations

import functools
import json
import uuid
from datetime import datetime, timezone
from typing import Any, Callable

from rq import Queue as RQQueue
from rq.job import Job as RQJob
from rq.registry import (
    StartedJobRegistry,
    FinishedJobRegistry,
    FailedJobRegistry,
)

from app.config import settings


class JobQueue:
    def __init__(self, redis_client):
        self._redis = redis_client
        self._queues: dict[str, RQQueue] = {}

    def _get_queue(self, name: str = "default") -> RQQueue:
        if name not in self._queues:
            from redis import Redis

            sync_client = Redis.from_url(settings.REDIS_URL)
            self._queues[name] = RQQueue(
                name, connection=sync_client, default_timeout=settings.BACKGROUND_JOB_TIMEOUT
            )
        return self._queues[name]

    def enqueue(
        self,
        func: Callable,
        *args: Any,
        queue: str = "default",
        job_id: str | None = None,
        timeout: int | None = None,
        result_ttl: int = 86400,
        failure_ttl: int = 604800,
        **kwargs: Any,
    ) -> str:
        rq_queue = self._get_queue(queue)
        job = rq_queue.enqueue(
            func,
            *args,
            job_id=job_id or str(uuid.uuid4()),
            timeout=timeout or settings.BACKGROUND_JOB_TIMEOUT,
            result_ttl=result_ttl,
            failure_ttl=failure_ttl,
            **kwargs,
        )
        return job.id

    def enqueue_ai_task(
        self,
        agent_name: str,
        user_id: uuid.UUID,
        run_id: uuid.UUID,
        **kwargs: Any,
    ) -> str:
        from app.services.ai.agent import AgentService
        from app.core.uow import UnitOfWork

        job_id = str(run_id)

        def _run_ai_task():
            import asyncio

            async def _execute():
                from app.database import AsyncSessionLocal

                async with AsyncSessionLocal() as session:
                    uow = UnitOfWork.from_session(session)
                    agent_svc = AgentService(uow)

                    agent_svc._uow = uow
                    from app.ai.agents.registry import AgentRegistry
                    from app.services.ai.llm import LLMService

                    llm_svc = LLMService(uow)
                    agent = AgentRegistry.get(agent_name, agent_svc, llm_svc)
                    if not agent:
                        return {"error": f"Agent '{agent_name}' not found"}

                    result = await agent.execute(user_id=user_id, **kwargs)
                    return {
                        "success": result.success,
                        "data": result.data or {"text": result.text},
                        "confidence": result.confidence,
                        "model": result.model,
                        "tokens_input": result.tokens_input,
                        "tokens_output": result.tokens_output,
                        "latency_ms": result.latency_ms,
                    }

            return asyncio.run(_execute())

        return self.enqueue(_run_ai_task, queue="ai", job_id=job_id)

    def get_job(self, job_id: str, queue: str = "default") -> dict | None:
        try:
            rq_queue = self._get_queue(queue)
            job = rq_queue.fetch_job(job_id)
            if not job:
                return None
            return {
                "id": job.id,
                "status": job.get_status(),
                "result": job.result,
                "error": str(job.exc_info) if job.exc_info else None,
                "enqueued_at": job.enqueued_at.isoformat() if job.enqueued_at else None,
                "started_at": job.started_at.isoformat() if job.started_at else None,
                "ended_at": job.ended_at.isoformat() if job.ended_at else None,
                "timeout": job.timeout,
                "retries_left": job.retries_left,
            }
        except Exception as e:
            return {"id": job_id, "status": "unknown", "error": str(e)}

    def get_queue_jobs(
        self, queue: str = "default", status: str = "queued"
    ) -> list[dict]:
        rq_queue = self._get_queue(queue)
        registries = {
            "queued": lambda: rq_queue.get_job_ids(),
            "started": lambda: StartedJobRegistry(queue, rq_queue.connection).get_job_ids(),
            "finished": lambda: FinishedJobRegistry(queue, rq_queue.connection).get_job_ids(),
            "failed": lambda: FailedJobRegistry(queue, rq_queue.connection).get_job_ids(),
        }
        registry_fn = registries.get(status, registries["queued"])
        job_ids = registry_fn()
        jobs = []
        for jid in job_ids:
            job_info = self.get_job(jid, queue)
            if job_info:
                jobs.append(job_info)
        return jobs

    def cancel_job(self, job_id: str, queue: str = "default") -> bool:
        rq_queue = self._get_queue(queue)
        job = rq_queue.fetch_job(job_id)
        if job:
            job.cancel()
            return True
        return False

    def get_all_jobs(self, queue: str = "default") -> dict[str, list[dict]]:
        return {
            "queued": self.get_queue_jobs(queue, "queued"),
            "started": self.get_queue_jobs(queue, "started"),
            "finished": self.get_queue_jobs(queue, "finished"),
            "failed": self.get_queue_jobs(queue, "failed"),
        }


job_queue = JobQueue(None)


def get_job_queue() -> JobQueue:
    return job_queue
