import uuid
from fastapi.testclient import TestClient

def test_create_and_fetch_session(client: TestClient) -> None:
    payload = {
        "season": 2026,
        "round_number": 1,
        "circuit_name": "Albert Park",
        "session_type": "Qualifying",
        "starts_at": "2026-03-07T05:00:00Z"
    }

    create_resp = client.post("/sessions", json=payload)
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["circuit_name"] == "Albert Park"
    assert "id" in created
    assert "created_at" in created

    get_resp = client.get(f"/sessions/{created['id']}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == created["id"]

def test_duplicate_session_returns_conflict(client: TestClient) -> None:
    payload = {
        "season": 2026,
        "round_number": 2,
        "circuit_name": "Shanghai International Circuit",
        "session_type": "Race",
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
        "season": 1800,  # outside allowed bounds
        "round_number": 1,
        "circuit_name": "",
        "session_type": "Race",
    }
    resp = client.post("/sessions", json=bad_payload)
    assert resp.status_code == 422