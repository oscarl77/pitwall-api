from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.session import RaceSession
from app.repositories.track_outlines import upsert_track_outline

POINTS = [[0, 0], [100, 0], [100, 100], [0, 100], [0, 0]]


def _session(key: int, *, circuit: int = 7, year: int = 2024, name: str = "Race") -> RaceSession:
    return RaceSession(
        session_key=key, meeting_key=key // 10, circuit_key=circuit,
        circuit_short_name="Spa-Francorchamps", session_type="Race", session_name=name,
        year=year,
    )


def test_returns_the_outline_for_any_session_of_that_circuit_and_year(
    client: TestClient, db_session: Session
) -> None:
    db_session.add_all([_session(101), _session(102, name="Qualifying")])
    db_session.flush()
    upsert_track_outline(
        db_session, circuit_key=7, year=2024, session_key=101,
        driver_number=44, lap_number=6, points=POINTS,
    )
    db_session.commit()

    for key in (101, 102):
        resp = client.get(f"/tracks/{key}")
        assert resp.status_code == 200
        body = resp.json()
        assert body["points"] == POINTS
        assert (body["circuit_key"], body["year"], body["session_key"]) == (7, 2024, 101)
    assert resp.headers["cache-control"] == "public, max-age=86400"


def test_404_when_the_session_has_no_outline(client: TestClient, db_session: Session) -> None:
    db_session.add(_session(101))
    db_session.commit()

    assert client.get("/tracks/101").status_code == 404


def test_404_for_an_unknown_session(client: TestClient) -> None:
    assert client.get("/tracks/999999").status_code == 404