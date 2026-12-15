from sqlalchemy import and_, exists, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.lap import Lap
from app.models.session import RaceSession
from app.models.track_outline import TrackOutline


def upsert_track_outline(
    db: Session,
    *,
    circuit_key: int,
    year: int,
    session_key: int,
    driver_number: int,
    lap_number: int,
    points: list[list[int]],
) -> None:
    stmt = insert(TrackOutline).values(
        circuit_key=circuit_key,
        year=year,
        session_key=session_key,
        driver_number=driver_number,
        lap_number=lap_number,
        points=points,
    )
    db.execute(
        stmt.on_conflict_do_update(
            index_elements=["circuit_key", "year"],
            set_={
                "session_key": stmt.excluded.session_key,
                "driver_number": stmt.excluded.driver_number,
                "lap_number": stmt.excluded.lap_number,
                "points": stmt.excluded.points,
            },
        )
    )


def load_track_outline_for_session(db: Session, session_key: int) -> TrackOutline | None:
    """The outline for a session's circuit and year (shared by every session of that weekend)."""
    stmt = (
        select(TrackOutline)
        .join(
            RaceSession,
            and_(
                RaceSession.circuit_key == TrackOutline.circuit_key,
                RaceSession.year == TrackOutline.year,
            ),
        )
        .where(RaceSession.session_key == session_key)
    )
    return db.scalars(stmt).first()


def load_race_sessions_needing_outline(
    db: Session,
    *,
    start_year: int,
    end_year: int,
    limit: int | None = None,
) -> list[RaceSession]:
    """Grand Prix races that have laps loaded but no outline yet for their circuit and year."""
    has_laps = exists().where(Lap.session_key == RaceSession.session_key)
    has_outline = exists().where(
        and_(
            TrackOutline.circuit_key == RaceSession.circuit_key,
            TrackOutline.year == RaceSession.year,
        )
    )
    stmt = (
        select(RaceSession)
        .where(
            RaceSession.year.between(start_year, end_year),
            RaceSession.is_cancelled.is_(False),
            RaceSession.session_name == "Race",
            has_laps,
            ~has_outline,
        )
        .order_by(RaceSession.date_start.asc(), RaceSession.session_key.asc())
    )
    if limit is not None:
        stmt = stmt.limit(limit)
    return list(db.scalars(stmt).all())