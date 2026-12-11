import httpx
from sqlalchemy.orm import Session

from app.clients.openf1 import OpenF1Client
from app.models.session import RaceSession
from app.repositories.sessions import upsert_race_sessions
from app.schemas.session import RaceSessionCreate


def test_sync_single_year_idempotent(db_session: Session) -> None:
    sample_payload = [
        {
            "session_key": 9140,
            "meeting_key": 1216,
            "country_name": "Belgium",
            "circuit_key": 7,
            "circuit_short_name": "Spa-Francorchamps",
            "session_type": "Sprint Qualifying",
            "session_name": "Sprint Qualifying",
            "year": 2023,
            "date_start": "2023-07-29T15:05:00+00:00",
            "date_end": "2023-07-29T15:35:00+00:00",
            "is_cancelled": False,
            "unexpected_upstream_field": "ignored-by-schema",
        }
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/sessions")
        assert request.url.params.get("year") == "2023"
        return httpx.Response(200, json=sample_payload)

    transport = httpx.MockTransport(handler)
    with httpx.Client(base_url="https://api.openf1.org/v1", transport=transport) as http_client:
        with OpenF1Client(client=http_client, min_interval_seconds=0.0) as f1_client:
            raw_items = f1_client.get_sessions(year=2023)

    validated = [RaceSessionCreate.model_validate(item) for item in raw_items]
    upsert_race_sessions(db_session, validated)

    stored = db_session.query(RaceSession).filter(RaceSession.year == 2023).all()
    assert len(stored) == 1
    assert stored[0].session_key == 9140

    # Re-running with an updated mutable field should update in place, not duplicate
    sample_payload[0]["is_cancelled"] = True
    validated_second = [RaceSessionCreate.model_validate(item) for item in sample_payload]
    upsert_race_sessions(db_session, validated_second)
    db_session.expire_all()

    stored_after = db_session.query(RaceSession).filter(RaceSession.year == 2023).all()
    assert len(stored_after) == 1
    assert stored_after[0].is_cancelled is True
