import pytest
from sqlalchemy.orm import Session

from app.clients.openf1 import OpenF1Client
from app.models.session import RaceSession
from app.repositories.sessions import upsert_race_sessions
from app.schemas.session import RaceSessionCreate


@pytest.mark.live
def test_live_fetch_and_upsert_2023_sessions(db_session: Session) -> None:
    with OpenF1Client(min_interval_seconds=2.2) as client:
        raw_items = client.get_sessions(year=2023)

    assert len(raw_items) > 0
    validated = [RaceSessionCreate.model_validate(item) for item in raw_items]
    upsert_race_sessions(db_session, validated)

    stored = db_session.query(RaceSession).filter(RaceSession.year == 2023).all()
    assert len(stored) == len(validated)
