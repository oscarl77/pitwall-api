from datetime import datetime, timedelta, timezone

from app.services.lap_timeline import LapTimeline

T0 = datetime(2026, 7, 19, 13, 0, 0, tzinfo=timezone.utc)


def _t(seconds: int) -> datetime:
    return T0 + timedelta(seconds=seconds)


def test_uses_earliest_start_across_drivers() -> None:
    # Lap 2 begins at +100s for the leader, +104s for a driver a few seconds behind.
    timeline = LapTimeline([(1, _t(0)), (1, _t(2)), (2, _t(104)), (2, _t(100))])

    assert timeline.lap_at(_t(99)) == 1
    assert timeline.lap_at(_t(100)) == 2
    assert timeline.total_laps == 2


def test_before_first_lap_is_none() -> None:
    timeline = LapTimeline([(1, _t(10))])
    assert timeline.lap_at(_t(9)) is None
    assert timeline.lap_at(_t(10)) == 1


def test_after_the_end_stays_on_the_last_lap() -> None:
    timeline = LapTimeline([(1, _t(0)), (2, _t(100))])
    assert timeline.lap_at(_t(100_000)) == 2


def test_missing_start_times_are_skipped_but_counted_in_total() -> None:
    timeline = LapTimeline([(1, None), (1, _t(0)), (2, None)])
    assert timeline.lap_at(_t(50)) == 1
    assert timeline.total_laps == 2


def test_no_laps_means_no_counter() -> None:
    timeline = LapTimeline([])
    assert timeline.lap_at(_t(0)) is None
    assert timeline.total_laps is None