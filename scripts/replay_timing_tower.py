import argparse
import time
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.position_event import PositionEvent
from app.models.session_driver import SessionDriver
from app.services.replay_clock import ReplayClock, advance_and_collect
from app.services.timing_tower_replay import TimingTowerState


def run_timing_tower_demo(db: Session, session_key: int = 11334, speed: float = 10.0) -> None:
    drivers = db.scalars(
        select(SessionDriver).where(SessionDriver.session_key == session_key)
    ).all()
    driver_meta = {
        d.driver_number: (getattr(d, "name_acronym", None), getattr(d, "team_name", None))
        for d in drivers
    }

    events = db.scalars(
        select(PositionEvent)
        .where(PositionEvent.session_key == session_key)
        .order_by(PositionEvent.date.asc(), PositionEvent.id.asc())
    ).all()
    if not events:
        print(f"No position events found for session_key={session_key}")
        return

    print(f"Loaded {len(drivers)} drivers and {len(events)} position events.")
    print(f"Span: {events[0].date.isoformat()} -> {events[-1].date.isoformat()}")

    idx = 0
    initial_time = events[0].date
    initial_events = []
    while idx < len(events) and events[idx].date == initial_time:
        initial_events.append(events[idx])
        idx += 1

    clock = ReplayClock(current_time=initial_time, speed=speed)
    tower = TimingTowerState(driver_meta=driver_meta)

    initial_rows = tower.apply_events(initial_events)
    if initial_rows is not None:
        print(f"\n--- INITIAL {initial_time.isoformat()} ---")
        for r in initial_rows:
            label = r.acronym or f"#{r.driver_number}"
            pos = r.position if r.position is not None else "-"
            print(f"P{pos:<2}  {label} ({r.team_name or 'Unknown'})")

    last_wall = time.monotonic()
    while idx < len(events):
        time.sleep(0.1)
        now = time.monotonic()
        real_dt = now - last_wall
        last_wall = now

        step, idx = advance_and_collect(clock, events, idx, real_dt)
        rows = tower.apply_events(step.events)
        if rows is not None:
            print(f"\n--- {clock.current_time.isoformat()} ---")
            for r in rows:
                label = r.acronym or f"#{r.driver_number}"
                pos = r.position if r.position is not None else "-"
                print(f"P{pos:<2}  {label} ({r.team_name or 'Unknown'})")
        else:
            print(f"\rClock: {clock.current_time.strftime('%H:%M:%S')} (speed={clock.speed}x)", end="", flush=True)

def main() -> None:
    parser = argparse.ArgumentParser(description="Replay timing tower from stored position events.")
    parser.add_argument("--session-key", type=int, default=11334)
    parser.add_argument("--speed", type=float, default=10.0)
    args = parser.parse_args()

    with SessionLocal() as db:
        run_timing_tower_demo(db, session_key=args.session_key, speed=args.speed)


if __name__ == "__main__":
    main()