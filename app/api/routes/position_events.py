from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.position_event import PositionEvent
from app.repositories.position_events import upsert_position_events
from app.schemas.position_event import PositionEventIngest, PositionEventRead

router = APIRouter(prefix="/position-events", tags=["position-events"])


@router.get("", response_model=list[PositionEventRead])
def list_position_events(
    session_key: int = Query(..., description="Filter position events by session_key"),
    driver_number: int | None = Query(
        default=None,
        description="Optional driver_number filter for single-driver replay",
    ),
    db: Session = Depends(get_db),
) -> list[PositionEvent]:
    stmt = select(PositionEvent).where(PositionEvent.session_key == session_key)
    if driver_number is not None:
        stmt = stmt.where(PositionEvent.driver_number == driver_number)
    stmt = stmt.order_by(PositionEvent.date.asc(), PositionEvent.driver_number.asc())
    return list(db.scalars(stmt).all())


@router.post("/ingest", response_model=dict[str, int], status_code=status.HTTP_200_OK)
def ingest_position_events(
    payload: list[PositionEventIngest],
    db: Session = Depends(get_db),
) -> dict[str, int]:
    upserted = upsert_position_events(db, payload)
    db.commit()
    return {"upserted": upserted}
