from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.position_event import PositionEvent
from app.models.session import RaceSession
from app.repositories.sessions import load_replayable_sessions, load_years_with_data

def _session(key: int, year: int, *, cancelled: bool = False) -> RaceSession:
    return RaceSession(
        session_key=key, meeting_key=key // 10, circuit_key=1,
        circuit_short_name="Spa-Francorchamps", session_type="Race",
        session_name="Race", year=year, is_cancelled=cancelled
    )

def _position(session_key: int) -> PositionEvent:
    return PositionEvent(
        session_key=session_key, driver_number=1, position=1,
        date=datetime(2024, 1, 1, tzinfo=timezone.utc)
    )

def test_only_sessions_with_positions_are_listed(db_session: Session) -> None:
    db_session.add_all([
        _session(101, 2024), _session(102, 2024),
        _session(201, 2024, cancelled=True),
        _session(301, 2023)
    ])
    db_session.flush()
    db_session.add_all([_position(101), _position(201),
        _position(301)])
    db_session.commit()

    assert [s.session_key for s in load_replayable_sessions(db_session, 2024)] == [101]
    assert load_years_with_data(db_session) == [2024, 2023]

