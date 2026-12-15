from datetime import datetime

from sqlalchemy import select, distinct, exists
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.position_event import PositionEvent
from app.models.session import RaceSession
from app.schemas.session import RaceSessionCreate

MUTABLE_SESSION_FIELDS = (
    "meeting_key",
    "country_name",
    "circuit_key",
    "circuit_short_name",
    "session_type",
    "session_name",
    "year",
    "date_start",
    "date_end",
    "is_cancelled",
)

def upsert_race_sessions(db: Session, items: list[RaceSessionCreate]) -> int:
    if not items:
        return 0

    rows = [item.model_dump() for item in items]
    stmt = insert(RaceSession).values(rows)

    update_mapping = {
        field: getattr(stmt.excluded, field)
        for field in MUTABLE_SESSION_FIELDS
        if field in rows[0]
    }

    upsert_stmt = stmt.on_conflict_do_update(
        index_elements=[RaceSession.session_key],
        set_=update_mapping
    )

    result = db.execute(upsert_stmt)
    db.commit()
    return result.rowcount or len(rows)

def load_session_keys(
    db: Session,
    *,
    start_year: int,
    end_year: int,
    session_types: list[str] | None = None,
    limit: int | None = None
) -> list[int]:
    stmt = (
        select(RaceSession.session_key)
        .where(
            RaceSession.year.between(start_year, end_year),
            RaceSession.is_cancelled.is_(False)
        )
        .order_by(RaceSession.date_start.asc(), RaceSession.session_key.asc())
    )
    if session_types:
        stmt = stmt.where(RaceSession.session_type.in_(session_types))
    if limit is not None:
        stmt = stmt.limit(limit)
    return list(db.scalars(stmt).all())

def load_session_info(
    db: Session,
    session_key: int,
) -> tuple[str | None, str | None, int | None]:
    row = db.execute(
        select(
            RaceSession.session_name,
            RaceSession.circuit_short_name,
            RaceSession.year,
        ).where(RaceSession.session_key == session_key)
    ).one_or_none()
    return (row.session_name, row.circuit_short_name, row.year) if row else (None, None, None)

def load_session_bounds(
    db: Session,
    session_key: int
) -> tuple[datetime | None, datetime | None]:
    row = db.execute(
        select(RaceSession.date_start, RaceSession.date_end)
        .where(RaceSession.session_key == session_key)
    ).one_or_none()
    return (row.date_start, row.date_end) if row else (None, None)

def _has_position_events():
    return exists().where(PositionEvent.session_key == RaceSession.session_key)

def load_replayable_sessions(db: Session, year: int) -> list[RaceSession]:
    stmt = (
        select(RaceSession)
        .where(
            RaceSession.year == year,
            RaceSession.is_cancelled.is_(False),
            _has_position_events()
        )
        .order_by(RaceSession.date_start.asc(), RaceSession.session_key.asc())
    )
    return list(db.scalars(stmt).all())

def load_years_with_data(db: Session) -> list[int]:
    stmt = (
        select(RaceSession.year).distinct()
        .where(_has_position_events())
        .order_by(RaceSession.year.desc())
    )
    return list(db.scalars(stmt).all())