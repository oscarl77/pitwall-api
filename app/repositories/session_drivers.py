from collections.abc import Iterable
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.session_driver import SessionDriver
from app.schemas.session_driver import SessionDriverIngest

MUTABLE_DRIVER_FIELDS: tuple[str, ...] = (
    "meeting_key",
    "name_acronym",
    "broadcast_name",
    "full_name",
    "first_name",
    "last_name",
    "team_name",
    "team_colour",
    "headshot_url",
)


def _build_driver_update_set(stmt) -> dict[str, object]:
    # stmt.excluded exposes the incoming candidate row values on conflict
    return {field: getattr(stmt.excluded, field) for field in MUTABLE_DRIVER_FIELDS}

def _clean_optional_str(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned if cleaned else None

def upsert_session_drivers(
    db: Session,
    records: Iterable[SessionDriverIngest | dict],
) -> int:
    rows = [
        record.model_dump() if isinstance(record, SessionDriverIngest) else dict(record)
        for record in records
    ]
    if not rows:
        return 0

    stmt = insert(SessionDriver).values(rows)
    upsert_stmt = stmt.on_conflict_do_update(
        index_elements=["session_key", "driver_number"],
        set_=_build_driver_update_set(stmt),
    )
    result = db.execute(upsert_stmt)
    return result.rowcount or 0

def load_session_driver_meta(
    db: Session,
    session_key: int
) -> dict[int, tuple[str | None, str | None]]:
    stmt = (
        select(
            SessionDriver.driver_number,
            SessionDriver.name_acronym,
            SessionDriver.team_name,
            SessionDriver.team_colour
        )
        .where(SessionDriver.session_key == session_key)
    )
    rows = db.execute(stmt).all()

    driver_meta: dict[int, tuple[str | None, str | None, str | None]] = {}
    for driver_number, name_acronym, team_name, team_colour in rows:
        driver_meta[int(driver_number)] = (
            _clean_optional_str(name_acronym),
            _clean_optional_str(team_name),
            _clean_optional_str(team_colour)
        )
    return driver_meta