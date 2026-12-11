import asyncio
from datetime import timezone
from app.schemas.replay import ClockStateSchema, CursorStateSchema, ReplaySnapshotSchema, TimingTowerRowSchema
from app.services.replay_controller import ReplayController
from app.services.timing_tower_replay import TimingTowerRow


class ReplaySession:
    def __init__(self, session_key: int, controller: ReplayController, tower) -> None:
        self.session_key = session_key
        self.controller = controller
        self.tower = tower
        self.lock = asyncio.Lock()
        self.seq = 0
        self.seek_epoch = 0

    def _serialize_tower(self, rows: list[TimingTowerRow] | None) -> list[TimingTowerRowSchema] | None:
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

    def build_snapshot(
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
            projections={
                "timing_tower": self._serialize_tower(tower_rows),
            },
        )
