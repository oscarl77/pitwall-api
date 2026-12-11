from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol

from app.services.replay_clock import ReplayClock, advance_and_collect


class ProjectionConsumer(Protocol):
    def apply_events(self, events: list[Any]) -> Any | None: ...

    def reset(self) -> None: ...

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
        self._event_dates = [event.date for event in events]
        self.projections = projections
        self.index = initial_index
        self._sequence = 0

    def play(self) -> None:
        self.clock.play()

    def pause(self) -> None:
        self.clock.pause()

    def set_speed(self, speed: float) -> None:
        self.clock.set_speed(speed)

    def _build_snapshot(
        self,
        updates: dict[str, Any],
        *,
        force: bool = False,
    ) -> ControllerSnapshot | None:
        if not updates and not force:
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

        return self._build_snapshot(updates)

    def seek(self, target_time: datetime) -> ControllerSnapshot:
        # Move ReplayClock to target_time (clamping/validation handled by clock if present).
        if hasattr(self.clock, "seek"):
            self.clock.seek(target_time)
        else:
            self.clock.current_time = target_time

        # Find all events with event.date <= target_time so state reflects target_time.
        end_index = bisect_right(self._event_dates, self.clock.current_time)
        prior_events = self.events[:end_index]
        self.index = end_index

        # Reset projections and rebuild state cleanly up to target_time.
        updates: dict[str, Any] = {}
        for name, projection in self.projections.items():
            projection.reset()
            state = projection.apply_events(prior_events) if prior_events else None
            # Emit current projection state on seek (even if None/empty) so UI resets cleanly.
            updates[name] = state

        snapshot = self._build_snapshot(updates, force=True)
        assert snapshot is not None
        return snapshot
