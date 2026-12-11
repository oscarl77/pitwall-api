from collections.abc import Iterable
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
