from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.sessions import load_replayable_sessions, load_years_with_data
from app.schemas.meeting import MeetingRead, SessionSummary

router = APIRouter(prefix="/meetings", tags=["meetings"])

@router.get("/years", response_model=list[int])
def list_years(db: Session = Depends(get_db)) -> list[int]:
    return load_years_with_data(db)

@router.get("", response_model=list(MeetingRead))
def list_meetings(
    year: int = Query(ge=2022, le=2100),
    db: Session = Depends(get_db)
) -> list[MeetingRead]:
    meetings: dict[int, MeetingRead] = {}
    for s in load_replayable_sessions(db, year):
        meeting = meetings.get(s.meeting_key)
        if meeting is None:
            meeting = meetings[s.meeting_key] = MeetingRead(
                meeting_key=s.meeting_key,
                circuit_short_name=s.circuit_short_name,
                country_name=s.country_name,
                date_start=s.date_start,
                sessions=[]
            )
        meeting.sessions.append(SessionSummary.model_validate(s))
    return  list(meetings.values())