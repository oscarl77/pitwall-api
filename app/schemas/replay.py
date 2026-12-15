from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class TimingTowerRowSchema(BaseModel):
    position: int | None
    driver_number: int
    acronym: str | None = None
    team_name: str | None = None
    team_colour: str | None = None


class ClockStateSchema(BaseModel):
    current_time: datetime
    is_paused: bool
    speed: float


class CursorStateSchema(BaseModel):
    index: int
    total_events: int


class ReplaySnapshotSchema(BaseModel):
    type: Literal["snapshot"] = "snapshot"
    seq: int
    seek_epoch: int
    session_key: int
    session_start: datetime | None = None
    session_end: datetime | None = None
    session_name: str | None = None
    circuit_short_name: str | None = None
    year: int | None = None
    lap: int | None = None
    total_laps: int | None = None
    reason: Literal["init", "tick", "seek", "play", "pause", "set_speed"]
    clock: ClockStateSchema
    cursor: CursorStateSchema
    projections: dict[str, list[TimingTowerRowSchema] | None]


class PlayCommand(BaseModel):
    type: Literal["play"]
    cmd_id: str | None = None


class PauseCommand(BaseModel):
    type: Literal["pause"]
    cmd_id: str | None = None


class SetSpeedCommand(BaseModel):
    type: Literal["set_speed"]
    speed: float = Field(gt=0)
    cmd_id: str | None = None


class SeekCommand(BaseModel):
    type: Literal["seek"]
    target_time: datetime
    client_seek_id: int | None = None
    cmd_id: str | None = None
