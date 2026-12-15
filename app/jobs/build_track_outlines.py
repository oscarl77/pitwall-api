import argparse
import logging
import math
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.clients.openf1 import OpenF1Client, OpenF1RateLimitError
from app.db.session import SessionLocal
from app.models.session import RaceSession
from app.repositories.laps import load_fastest_clean_lap
from app.repositories.track_outlines import (
    load_race_sessions_needing_outline,
    upsert_track_outline,
)
from app.services.track_outline import Point, build_outline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

MIN_SAMPLES = 100          # a real lap gives ~250+ samples at ~3.8 Hz
MAX_CLOSURE_RATIO = 0.05   # start and end of a lap must be within 5% of the track's size


@dataclass
class BuildResult:
    built: list[int] = field(default_factory=list)
    skipped: list[int] = field(default_factory=list)
    failed: list[int] = field(default_factory=list)
    stopped_early: bool = False


def _extract_samples(raw: list[dict[str, Any]]) -> list[Point]:
    samples: list[Point] = []
    for row in sorted(raw, key=lambda r: r.get("date", "")):
        x, y = row.get("x"), row.get("y")
        if x is None or y is None:
            continue
        if x == 0 and y == 0:  # no GPS fix
            continue
        samples.append((int(x), int(y)))
    return samples


def _is_closed_loop(samples: list[Point]) -> bool:
    xs = [p[0] for p in samples]
    ys = [p[1] for p in samples]
    extent = max(max(xs) - min(xs), max(ys) - min(ys))
    gap = math.hypot(samples[0][0] - samples[-1][0], samples[0][1] - samples[-1][1])
    return extent > 0 and gap <= MAX_CLOSURE_RATIO * extent


def build_outline_for_session(db: Session, client: OpenF1Client, race: RaceSession) -> bool:
    """Trace the fastest clean lap of a race. True if an outline was stored, False if skipped."""
    key = race.session_key
    lap = load_fastest_clean_lap(db, key)
    if lap is None or lap.date_start is None or lap.lap_duration is None:
        logger.warning("Session %d has no usable lap, skipping", key)
        return False

    raw = client.get_location(
        session_key=key,
        driver_number=lap.driver_number,
        after=lap.date_start,
        before=lap.date_start + timedelta(seconds=lap.lap_duration),
    )
    samples = _extract_samples(raw)
    if len(samples) < MIN_SAMPLES:
        logger.warning(
            "Session %d: only %d location samples for driver %d lap %d, skipping",
            key, len(samples), lap.driver_number, lap.lap_number,
        )
        return False
    if not _is_closed_loop(samples):
        logger.warning(
            "Session %d: driver %d lap %d is not a closed loop, skipping",
            key, lap.driver_number, lap.lap_number,
        )
        return False

    points = build_outline(samples)
    upsert_track_outline(
        db,
        circuit_key=race.circuit_key,
        year=race.year,
        session_key=key,
        driver_number=lap.driver_number,
        lap_number=lap.lap_number,
        points=points,
    )
    db.commit()
    logger.info(
        "Session %d (%s %d): outline of %d points from driver %d lap %d (%d samples)",
        key, race.circuit_short_name, race.year,
        len(points), lap.driver_number, lap.lap_number, len(samples),
    )
    return True


def run_build(db: Session, client: OpenF1Client, races: list[RaceSession]) -> BuildResult:
    result = BuildResult()
    seen: set[tuple[int, int]] = set()
    total = len(races)
    for index, race in enumerate(races, start=1):
        circuit_year = (race.circuit_key, race.year)
        if circuit_year in seen:  # one outline per circuit and year is enough
            continue
        seen.add(circuit_year)

        logger.info("[%d/%d] session_key=%d", index, total, race.session_key)
        try:
            built = build_outline_for_session(db, client, race)
            (result.built if built else result.skipped).append(race.session_key)
        except OpenF1RateLimitError:
            db.rollback()
            logger.error("Rate limit persisted after retries. Stopping early.")
            result.stopped_early = True
            return result
        except Exception:
            db.rollback()
            result.failed.append(race.session_key)
            logger.exception("Session %d failed, continuing", race.session_key)
    return result


def parse_args() -> argparse.Namespace:
    current_year = datetime.now(timezone.utc).year
    parser = argparse.ArgumentParser(
        description="Build track outlines from the fastest lap of each stored race."
    )
    parser.add_argument("--start-year", type=int, default=2023)
    parser.add_argument("--end-year", type=int, default=current_year)
    parser.add_argument("--limit", type=int, help="Max races (for trial runs)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    db = SessionLocal()
    try:
        races = load_race_sessions_needing_outline(
            db, start_year=args.start_year, end_year=args.end_year, limit=args.limit
        )
        logger.info("Building outlines for %d races", len(races))
        with OpenF1Client(min_interval_seconds=2.2) as client:
            result = run_build(db, client, races)
    finally:
        db.close()

    logger.info(
        "Done: built=%d skipped=%d failed=%d",
        len(result.built), len(result.skipped), len(result.failed),
    )
    if result.skipped:
        logger.warning("Skipped sessions (no usable lap/samples): %s", result.skipped)
    if result.failed:
        logger.error("Failed sessions: %s", result.failed)
    if result.failed or result.stopped_early:
        sys.exit(1)


if __name__ == "__main__":
    main()