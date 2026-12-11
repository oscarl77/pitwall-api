from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.position_event import PositionEvent
from app.models.session import RaceSession
from app.repositories.position_event import upsert_position_events
from app.schemas.position_event import PositionEventIngest

RAW_POSITION_PAYLOAD = [
    {
        "date": "2023-08-26T09:30:47.199000+00:00",
        "driver_number": 40,
        "meeting_key": 1217,
        "position": 2,
        "session_key": 9144,
    },
    {
        "date": "2023-08-26T09:35:51.477000+00:00",
        "driver_number": 40,
        "meeting_key": 1217,
        "position": 3,
        "session_key": 9144,
    },
]

def _seed_openf1_session(db: Session) -> RaceSession:
    session = RaceSession(
        session_key=9144,
        meeting_key=1217,
        circuit_key=55,
        circuit_short_name="Zandvoort",
        country_name="Netherlands",
        session_name="Practice 3",
        session_type="Practice",
        year="2023",
        date_start="2023-08-26T09:30:00+00:00",
        date_end="2023-08-26T10:30:00+00:00",
        is_cancelled=False
        
    )
    db.add(session)
    db.flush()
    return session


def test_upsert_position_events_from_openf1_payload_is_idempotent(
    db_session: Session,
) -> None:
    _seed_openf1_session(db_session)

    records = [PositionEventIngest.model_validate(item) for item in RAW_POSITION_PAYLOAD]
    upsert_position_events(db_session, records)
    db_session.flush()

    rows = db_session.scalars(
        select(PositionEvent)
        .where(
            PositionEvent.session_key == 9144,
            PositionEvent.driver_number == 40,
        )
        .order_by(PositionEvent.date.asc())
    ).all()

    assert len(rows) == 2
    assert [row.position for row in rows] == [2, 3]
    assert [row.meeting_key for row in rows] == [1217, 1217]
    assert rows[0].date == datetime.fromisoformat("2023-08-26T09:30:47.199000+00:00")
    assert rows[1].date == datetime.fromisoformat("2023-08-26T09:35:51.477000+00:00")

    # Re-ingesting identical OpenF1 payloads leaves row count and positions unchanged
    upsert_position_events(db_session, records)
    db_session.flush()

    rows_after_rerun = db_session.scalars(
        select(PositionEvent)
        .where(
            PositionEvent.session_key == 9144,
            PositionEvent.driver_number == 40,
        )
        .order_by(PositionEvent.date.asc())
    ).all()
    assert len(rows_after_rerun) == 2
    assert [row.position for row in rows_after_rerun] == [2, 3]


def test_upsert_position_events_updates_position_on_same_timestamp(
    db_session: Session,
) -> None:
    _seed_openf1_session(db_session)

    initial = [PositionEventIngest.model_validate(RAW_POSITION_PAYLOAD[0])]
    upsert_position_events(db_session, initial)
    db_session.flush()

    corrected_payload = {
        **RAW_POSITION_PAYLOAD[0],
        "position": 1,
    }
    upsert_position_events(
        db_session,
        [PositionEventIngest.model_validate(corrected_payload)],
    )
    db_session.flush()

    ts = datetime.fromisoformat("2023-08-26T09:30:47.199000+00:00")
    row = db_session.scalar(
        select(PositionEvent).where(
            PositionEvent.session_key == 9144,
            PositionEvent.driver_number == 40,
            PositionEvent.date == ts,
        )
    )
    assert row is not None
    assert row.position == 1
