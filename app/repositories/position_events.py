from collections.abc import Iterable, Iterator
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.position_event import PositionEvent
from app.schemas.position_event import PositionEventIngest

MUTABLE_POSITION_FIELDS: tuple[str, ...] = (
    "meeting_key",
    "position",
)

UPSERT_CHUNK_SIZE = 5000

def _build_position_update_set(stmt) -> dict[str, object]:
    return {field: getattr(stmt.excluded, field) for field in MUTABLE_POSITION_FIELDS}

def _chunked(rows: list[dict], size: int) -> Iterator[list[dict]]:
    for start in range(0, len(rows), size):
        yield rows[start : start + size]

def upsert_position_events(
    db: Session,
    records: Iterable[PositionEventIngest | dict],
    *,
    chunk_size: int = UPSERT_CHUNK_SIZE
) -> int:
    rows = [
        record.model_dump() if isinstance(record, PositionEventIngest) else dict(record)
        for record in records
    ]
    if not rows:
        return 0

    rows = list(
        {(r["session_key"], r["driver_number"], r["date"]): r for r in rows}.values()
    )

    total = 0
    for chunk in _chunked(rows, chunk_size):
        stmt = insert(PositionEvent).values(chunk)
        upsert_stmt = stmt.on_conflict_do_update(
            index_elements=["session_key", "driver_number", "date"],
            set_=_build_position_update_set(stmt)
        )
        db.execute(upsert_stmt).rowcount or 0
        total += len(chunk)
    return total

def load_position_events(db: Session, session_key: int) -> list[PositionEvent]:
    stmt = (
        select(PositionEvent)
        .where(PositionEvent.session_key == session_key)
        .order_by(PositionEvent.date.asc(), PositionEvent.id.asc())
    )
    return list(db.scalars(stmt).all())