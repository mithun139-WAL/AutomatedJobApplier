from __future__ import annotations

import asyncio
import json
import uuid
from typing import AsyncGenerator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

router = APIRouter(prefix="/sse")

_active_streams: dict[str, asyncio.Queue] = {}


async def event_generator(
    user_id: uuid.UUID,
    run_id: uuid.UUID | None = None,
) -> AsyncGenerator[bytes, None]:
    stream_id = f"{user_id}"
    if run_id:
        stream_id = f"{user_id}:{run_id}"

    queue: asyncio.Queue = asyncio.Queue()
    _active_streams[stream_id] = queue

    try:
        yield b"data: " + json.dumps({"type": "connected", "stream_id": stream_id}).encode() + b"\n\n"
        while True:
            try:
                data = await asyncio.wait_for(queue.get(), timeout=30.0)
                yield b"data: " + json.dumps(data).encode() + b"\n\n"
                if data.get("type") == "complete":
                    break
            except asyncio.TimeoutError:
                yield b"data: " + json.dumps({"type": "heartbeat"}).encode() + b"\n\n"
    finally:
        _active_streams.pop(stream_id, None)


def send_event(
    user_id: uuid.UUID,
    event: dict,
    run_id: uuid.UUID | None = None,
) -> None:
    stream_id = f"{user_id}"
    if run_id:
        stream_id = f"{user_id}:{run_id}"
    queue = _active_streams.get(stream_id)
    if queue:
        queue.put_nowait(event)


@router.get("/status")
async def stream_status(
    user_id: uuid.UUID | None = None,
    run_id: uuid.UUID | None = None,
):
    uid = user_id or uuid.uuid4()
    return StreamingResponse(
        event_generator(uid, run_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/agent-runs/{run_id}/status")
async def stream_agent_run(run_id: uuid.UUID):
    return StreamingResponse(
        event_generator(uuid.uuid4(), run_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
