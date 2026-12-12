from bisect import bisect_right
from datetime import timedelta
import pytest
from sqlalchemy.orm import Session

from app.services.replay_clock import ReplayClock
from app.services.replay_controller import ReplayController
from app.services.timing_tower_replay import TimingTowerRow, TimingTowerState
from app.repositories.position_events import load_position_events


def _standings_at(events: list, target_time) -> list[tuple[int, int | None]]:
    """Materialize expected (driver_number, position) ordering up to target_time."""
    cutoff = bisect_right([e.date for e in events], target_time)
    oracle_tower = TimingTowerState()
    if cutoff == 0:
        return []
    rows: list[TimingTowerRow] | None = oracle_tower.apply_events(events[:cutoff])
    if not rows:
        return []
    return [(r.driver_number, r.position) for r in rows]


def _current_standings_from_controller(
    controller: ReplayController, events: list
) -> list[tuple[int, int | None]]:
    """Rebuild current standings from events already passed by controller.index."""
    if controller.index == 0:
        return []
    oracle_tower = TimingTowerState()
    rows = oracle_tower.apply_events(events[: controller.index])
    return [(r.driver_number, r.position) for r in rows] if rows else []


def test_db_replay_seek_and_retick_invariants(dev_db_session: Session) -> None:
    events = load_position_events(dev_db_session, session_key=11334)
    if len(events) < 2:
        pytest.skip("No position_events rows for session_key=11334 in test DB")

    for prev, curr in zip(events, events[1:]):
        assert (prev.date, prev.id) <= (curr.date, curr.id)

    start_time = events[0].date - timedelta(seconds=10)
    t_mid = events[len(events) // 2].date
    t_later = events[-1].date

    clock = ReplayClock(
        current_time=start_time,
        speed=1.0,
        is_paused=False,
        max_real_step_seconds=86400.0,
    )
    tower = TimingTowerState()
    controller = ReplayController(
        clock=clock,
        events=events,
        projections={"timing_tower": tower},
    )

    # Pre-start seek leaves cursor at 0
    controller.seek(start_time + timedelta(seconds=5))
    assert controller.index == 0

    # Advance forward to t_later
    total_delta = max(0.0, (t_later - clock.current_time).total_seconds())
    if total_delta > 0:
        controller.tick(total_delta)

    # Backward seek to t_mid and verify standings match deterministic fold at t_mid
    controller.seek(t_mid)
    assert _current_standings_from_controller(controller, events) == _standings_at(events, t_mid)

    # Re-tick forward to t_later and verify standings match full replay at t_later
    retick_delta = max(0.0, (t_later - clock.current_time).total_seconds())
    if retick_delta > 0:
        controller.tick(retick_delta)
    assert _current_standings_from_controller(controller, events) == _standings_at(events, t_later)

