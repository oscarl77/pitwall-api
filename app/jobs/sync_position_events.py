import argparse
import logging

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.clients.openf1 import OpenF1Client, OpenF1RateLimitError
from app.db.session import SessionLocal
from app.repositories.position_events import upsert_position_events
from app.schemas.position_event import PositionEventIngest

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def sync_positions_for_sessions(
    db: Session,
    client: OpenF1Client,
    session_keys: list[int],
) -> None:
    for session_key in session_keys:
        logger.info("Fetching position events for session_key=%d...", session_key)
        try:
            raw_items = client.get_positions(session_key=session_key)
        except OpenF1RateLimitError:
            logger.warning(
                "Rate limit hit while fetching positions for session_key=%d. Stopping early.",
                session_key,
            )
            break

        valid_items: list[PositionEventIngest] = []
        skipped = 0

        for raw in raw_items:
            try:
                valid_items.append(PositionEventIngest.model_validate(raw))
            except ValidationError as exc:
                skipped += 1
                logger.warning(
                    "Skipping invalid position event (session_key=%s, driver_number=%s, date=%s): %s",
                    raw.get("session_key"),
                    raw.get("driver_number"),
                    raw.get("date"),
                    exc.errors(),
                )

        upserted = upsert_position_events(db, valid_items)
        db.commit()
        logger.info(
            "Session %d positions complete: fetched=%d, upserted=%d, skipped=%d",
            session_key,
            len(raw_items),
            upserted,
            skipped,
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Sync OpenF1 position events into PostgreSQL."
    )
    parser.add_argument(
        "--session-keys",
        type=int,
        nargs="+",
        required=True,
        help="One or more session_key values to sync (e.g. --session-keys 9158)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    db = SessionLocal()
    try:
        with OpenF1Client(min_interval_seconds=2.2) as client:
            sync_positions_for_sessions(db, client, args.session_keys)
    finally:
        db.close()


if __name__ == "__main__":
    main()