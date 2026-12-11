from collections.abc import Iterable
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.position_event import PositionEvent
from app.schemas.position_event import PositionEventIngest

MUTABLE_POSITION_FIELDS: tuple[str, ...] = (
    "meeting_key",
    "position",
)


def _build_position_update_set(stmt) -> dict[str, object]:
    return {field: getattr(stmt.excluded, field) for field in MUTABLE_POSITION_FIELDS}


def upsert_position_events(
    db: Session,
    records: Iterable[PositionEventIngest | dict],
) -> int:
    rows = [
        record.model_dump() if isinstance(record, PositionEventIngest) else dict(record)
        for record in records
    ]
    if not rows:
        return 0

    stmt = insert(PositionEvent).values(rows)
    upsert_stmt = stmt.on_conflict_do_update(
        index_elements=["session_key", "driver_number", "date"],
        set_=_build_position_update_set(stmt),
    )
    result = db.execute(upsert_stmt)
    return result.rowcount or 0

def load_position_events(db: Session, session_key: int) -> list[PositionEvent]:
    stmt = (
        select(PositionEvent)
        .where(PositionEvent.session_key == session_key)
        .order_by(PositionEvent.date.asc(), PositionEvent.id.asc())
    )
    return list(db.scalars(stmt).all())