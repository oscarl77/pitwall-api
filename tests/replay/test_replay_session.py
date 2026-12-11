import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import pytest

from app.services.replay_clock import ReplayClock
from app.services.replay_controller import ReplayController
from app.services.replay_session import ReplaySession
from app.services.timing_tower_replay import TimingTowerState


@dataclass(frozen=True)
class _FakePositionEvent:
    id: int
    session_key: int
    driver_number: int
    date: datetime
    position: int | None


def _build_session(start_paused: bool = False) -> tuple[ReplaySession, datetime]:
    base = datetime(2026, 7, 19, 13, 4, 0, tzinfo=timezone.utc)
    start_time = base - timedelta(seconds=10)

    events = [
        _FakePositionEvent(1, 11334, 1, base + timedelta(seconds=1), 1),
        _FakePositionEvent(2, 11334, 44, base + timedelta(seconds=2), 2),
        _FakePositionEvent(3, 11334, 1, base + timedelta(seconds=5), 2),
        _FakePositionEvent(4, 11334, 44, base + timedelta(seconds=5), 1),
        _FakePositionEvent(5, 11334, 4, base + timedelta(seconds=9), 3),
    ]

    clock = ReplayClock(
        current_time=start_time,
        speed=1.0,
        is_paused=start_paused,
        max_real_step_seconds=86400.0,
    )
    tower = TimingTowerState(
        driver_meta={
            1: ("VER", "Red Bull Racing", "3671C6"),
            44: ("HAM", "Ferrari", "F91536"),
            4: ("NOR", "McLaren", 'F58020'),
        }
    )
    controller = ReplayController(
        clock=clock,
        events=events,
        projections={"timing_tower": tower},
    )
    session = ReplaySession(
        session_key=11334,
        controller=controller,
        tower=tower,
    )
    return session, base


@pytest.mark.asyncio
async def test_init_snapshot_and_paused_tick_noop() -> None:
    session, _ = _build_session(start_paused=True)

    init_snap = await session.init_snapshot()
    assert init_snap.reason == "init"
    assert init_snap.seq == 1
    assert init_snap.seek_epoch == 0
    assert init_snap.clock.is_paused is True
    assert init_snap.projections["timing_tower"] == []

    # Paused tick should not advance clock or emit a snapshot
    tick_snap = await session.tick(15.0)
    assert tick_snap is None
    assert session.seq == 1


@pytest.mark.asyncio
async def test_play_tick_pause_and_set_speed() -> None:
    session, base = _build_session(start_paused=True)
    await session.init_snapshot()

    play_snap = await session.play()
    assert play_snap.reason == "play"
    assert play_snap.clock.is_paused is False
    assert play_snap.seq == 2
    assert play_snap.seek_epoch == 0

    # Advance 12s from (base - 10s) -> reaches base + 2s (events 1 and 2 due)
    tick_snap = await session.tick(12.0)
    assert tick_snap is not None
    assert tick_snap.reason == "tick"
    assert tick_snap.seq == 3
    assert tick_snap.clock.current_time == base + timedelta(seconds=2)
    tower_rows = tick_snap.projections["timing_tower"]
    assert tower_rows is not None
    assert [(r.position, r.driver_number) for r in tower_rows] == [(1, 1), (2, 44)]

    speed_snap = await session.set_speed(4.0)
    assert speed_snap.reason == "set_speed"
    assert speed_snap.clock.speed == 4.0
    assert speed_snap.seq == 4

    pause_snap = await session.pause()
    assert pause_snap.reason == "pause"
    assert pause_snap.clock.is_paused is True
    assert pause_snap.seq == 5


@pytest.mark.asyncio
async def test_seek_increments_epoch_and_reconstructs_standings() -> None:
    session, base = _build_session(start_paused=False)
    await session.init_snapshot()

    # Jump to base + 5s (driver 44 overtakes driver 1)
    snap_1 = await session.seek(base + timedelta(seconds=5))
    assert snap_1.reason == "seek"
    assert snap_1.seek_epoch == 1
    assert snap_1.cursor.index == 4
    rows_1 = snap_1.projections["timing_tower"]
    assert rows_1 is not None
    assert [(r.position, r.driver_number) for r in rows_1] == [(1, 44), (2, 1)]

    # Seek backward to base + 1s (only event 1 applied)
    snap_2 = await session.seek(base + timedelta(seconds=1))
    assert snap_2.seek_epoch == 2
    assert snap_2.cursor.index == 1
    rows_2 = snap_2.projections["timing_tower"]
    assert rows_2 is not None
    assert [(r.position, r.driver_number) for r in rows_2] == [(1, 1)]

    assert snap_2.seq > snap_1.seq


@pytest.mark.asyncio
async def test_concurrent_ticks_and_seeks_stay_serialized() -> None:
    session, base = _build_session(start_paused=False)
    await session.init_snapshot()

    targets = [
        base + timedelta(seconds=1),
        base + timedelta(seconds=5),
        base + timedelta(seconds=9),
        base + timedelta(seconds=2),
    ]

    async def _do_seeks() -> list[int]:
        seqs: list[int] = []
        for t in targets:
            s = await session.seek(t)
            seqs.append(s.seq)
        return seqs

    async def _do_ticks() -> list[int]:
        seqs: list[int] = []
        for _ in range(6):
            s = await session.tick(0.5)
            if s is not None:
                seqs.append(s.seq)
            await asyncio.sleep(0)
        return seqs

    seek_seqs, tick_seqs = await asyncio.gather(_do_seeks(), _do_ticks())

    all_seqs = seek_seqs + tick_seqs
    # No duplicate sequence numbers under lock contention
    assert len(all_seqs) == len(set(all_seqs))
    assert session.seek_epoch == len(targets)
