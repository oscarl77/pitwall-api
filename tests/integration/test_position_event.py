import json
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.position_event import PositionEvent
from app.models.session import RaceSession
from app.repositories.position_events import upsert_position_events


PAYLOAD = json.loads(
    """
    [
      {
        "date": "2023-08-26T09:30:47.199000+00:00",
        "driver_number": 40,
        "meeting_key": 1217,
        "position": 2,
        "session_key": 9144
      },
      {
        "date": "2023-08-26T09:35:51.477000+00:00",
        "driver_number": 40,
        "meeting_key": 1217,
        "position": 3,
        "session_key": 9144
      }
    ]
    """
)


def test_insert_position_events(db_session: Session) -> None:
    db_session.add(
        RaceSession(
            session_key=9144,
            meeting_key=1217,
            circuit_key=14,
            circuit_short_name="Zandvoort",
            country_name="Netherlands",
            session_type="Practice",
            session_name="Practice 3",
            year=2023,
        )
    )
    db_session.commit()

    upsert_position_events(db_session, PAYLOAD)
    db_session.commit()

    events = (
        db_session.execute(
            select(PositionEvent)
            .where(
                PositionEvent.session_key == 9144,
                PositionEvent.driver_number == 40,
            )
            .order_by(PositionEvent.date)
        )
        .scalars()
        .all()
    )

    assert len(events) == 2
    assert events[0].date == datetime(2023, 8, 26, 9, 30, 47, 199000, tzinfo=timezone.utc)
    assert events[0].position == 2
    assert events[1].date == datetime(2023, 8, 26, 9, 35, 51, 477000, tzinfo=timezone.utc)
    assert events[1].position == 3