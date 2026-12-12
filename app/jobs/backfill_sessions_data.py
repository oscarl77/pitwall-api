import argparse
import logging
import sys
from datetime import datetime, timezone
from typing import TypeVar

from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from app.clients.openf1 import OpenF1Client, OpenF1RateLimitError
from app.db.session import SessionLocal
from app.repositories.position_events import upsert_position_events
from app.repositories.session_drivers import upsert_session_drivers
from app.repositories.sessions import load_session_keys
from app.schemas.position_event import PositionEventIngest
from app.schemas.session_driver import SessionDriverIngest

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

def _validate(
    model: type[T], raw_items: list[dict], session_key: int, label: str
) -> list[T]:
    valid: list[T] = []
    for raw in raw_items:
        try:
            valid.append(model.model_validate(raw))
        except ValidationError as exc:
            logger.warning(
                "Skipping invalid %s (session_key=%d): %s",
                label, session_key, exc.errors(),
            )
    return valid


def sync_one_session(db: Session, client: OpenF1Client, session_key: int) -> None:
    """Fetch and store drivers + positions for one session, all-or-nothing."""
    raw_drivers = client.get_drivers(session_key=session_key)
    raw_positions = client.get_positions(session_key=session_key)

    drivers = _validate(SessionDriverIngest, raw_drivers, session_key, "driver")
    positions = _validate(PositionEventIngest, raw_positions, session_key, "position")

    upsert_session_drivers(db, drivers)
    stored = upsert_position_events(db, positions)
    db.commit()

    logger.info(
        "Session %d done: drivers=%d, positions=%d (fetched %d)",
        session_key, len(drivers), stored, len(raw_positions),
    )
    if not raw_positions:
        logger.warning("Session %d returned no position events", session_key)


def run_backfill(
    db: Session, client: OpenF1Client, session_keys: list[int]
) -> tuple[list[int], bool]:
    """Returns (failed session keys, whether we stopped early on rate limiting)."""
    failed: list[int] = []
    total = len(session_keys)
    for index, session_key in enumerate(session_keys, start=1):
        logger.info("[%d/%d] session_key=%d", index, total, session_key)
        try:
            sync_one_session(db, client, session_key)
        except OpenF1RateLimitError:
            db.rollback()
            logger.error("Rate limit persisted after retries. Stopping early.")
            return failed, True
        except Exception:
            db.rollback()
            failed.append(session_key)
            logger.exception("Session %d failed, continuing", session_key)
    return failed, False


def parse_args() -> argparse.Namespace:
    current_year = datetime.now(timezone.utc).year
    parser = argparse.ArgumentParser(
        description="Backfill OpenF1 drivers and positions for stored sessions."
    )
    parser.add_argument("--start-year", type=int, default=2023)
    parser.add_argument("--end-year", type=int, default=current_year)
    parser.add_argument(
        "--session-type", nargs="+", default=["Race", "Qualifying"],
        help="Session types to include (default: Race Qualifying)",
    )
    parser.add_argument("--limit", type=int, help="Max sessions (for trial runs)")
    parser.add_argument(
        "--session-keys", type=int, nargs="+",
        help="Sync exactly these sessions; skips the DB query and filters",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    db = SessionLocal()
    try:
        if args.session_keys:
            session_keys = args.session_keys
        else:
            session_keys = load_session_keys(
                db,
                start_year=args.start_year,
                end_year=args.end_year,
                session_types=args.session_type,
                limit=args.limit,
            )
        logger.info("Backfilling %d sessions", len(session_keys))

        with OpenF1Client(min_interval_seconds=2.2) as client:
            failed, stopped_early = run_backfill(db, client, session_keys)
    finally:
        db.close()

    if failed:
        logger.error("Failed sessions (rerun with --session-keys): %s", failed)
    if failed or stopped_early:
        sys.exit(1)


if __name__ == "__main__":
    main()