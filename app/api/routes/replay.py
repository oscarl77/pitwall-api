from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import TypeAdapter
from app.schemas.replay import PauseCommand, PlayCommand, SeekCommand, SetSpeedCommand

router = APIRouter(prefix="/replay", tags=["replay"])

CommandUnion = PlayCommand | PauseCommand | SetSpeedCommand | SeekCommand
_command_adapter = TypeAdapter(CommandUnion)


@router.websocket("/ws/{session_key}")
async def replay_ws(websocket: WebSocket, session_key: int) -> None:
    await websocket.accept()
    # Look up or create the ReplaySession for session_key, send initial snapshot,
    # and run concurrent receive (commands) + tick loop tasks guarded by session.lock.
    try:
        while True:
            raw = await websocket.receive_json()
            cmd = _command_adapter.validate_python(raw)
            # Dispatch cmd into ReplaySession under session.lock and send resulting snapshot
    except WebSocketDisconnect:
        return
