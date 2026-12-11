# Defines the shape of data crossing the HTTP boundary via Pydantic
# RaceSessionCreate for incoming requests, RaceSessionRead for outgoing reponses.

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

class RaceSessionCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")
    session_key: int = Field(gt=0)
    meeting_key: int = Field(gt=0)
    country_name: str | None = None
    circuit_key: int = Field(gt=0)
    circuit_short_name: str = Field(min_length=1, max_length=120)
    session_type: str = Field(min_length=1, max_length=32)
    session_name: str = Field(min_length=1, max_length=32)
    year: int = Field(ge=1950, le=2100)
    date_start: datetime | None = None
    date_end: datetime | None = None
    is_cancelled: bool = False

class RaceSessionRead(BaseModel):
    model_config = ConfigDict(from_attrubutes=True)
    id: uuid.UUID
    session_key: int
    meeting_key: int
    country_name: str
    circuit_key: int
    circuit_short_name: str
    session_type: str
    session_name: str
    year: int
    date_start: datetime | None
    date_end: datetime | None
    is_cancelled: bool
    created_at: datetime