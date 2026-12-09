# Defines the shape of data crossing the HTTP boundary via Pydantic
# RaceSessionCreate for incoming requests, RaceSessionRead for outgoing reponses.

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

class RaceSessionCreate(BaseModel):
    season: int = Field(ge=1950, le=2100)
    round_number: int = Field(ge=1, le=50)
    circuit_name: str = Field(min_length=1, max_length=120)
    session_type: str = Field(min_length=1, max_length=32)
    starts_at: datetime | None = None

class RaceSessionRead(BaseModel):
    model_config = ConfigDict(from_attrubutes=True)
    id: uuid.UUID
    season: int
    round_number: int
    circuit_name: str
    session_type: str
    starts_at: datetime | None
    created_at: datetime