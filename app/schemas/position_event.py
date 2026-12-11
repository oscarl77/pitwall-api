from datetime import datetime
from pydantic import BaseModel, ConfigDict


class PositionEventBase(BaseModel):
    session_key: int
    meeting_key: int | None = None
    driver_number: int
    date: datetime
    position: int | None = None


class PositionEventIngest(PositionEventBase):
    """Schema for validating/normalizing incoming position records from OpenF1."""

    model_config = ConfigDict(extra="ignore")


class PositionEventRead(PositionEventBase):
    """Schema for returning persisted position events."""

    id: int

    model_config = ConfigDict(from_attributes=True)
