import argparse
import logging
from datetime import datetime, timezone
from typing import TypeVar

from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from app.clients.openf1 import OpenF1Client, OpenF1RateLimitError
from app.db.session import SessionLocal
from app.repositories.sessions import upsert_race_sessions
from app.schemas.session import RaceSessionCreate

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

def sync_years(db: Session, client: OpenF1Client, start_year: int, end_year: int) -> None:
    for year in range(start_year, end_year + 1):
        logger.info("Fetching sessions for year=%d...", year)
        try:
            raw_items = client.get_sessions(year=year)
        except OpenF1RateLimitError:
            logger.warning("Rate limit hit while fetching year=%d. Stopping early.", year)
            break

        valid_items: list[RaceSessionCreate] = []
        skipped = 0

        for raw in raw_items:
            try:
                valid_items.append(RaceSessionCreate.model_validate(raw))
            except ValidationError as exc:
                skipped += 1
                logger.warning(
                    "Skipping invalid session (session_key=%s): %s",
                    raw.get("session_key"),
                    exc.errors(),
                )

        upserted = upsert_race_sessions(db, valid_items)
        logger.info(
            "Year %d complete: fetched=%d, upserted=%d, skipped=%d",
            year,
            len(raw_items),
            upserted,
            skipped,
        )


def parse_args() -> argparse.Namespace:
    current_year = datetime.now(timezone.utc).year
    parser = argparse.ArgumentParser(description="Sync OpenF1 sessions into PostgreSQL.")
    parser.add_argument(
        "--start-year",
        type=int,
        default=current_year,
        help=f"First season year to sync (default: {current_year})",
    )
    parser.add_argument(
        "--end-year",
        type=int,
        default=current_year,
        help=f"Last season year to sync inclusive (default: {current_year})",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.start_year > args.end_year:
        raise SystemExit("--start-year cannot be greater than --end-year")

    db = SessionLocal()
    try:
        with OpenF1Client(min_interval_seconds=2.2) as client:
            sync_years(db, client, args.start_year, args.end_year)
    finally:
        db.close()


if __name__ == "__main__":
    main()
