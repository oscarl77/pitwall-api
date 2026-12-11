# app/services/replay_session.py
import asyncio
from datetime import datetime, timezone

from app.schemas.replay import (
    ClockStateSchema,
    CursorStateSchema,
    ReplaySnapshotSchema,
    TimingTowerRowSchema,
)
from app.services.replay_controller import ControllerSnapshot, ReplayController
from app.services.timing_tower_replay import TimingTowerRow, TimingTowerState

class ReplaySession:
    def __init__(
        self,
        session_key: int,
        controller: ReplayController,
        tower: TimingTowerState,
    ) -> None:
        self.session_key = session_key
        self.controller = controller
        self.tower = tower
        self.lock = asyncio.Lock()
        self.seq = 0
        self.seek_epoch = 0

    def _serialize_tower(
        self, rows: list[TimingTowerRow] | None
    ) -> list[TimingTowerRowSchema] | None:
        if rows is None:
            return None
        return [
            TimingTowerRowSchema(
                position=r.position,
                driver_number=r.driver_number,
                acronym=r.acronym,
                team_name=r.team_name,
            )
            for r in rows
        ]

    def _current_tower_rows(self) -> list[TimingTowerRow]:
        """Materialize full current tower rows for init/seek snapshots."""
        if self.controller.index == 0:
            return []
        materialize = TimingTowerState(driver_meta=self.tower._driver_meta)
        rows = materialize.apply_events(self.controller.events[: self.controller.index])
        return rows or []

    def _build_snapshot(
        self,
        reason: str,
        tower_rows: list[TimingTowerRow] | None,
    ) -> ReplaySnapshotSchema:
        self.seq += 1
        current_utc = self.controller.clock.current_time.astimezone(timezone.utc)
        return ReplaySnapshotSchema(
            seq=self.seq,
            seek_epoch=self.seek_epoch,
            session_key=self.session_key,
            reason=reason,  # type: ignore[arg-type]
            clock=ClockStateSchema(
                current_time=current_utc,
                is_paused=self.controller.clock.is_paused,
                speed=self.controller.clock.speed,
            ),
            cursor=CursorStateSchema(
                index=self.controller.index,
                total_events=len(self.controller.events),
            ),
            projections={"timing_tower": self._serialize_tower(tower_rows)},
        )

    async def init_snapshot(self) -> ReplaySnapshotSchema:
        async with self.lock:
            return self._build_snapshot("init", self._current_tower_rows())

    async def tick(self, real_delta_seconds: float) -> ReplaySnapshotSchema | None:
        async with self.lock:
            if self.controller.clock.is_paused:
                return None

            ctrl_snap: ControllerSnapshot | None = self.controller.tick(real_delta_seconds)
            if ctrl_snap is None:
                return None

            # Extract projection updates from ctrl_snap according to ControllerSnapshot's fields,
            # e.g. ctrl_snap.projections.get("timing_tower") if ctrl_snap has `.projections`
            tower_rows = getattr(ctrl_snap, "projections", {}).get("timing_tower") if hasattr(ctrl_snap, "projections") else None
            return self._build_snapshot("tick", tower_rows)

    async def seek(self, target_time: datetime) -> ReplaySnapshotSchema:
        async with self.lock:
            self.seek_epoch += 1
            self.controller.seek(target_time)
            return self._build_snapshot("seek", self._current_tower_rows())

    async def play(self) -> ReplaySnapshotSchema:
        async with self.lock:
            self.controller.clock.is_paused = False
            return self._build_snapshot("play", None)

    async def pause(self) -> ReplaySnapshotSchema:
        async with self.lock:
            self.controller.clock.is_paused = True
            return self._build_snapshot("pause", None)

    async def set_speed(self, speed: float) -> ReplaySnapshotSchema:
        async with self.lock:
            self.controller.clock.speed = speed
            return self._build_snapshot("set_speed", None)