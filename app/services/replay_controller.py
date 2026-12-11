from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol

from app.services.replay_clock import ReplayClock, advance_and_collect


class ProjectionConsumer(Protocol):
    def apply_events(self, events: list[Any]) -> Any | None: ...


@dataclass
class ControllerSnapshot:
    sequence: int
    current_time: datetime
    is_playing: bool
    speed: float
    updates: dict[str, Any]


class ReplayController:
    def __init__(
        self,
        clock: ReplayClock,
        events: list[Any],
        projections: dict[str, ProjectionConsumer],
        initial_index: int = 0,
    ) -> None:
        self.clock = clock
        self.events = events
        self.projections = projections
        self.index = initial_index
        self._sequence = 0

    def play(self) -> None:
        self.clock.play()

    def pause(self) -> None:
        self.clock.pause()

    def set_speed(self, speed: float) -> None:
        self.clock.set_speed(speed)

    def _emit_if_changed(self, updates: dict[str, Any]) -> ControllerSnapshot | None:
        if not updates:
            return None
        self._sequence += 1
        return ControllerSnapshot(
            sequence=self._sequence,
            current_time=self.clock.current_time,
            is_playing=not self.clock.is_paused,
            speed=self.clock.speed,
            updates=updates,
        )

    def tick(self, real_delta_seconds: float) -> ControllerSnapshot | None:
        if self.clock.is_paused or self.index >= len(self.events):
            return None

        step, self.index = advance_and_collect(
            self.clock,
            self.events,
            self.index,
            real_delta_seconds,
        )
        if not step.events:
            return None

        updates: dict[str, Any] = {}
        for name, projection in self.projections.items():
            state = projection.apply_events(step.events)
            if state is not None:
                updates[name] = state

        return self._emit_if_changed(updates)

    def seek(self, target_time: datetime) -> ControllerSnapshot | None:
        # Delegate seek validation/clamping to ReplayClock, then rebuild state
        # cleanly up to target_time so projections never hold stale future state.
        self.clock.seek(target_time)
        ...
