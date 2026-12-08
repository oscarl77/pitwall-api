from fastapi.testclient import TestClient

from app.main import app


def test_healthcheck_returns_ok() -> None:
    # TestClient exercises FastAPI routing, etc, without starting a Uvicorn
    # server.
    client = TestClient(app)

    response = client.get("/health")

    # Verify HTTP transport behaviour and response payload structure.
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
