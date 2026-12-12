import time
from datetime import datetime
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.routes import replay as replay_route
from app.models.session_driver import SessionDriver
from app.models.position_event import PositionEvent

def _recv_until_reason(ws, target_reasons: set[str], max_messages: int = 25) -> dict:
    for _ in range(max_messages):
        msg = ws.receive_json()
        assert msg.get("type") == "snapshot", f"Unexpected message: {msg}"
        if msg.get("reason") in target_reasons:
            return msg
    raise AssertionError(f"Did not receive snapshot with reason in {target_reasons}")


def test_replay_ws_dev_db_lifecycle(monkeypatch, dev_db_session) -> None:
    session_key = 11334

    class _ReadOnlySessionProxy:
        def __getattr__(self, name: str):
            return getattr(dev_db_session, name)

        def close(self) -> None:
            pass

    monkeypatch.setattr(replay_route, "SessionLocal", lambda: _ReadOnlySessionProxy())

    app = FastAPI()
    app.include_router(replay_route.router)

    with TestClient(app) as client:
        with client.websocket_connect(f"/replay/ws/{session_key}") as ws:
            init_msg = _recv_until_reason(ws, {"init"})
            assert init_msg["session_key"] == session_key
            assert init_msg["seq"] == 1
            assert init_msg["seek_epoch"] == 0
            assert init_msg["clock"]["is_paused"] is True

            # Session bounds
            assert init_msg["session_start"] is not None
            assert init_msg["session_end"] is not None
            start = datetime.fromisoformat(init_msg["session_start"])
            end = datetime.fromisoformat(init_msg["session_end"])
            assert start < end
            assert init_msg["session_name"] == "Race"
            assert init_msg["circuit_short_name"] == "Spa-Francorchamps"
            assert init_msg["year"] == 2026

            # Start playback and raise speed
            ws.send_json({"type": "play", "cmd_id": "c-1"})
            play_msg = _recv_until_reason(ws, {"play"})
            assert play_msg["clock"]["is_paused"] is False
            assert play_msg["session_start"] == init_msg["session_start"]

            ws.send_json({"type": "set_speed", "speed": 4.0, "cmd_id": "c-2"})
            speed_msg = _recv_until_reason(ws, {"set_speed"})
            assert speed_msg["clock"]["speed"] == 4.0
            assert speed_msg["session_end"] == init_msg["session_end"]

            # Allow a brief moment for background ticks to run
            time.sleep(0.25)

            # Seek to first event timestamp; debouncer should settle within ~50ms + execution
            first_event = (
                dev_db_session.query(PositionEvent)
                .filter(PositionEvent.session_key == session_key)
                .order_by(PositionEvent.date.asc(), PositionEvent.id.asc())
                .first()
            )
            assert first_event is not None

            ws.send_json(
                {
                    "type": "seek",
                    "target_time": first_event.date.isoformat(),
                    "client_seek_id": 101,
                    "cmd_id": "c-3",
                }
            )
            seek_msg = _recv_until_reason(ws, {"seek"})
            assert seek_msg["seek_epoch"] == 1
            assert isinstance(seek_msg["projections"].get("timing_tower"), list)

            ws.send_json({"type": "pause", "cmd_id": "c-4"})
            pause_msg = _recv_until_reason(ws, {"pause"})
            assert pause_msg["clock"]["is_paused"] is True
            assert pause_msg["session_start"] == init_msg["session_start"]

def test_replay_ws_hydrates_driver_meta_from_dev_db(monkeypatch, dev_db_session) -> None:
    session_key = 11334

    driver_exists = (
        dev_db_session.query(SessionDriver.driver_number)
        .filter(SessionDriver.session_key == session_key)
        .first()
    )
    assert driver_exists is not None, f"Expected SessionDriver rows for session_key={session_key}"

    first_event = (
        dev_db_session.query(PositionEvent)
        .filter(PositionEvent.session_key == session_key)
        .order_by(PositionEvent.date.asc(), PositionEvent.id.asc())
        .first()
    )
    assert first_event is not None, f"Expected PositionEvent rows for session_key={session_key}"

    class _ReadOnlySessionProxy:
        def __getattr__(self, name: str):
            return getattr(dev_db_session, name)

        def close(self) -> None:
            pass

    monkeypatch.setattr(replay_route, "SessionLocal", lambda: _ReadOnlySessionProxy())

    app = FastAPI()
    app.include_router(replay_route.router)

    with TestClient(app) as client:
        with client.websocket_connect(f"/replay/ws/{session_key}") as ws:
            _recv_until_reason(ws, {"init"})
            ws.send_json(
                {
                    "type": "seek",
                    "target_time": first_event.date.isoformat(),
                    "client_seek_id": 201,
                    "cmd_id": "seek-meta",
                }
            )
            seek_msg = _recv_until_reason(ws, {"seek"})
            tower_rows = seek_msg["projections"]["timing_tower"]
            assert len(tower_rows) > 0
            for row in tower_rows:
                assert "acronym" in row
                assert "team_name" in row
            assert any(row["team_colour"] for row in tower_rows)
            