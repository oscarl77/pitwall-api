import uuid
from fastapi.testclient import TestClient

def test_create_and_fetch_session(client: TestClient) -> None:
    payload = {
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
    }

    create_resp = client.post("/sessions", json=payload)
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["circuit_short_name"] == "Spa-Francorchamps"
    assert "id" in created
    assert "created_at" in created

    get_resp = client.get(f"/sessions/{created['id']}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == created["id"]

def test_duplicate_session_returns_conflict(client: TestClient) -> None:
    payload = {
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
    }

    first = client.post("/sessions", json=payload)
    second = client.post("/sessions", json=payload)

    assert first.status_code == 201
    assert second.status_code == 409

def test_get_nonexistent_session_returns_404(client: TestClient) -> None:
    missing_id = uuid.uuid4()
    resp = client.get(f"/sessions/{missing_id}")
    assert resp.status_code == 404

def test_invalid_session_payload_returns_422(client: TestClient) -> None:
    bad_payload = {
        "session_key": -1,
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
    }
    resp = client.post("/sessions", json=bad_payload)
    assert resp.status_code == 422