from collections.abc import Iterable, Iterator
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.lap import Lap
from app.schemas.lap import LapIngest

KEY_FIELDS: tuple[str, ...] = ("session_key", "driver_number", "lap_number")

MUTABLE_LAP_FIELDS: tuple[str, ...] = (
    "meeting_key",
    "date_start",
    "lap_duration",
    "duration_sector_1",
    "duration_sector_2",
    "duration_sector_3",
    "i1_speed",
    "i2_speed",
    "st_speed",
    "is_pit_out_lap",
)

UPSERT_CHUNK_SIZE = 2000


def _chunked(rows: list[dict], size: int) -> Iterator[list[dict]]:
    for start in range(0, len(rows), size):
        yield rows[start : start + size]


def upsert_laps(
    db: Session,
    records: Iterable[LapIngest | dict],
    *,
    chunk_size: int = UPSERT_CHUNK_SIZE,
) -> int:
    rows = [
        record.model_dump() if isinstance(record, LapIngest) else dict(record)
        for record in records
    ]
    if not rows:
        return 0

    # ON CONFLICT DO UPDATE cannot touch the same row twice in one statement,
    # so keep one row per unique key (the last one wins).
    rows = list({tuple(r[f] for f in KEY_FIELDS): r for r in rows}.values())

    total = 0
    for chunk in _chunked(rows, chunk_size):
        stmt = insert(Lap).values(chunk)
        upsert_stmt = stmt.on_conflict_do_update(
            index_elements=list(KEY_FIELDS),
            set_={field: getattr(stmt.excluded, field) for field in MUTABLE_LAP_FIELDS},
        )
        db.execute(upsert_stmt)
        total += len(chunk)
    return total

def load_laps(db: Session, session_key: int) -> list[Lap]:
    stmt = (
        select(Lap)
        .where(Lap.session_key == session_key)
        .order_by(Lap.lap_number.asc(), Lap.driver_number.asc())
    )
    return list(db.scalars(stmt).all())

def load_lap_starts(db: Session, session_key: int) -> list[tuple[int, datetime | None]]:
    rows = db.execute(
        select(Lap.lap_number, Lap.date_start).where(Lap.session_key == session_key)
    ).all()
    return [(r.lap_number, r.date_start) for r in rows]

def load_fastest_clean_lap(db: Session, session_key: int) -> Lap | None:
    stmt = (
        select(Lap)
        .where(
            Lap.session_key == session_key,
            Lap.lap_number > 1,
            Lap.lap_duration.is_not(None),
            Lap.date_start.is_not(None),
            Lap.is_pit_out_lap.is_not(True),
        )
        .order_by(Lap.lap_duration.asc(), Lap.driver_number.asc())
        .limit(1)
    )
    return db.scalars(stmt).first()
