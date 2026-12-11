import argparse
import logging

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.clients.openf1 import OpenF1Client, OpenF1RateLimitError
from app.db.session import SessionLocal
from app.repositories.session_drivers import upsert_session_drivers
from app.schemas.session_driver import SessionDriverIngest

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def sync_drivers_for_sessions(
    db: Session,
    client: OpenF1Client,
    session_keys: list[int],
) -> None:
    for session_key in session_keys:
        logger.info("Fetching drivers for session_key=%d...", session_key)
        try:
            raw_items = client.get_drivers(session_key=session_key)
        except OpenF1RateLimitError:
            logger.warning(
                "Rate limit hit while fetching drivers for session_key=%d. Stopping early.",
                session_key,
            )
            break

        valid_items: list[SessionDriverIngest] = []
        skipped = 0

        for raw in raw_items:
            try:
                valid_items.append(SessionDriverIngest.model_validate(raw))
            except ValidationError as exc:
                skipped += 1
                logger.warning(
                    "Skipping invalid driver (session_key=%s, driver_number=%s): %s",
                    raw.get("session_key"),
                    raw.get("driver_number"),
                    exc.errors(),
                )

        upserted = upsert_session_drivers(db, valid_items)
        db.commit()
        logger.info(
            "Session %d drivers complete: fetched=%d, upserted=%d, skipped=%d",
            session_key,
            len(raw_items),
            upserted,
            skipped,
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Sync OpenF1 session drivers into PostgreSQL."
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
            sync_drivers_for_sessions(db, client, args.session_keys)
    finally:
        db.close()


if __name__ == "__main__":
    main()
