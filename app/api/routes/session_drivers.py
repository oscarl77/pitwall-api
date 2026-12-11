from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.session_driver import SessionDriver
from app.repositories.session_drivers import upsert_session_drivers
from app.schemas.session_driver import SessionDriverIngest, SessionDriverRead

router = APIRouter(prefix="/session-drivers", tags=["session-drivers"])


@router.get("", response_model=list[SessionDriverRead])
def list_session_drivers(
    session_key: int = Query(..., description="Filter drivers by session_key"),
    driver_number: int | None = Query(default=None, description="Optional driver_number filter"),
    db: Session = Depends(get_db),
) -> list[SessionDriver]:
    stmt = select(SessionDriver).where(SessionDriver.session_key == session_key)
    if driver_number is not None:
        stmt = stmt.where(SessionDriver.driver_number == driver_number)
    stmt = stmt.order_by(SessionDriver.driver_number.asc())
    return list(db.scalars(stmt).all())


@router.get("/{session_key}/{driver_number}", response_model=SessionDriverRead)
def get_session_driver(
    session_key: int,
    driver_number: int,
    db: Session = Depends(get_db),
) -> SessionDriver:
    driver_obj = db.scalar(
        select(SessionDriver).where(
            SessionDriver.session_key == session_key,
            SessionDriver.driver_number == driver_number,
        )
    )
    if driver_obj is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session driver not found.",
        )
    return driver_obj


@router.post("/ingest", response_model=list[SessionDriverRead], status_code=status.HTTP_200_OK)
def ingest_session_drivers(
    payload: list[SessionDriverIngest],
    db: Session = Depends(get_db),
) -> list[SessionDriver]:
    upsert_session_drivers(db, payload)
    db.commit()
    if not payload:
        return []
    session_keys = {item.session_key for item in payload}
    return list(
        db.scalars(
            select(SessionDriver)
            .where(SessionDriver.session_key.in_(session_keys))
            .order_by(SessionDriver.session_key.asc(), SessionDriver.driver_number.asc())
        ).all()
    )
