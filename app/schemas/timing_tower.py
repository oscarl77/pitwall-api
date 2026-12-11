from datetime import datetime
from pydantic import BaseModel


class TowerDriver(BaseModel):
    driver_number: int
    name_acronym: str | None = None
    full_name: str | None = None
    team_name: str | None = None
    team_colour: str | None = None


class PositionTransition(BaseModel):
    date: datetime
    driver_number: int
    position: int | None = None


class TimingTowerReplayRead(BaseModel):
    session_key: int
    session_start: datetime | None = None
    session_end: datetime | None = None
    drivers: list[TowerDriver]
    transitions: list[PositionTransition]
