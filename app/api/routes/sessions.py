import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.session import RaceSession
from app.schemas.session import RaceSessionCreate, RaceSessionRead

router = APIRouter(prefix="/sessions", tags=["sessions"])

@router.post("", response_model=RaceSessionRead, status_code=status.HTTP_201_CREATED)
def create_session(payload: RaceSessionCreate, db: Session = Depends(get_db)) -> RaceSession:
    session_obj = RaceSession(**payload.model_dump())
    db.add(session_obj)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A session with this season, round_number and session_type already exists.",
        ) from exc
    db.refresh(session_obj)
    return session_obj

@router.get("/{session_id}", response_model=RaceSessionRead)
def get_session(session_id: uuid.UUID, db: Session = Depends(get_db)) -> RaceSession:
    session_obj = db.scalar(select(RaceSession).where(RaceSession.id == session_id))
    if session_obj is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found."
        )
    return session_obj