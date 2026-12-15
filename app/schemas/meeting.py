from datetime import datetime

from pydantic import BaseModel, ConfigDict

class SessionSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    session_key: int
    session_name: str
    session_type: str
    date_start: datetime | None

class MeetingRead(BaseModel):
    meeting_key: int
    circuit_short_name: str
    country_name: str | None
    date_start: datetime | None
    sessions: list[SessionSummary]
