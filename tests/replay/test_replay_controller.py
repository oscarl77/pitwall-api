from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from app.services.replay_clock import ReplayClock
from app.services.replay_controller import ReplayController
from app.services.timing_tower_replay import TimingTowerState


@dataclass(frozen=True)
class FakePositionEvent:
    date: datetime
    id: int
    driver_number: int
    position: int | None


def test_forward_tick_backward_seek_and_pre_start_seek() -> None:
    base = datetime(2026, 7, 19, 13, 4, 0, tzinfo=timezone.utc)
    events = [
        FakePositionEvent(date=base, id=1, driver_number=1, position=1),
        FakePositionEvent(date=base + timedelta(seconds=5), id=2, driver_number=44, position=2),
        FakePositionEvent(date=base + timedelta(seconds=10), id=3, driver_number=1, position=2),
        FakePositionEvent(date=base + timedelta(seconds=10), id=4, driver_number=44, position=1),
    ]

    clock = ReplayClock(
        current_time=base - timedelta(seconds=10),
        speed=1.0,
        is_paused=False,
        max_real_step_seconds=60.0
    )
    tower = TimingTowerState(driver_meta={1: ("VER", "Red Bull", "3671C6"), 44: ("HAM", "Ferrari", "F91536")})
    controller = ReplayController(clock=clock, events=events, projections={"timing_tower": tower})

    # Seek before first event -> no events replayed yet
    pre_snap = controller.seek(base - timedelta(seconds=5))
    assert controller.index == 0
    assert pre_snap.updates["timing_tower"] is None

    # Tick forward past t+10s -> VER P1, HAM P2
    snap_1 = controller.tick(10.0)
    assert snap_1 is not None
    assert [r.driver_number for r in snap_1.updates["timing_tower"]] == [1, 44]

    # Tick forward past t+10s -> HAM P1, VER P2
    snap_2 = controller.tick(5.0)
    assert snap_2 is not None
    assert [r.driver_number for r in snap_2.updates["timing_tower"]] == [44, 1]

    # Backward seek to t+5s -> resets & rebuilds VER P1, HAM P2, cursor at index 2
    back_snap = controller.seek(base + timedelta(seconds=5))
    assert controller.index == 2
    assert [r.driver_number for r in back_snap.updates["timing_tower"]] == [1, 44]

    # Post-seek tick forward to t+10s -> replays id=3 and id=4 cleanly, restoring [44, 1]
    post_seek_snap = controller.tick(5.0)
    assert post_seek_snap is not None
    assert controller.index == 4
    assert [r.driver_number for r in post_seek_snap.updates["timing_tower"]] == [44, 1]