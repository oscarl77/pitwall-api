from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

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