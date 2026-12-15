from datetime import datetime

from pydantic import BaseModel, ConfigDict


class LapBase(BaseModel):
    session_key: int
    meeting_key: int | None = None
    driver_number: int
    lap_number: int
    date_start: datetime | None = None
    lap_duration: float | None = None
    duration_sector_1: float | None = None
    duration_sector_2: float | None = None
    duration_sector_3: float | None = None
    i1_speed: int | None = None
    i2_speed: int | None = None
    st_speed: int | None = None
    is_pit_out_lap: bool | None = None


class LapIngest(LapBase):
    """Schema for validating/normalizing incoming lap records from OpenF1."""

    model_config = ConfigDict(extra="ignore")


class LapRead(LapBase):
    """Schema for returning persisted laps."""

    id: int

    model_config = ConfigDict(from_attributes=True)