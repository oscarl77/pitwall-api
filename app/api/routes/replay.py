# app/api/routes/replay.py
import asyncio
import contextlib
from datetime import datetime
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import TypeAdapter

from app.schemas.replay import (
    PauseCommand,
    PlayCommand,
    SeekCommand,
    SetSpeedCommand,
)
from app.services.replay_session import ReplaySession

router = APIRouter(prefix="/replay", tags=["replay"])

CommandUnion = PlayCommand | PauseCommand | SetSpeedCommand | SeekCommand
_command_adapter = TypeAdapter(CommandUnion)

TICK_INTERVAL_SECONDS = 0.1
SEEK_DEBOUNCE_SECONDS = 0.05


async def _send_snapshot(ws: WebSocket, send_lock: asyncio.Lock, snapshot) -> None:
    if snapshot is None:
        return
    async with send_lock:
        await ws.send_json(snapshot.model_dump(mode="json"))


async def _tick_loop(
    ws: WebSocket,
    session: ReplaySession,
    send_lock: asyncio.Lock,
    stop_event: asyncio.Event,
) -> None:
    while not stop_event.is_set():
        await asyncio.sleep(TICK_INTERVAL_SECONDS)
        if stop_event.is_set():
            break
        snapshot = await session.tick(TICK_INTERVAL_SECONDS)
        await _send_snapshot(ws, send_lock, snapshot)


@router.websocket("/ws/{session_key}")
async def replay_ws(websocket: WebSocket, session_key: int) -> None:
    await websocket.accept()

    # Replace with your session registry / factory using load_position_events
    session: ReplaySession = get_or_create_replay_session(session_key)  # type: ignore[name-defined]
    send_lock = asyncio.Lock()
    stop_event = asyncio.Event()

    debounce_task: asyncio.Task | None = None
    latest_seek_seq = 0

    async def _debounced_seek(seek_seq: int, target_time: datetime) -> None:
        try:
            await asyncio.sleep(SEEK_DEBOUNCE_SECONDS)
            if seek_seq != latest_seek_seq or stop_event.is_set():
                return
            snapshot = await session.seek(target_time)
            if seek_seq == latest_seek_seq:
                await _send_snapshot(websocket, send_lock, snapshot)
        except asyncio.CancelledError:
            raise

    tick_task = asyncio.create_task(_tick_loop(websocket, session, send_lock, stop_event))
    await _send_snapshot(websocket, send_lock, await session.init_snapshot())

    try:
        while True:
            raw = await websocket.receive_json()
            cmd = _command_adapter.validate_python(raw)

            if isinstance(cmd, PlayCommand):
                await _send_snapshot(websocket, send_lock, await session.play())
            elif isinstance(cmd, PauseCommand):
                await _send_snapshot(websocket, send_lock, await session.pause())
            elif isinstance(cmd, SetSpeedCommand):
                await _send_snapshot(websocket, send_lock, await session.set_speed(cmd.speed))
            elif isinstance(cmd, SeekCommand):
                latest_seek_seq += 1
                current_seq = latest_seek_seq
                if debounce_task and not debounce_task.done():
                    debounce_task.cancel()
                debounce_task = asyncio.create_task(
                    _debounced_seek(current_seq, cmd.target_time)
                )
    except WebSocketDisconnect:
        pass
    finally:
        stop_event.set()
        if debounce_task and not debounce_task.done():
            debounce_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await debounce_task
        tick_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await tick_task
