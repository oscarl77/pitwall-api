import asyncio
from datetime import datetime, timezone, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.repositories.position_events import load_position_events
from app.repositories.sessions import load_session_bounds, load_session_info
from app.repositories.session_drivers import load_session_driver_meta
from app.schemas.replay import (
    ClockStateSchema,
    CursorStateSchema,
    ReplaySnapshotSchema,
    TimingTowerRowSchema,
)
from app.services.replay_clock import ReplayClock
from app.services.replay_controller import ControllerSnapshot, ReplayController
from app.services.timing_tower_replay import TimingTowerRow, TimingTowerState

class ReplaySession:
    def __init__(
        self,
        session_key: int,
        controller: ReplayController,
        tower: TimingTowerState,
        session_start: datetime | None = None,
        session_end: datetime | None = None,
        session_name: str | None = None,
        circuit_short_name: str | None = None,
        year: int | None = None,
    ) -> None:
        self.session_key = session_key
        self.controller = controller
        self.tower = tower
        self.session_start = session_start
        self.session_end = session_end
        self.session_name = session_name
        self.circuit_short_name = circuit_short_name
        self.year = year
        self.lock = asyncio.Lock()
        self.seq = 0
        self.seek_epoch = 0

    def _serialise_tower(
        self,
        rows: list[TimingTowerRow] | None,
        *,
        empty_when_none: bool = False,
    ) -> list[TimingTowerRowSchema] | None:
        if rows is None:
            return [] if empty_when_none else None
        return [
            TimingTowerRowSchema(
                position=r.position,
                driver_number=r.driver_number,
                acronym=r.acronym,
                team_name=r.team_name,
                team_colour=r.team_colour
            )
            for r in rows
        ]

    def _session_fields(self) -> dict[str, datetime | None]:
            return {
                "session_start": self.session_start,
                "session_end": self.session_end,
                "session_name": self.session_name,
                "circuit_short_name": self.circuit_short_name,
                "year": self.year
            }

    def _from_controller_snapshot(
        self,
        ctrl_snap: ControllerSnapshot,
        reason: str,
        *,
        empty_tower_when_none: bool = False,
    ) -> ReplaySnapshotSchema:
        self.seq += 1
        current_utc = ctrl_snap.current_time.astimezone(timezone.utc)
        raw_tower: Any = ctrl_snap.updates.get("timing_tower")
        tower_rows = raw_tower if isinstance(raw_tower, list) else None

        return ReplaySnapshotSchema(
            seq=self.seq,
            seek_epoch=self.seek_epoch,
            session_key=self.session_key,
            reason=reason,  # type: ignore[arg-type]
            clock=ClockStateSchema(
                current_time=current_utc,
                is_paused=not ctrl_snap.is_playing,
                speed=ctrl_snap.speed,
            ),
            cursor=CursorStateSchema(
                index=self.controller.index,
                total_events=len(self.controller.events),
            ),
            projections={
                "timing_tower": self._serialise_tower(
                    tower_rows,
                    empty_when_none=empty_tower_when_none,
                )
            },
            **self._session_fields()
        )

    async def init_snapshot(self) -> ReplaySnapshotSchema:
        async with self.lock:
            # Rebuild initial state at current_time without advancing seek_epoch
            ctrl_snap = self.controller.seek(self.controller.clock.current_time)
            return self._from_controller_snapshot(
                ctrl_snap,
                "init",
                empty_tower_when_none=True,
            )

    async def tick(self, real_delta_seconds: float) -> ReplaySnapshotSchema | None:
        async with self.lock:
            ctrl_snap = self.controller.tick(real_delta_seconds)
            if ctrl_snap is None:
                return None
            return self._from_controller_snapshot(ctrl_snap, "tick")

    async def seek(self, target_time: datetime) -> ReplaySnapshotSchema:
        async with self.lock:
            self.seek_epoch += 1
            ctrl_snap = self.controller.seek(target_time)
            return self._from_controller_snapshot(
                ctrl_snap,
                "seek",
                empty_tower_when_none=True,
            )

    async def play(self) -> ReplaySnapshotSchema:
        async with self.lock:
            self.controller.play()
            self.seq += 1
            current_utc = self.controller.clock.current_time.astimezone(timezone.utc)
            return ReplaySnapshotSchema(
                seq=self.seq,
                seek_epoch=self.seek_epoch,
                session_key=self.session_key,
                reason="play",
                clock=ClockStateSchema(
                    current_time=current_utc,
                    is_paused=self.controller.clock.is_paused,
                    speed=self.controller.clock.speed,
                ),
                cursor=CursorStateSchema(
                    index=self.controller.index,
                    total_events=len(self.controller.events),
                ),
                projections={"timing_tower": None},
                **self._session_fields()
            )

    async def pause(self) -> ReplaySnapshotSchema:
        async with self.lock:
            self.controller.pause()
            self.seq += 1
            current_utc = self.controller.clock.current_time.astimezone(timezone.utc)
            return ReplaySnapshotSchema(
                seq=self.seq,
                seek_epoch=self.seek_epoch,
                session_key=self.session_key,
                reason="pause",
                clock=ClockStateSchema(
                    current_time=current_utc,
                    is_paused=self.controller.clock.is_paused,
                    speed=self.controller.clock.speed,
                ),
                cursor=CursorStateSchema(
                    index=self.controller.index,
                    total_events=len(self.controller.events),
                ),
                projections={"timing_tower": None},
                **self._session_fields()
            )

    async def set_speed(self, speed: float) -> ReplaySnapshotSchema:
        async with self.lock:
            self.controller.set_speed(speed)
            self.seq += 1
            current_utc = self.controller.clock.current_time.astimezone(timezone.utc)
            return ReplaySnapshotSchema(
                seq=self.seq,
                seek_epoch=self.seek_epoch,
                session_key=self.session_key,
                reason="set_speed",
                clock=ClockStateSchema(
                    current_time=current_utc,
                    is_paused=self.controller.clock.is_paused,
                    speed=self.controller.clock.speed,
                ),
                cursor=CursorStateSchema(
                    index=self.controller.index,
                    total_events=len(self.controller.events),
                ),
                projections={"timing_tower": None},
                **self._session_fields()
            )


def create_replay_session(
    db: Session,
    session_key: int,
    *,
    driver_meta: dict[int, tuple[str | None, str | None, str | None]] | None = None,
    start_paused: bool = True,
    initial_speed: float = 1.0,
    lead_in_seconds: float = 10.0,
) -> ReplaySession:
    events = load_position_events(db, session_key=session_key)
    if not events:
        raise ValueError(f"No position_events found for session_key={session_key}")

    resolved_driver_meta = (
        load_session_driver_meta(db, session_key=session_key)
        if driver_meta is None
        else driver_meta
    )

    start_time = events[0].date - timedelta(seconds=lead_in_seconds)
    clock = ReplayClock(
        current_time=start_time,
        speed=initial_speed,
        is_paused=start_paused,
    )
    tower = TimingTowerState(driver_meta=resolved_driver_meta)
    controller = ReplayController(
        clock=clock,
        events=events,
        projections={"timing_tower": tower},
    )
    db_start, db_end = load_session_bounds(db, session_key)
    name, circuit, year = load_session_info(db, session_key)
    return ReplaySession(
        session_key=session_key,
        controller=controller,
        tower=tower,
        session_start=db_start,
        session_end=db_end,
        session_name=name,
        circuit_short_name=circuit,
        year=year
    )