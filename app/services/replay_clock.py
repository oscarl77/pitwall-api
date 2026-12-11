from dataclasses import dataclass
from datetime import datetime, timedelta
from datetime import datetime
from typing import Any, Protocol

@dataclass
class ReplayClock:
    current_time: datetime
    speed: float = 1.0
    is_paused: bool = False
    max_real_step_seconds: float = 0.5

    def __post_init__(self) -> None:
        if self.speed <= 0:
            raise ValueError("speed must be greater than 0.")
        if self.max_real_step_seconds <= 0:
            raise ValueError("max_real_step_seconds must be greater than 0.")

    def set_speed(self, speed: float) -> None:
        if speed <= 0:
            raise ValueError("Speed must be greater than 0")
        self.speed = speed

    def pause(self) -> None:
        self.is_paused = True

    def play(self) -> None:
        self.is_paused = False

    def seek(self, target_time: datetime) -> None:
        self.current_time = target_time

    def tick(self, real_delta_seconds: float) -> datetime:
        """Advance virtual replay time by clamped wall-clock delta scaled by speed"""
        if self.is_paused or real_delta_seconds <= 0:
            return self.current_time
        clamped_real = min(real_delta_seconds, self.max_real_step_seconds)
        virtual_delta = timedelta(seconds=clamped_real * self.speed)
        self.current_time += virtual_delta
        return self.current_time

    def jump_to(self, target_time: datetime) -> datetime:
        """Snap cursor forward (or backward) to a specific timestamp."""
        self.current_time = target_time
        return self.current_time


class Timestamped(Protocol):
    date: datetime


@dataclass
class ClockStepResult:
    previous_time: datetime
    current_time: datetime
    events: list[Any]


def advance_and_collect(
    clock: ReplayClock,
    sorted_events: list[Any],
    start_index: int,
    real_delta_seconds: float,
) -> tuple[ClockStepResult, int]:
    prev_time = clock.current_time
    new_time = clock.tick(real_delta_seconds)

    if new_time <= prev_time:
        return ClockStepResult(prev_time, new_time, []), start_index

    idx = start_index
    due: list[Any] = []
    n = len(sorted_events)
    while idx < n and sorted_events[idx].date <= new_time:
        if sorted_events[idx].date > prev_time:
            due.append(sorted_events[idx])
        idx += 1

    return ClockStepResult(prev_time, new_time, due), idx

        