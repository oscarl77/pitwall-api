import httpx
import pytest
from datetime import datetime, timedelta, timezone

from app.clients.openf1 import OpenF1Client, OpenF1RateLimitError

def _client(responses: list) -> tuple[OpenF1Client,
    list[httpx.Request]]:
    """Client whos transport replays 'responses'"""
    calls: list[httpx.Request] = []
    queue = list(responses)

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        item = queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    http = httpx.Client(
        transport=httpx.MockTransport(handler), base_url="https://test"
    )
    client = OpenF1Client(
        client=http, min_interval_seconds=0, backoff_seconds=0,
        max_retries=2
    )
    return client, calls

def test_retries_429_then_succeeds() -> None:
    client, calls = _client(
        [httpx.Response(429), httpx.Response(200, json=[{"session_key": 1}])]
    )
    assert client.get_positions(session_key=1) == [{"session_key": 1}]
    assert len(calls) == 2

def test_retries_server_error_then_succeeds() -> None:
    client, calls = _client([httpx.Response(503), httpx.Response(200, json=[])])
    assert client.get_drivers(session_key=1) == []
    assert len(calls) == 2

def test_retries_network_error_then_succeeds() -> None:
    client, calls = _client(
        [httpx.ConnectTimeout("slow"), httpx.Response(200, json=[])]
    )
    assert client.get_positions(session_key=1) == []
    assert len(calls) == 2

def test_gives_up_with_rate_limit_error_after_max_retries() -> None:
    client, calls = _client([httpx.Response(429)] * 3)
    with pytest.raises(OpenF1RateLimitError):
        client.get_positions(session_key=1)
    assert len(calls) == 3  # first try + 2 retries


def test_does_not_retry_client_errors() -> None:
    client, calls = _client([httpx.Response(404)])
    with pytest.raises(httpx.HTTPStatusError):
        client.get_positions(session_key=1)
    assert len(calls) == 1

def test_get_laps_hits_laps_endpoint_with_session_key() -> None:
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["params"] = dict(request.url.params)
        return httpx.Response(200, json=[{"lap_number": 1}])

    transport = httpx.MockTransport(handler)
    with httpx.Client(base_url="https://api.openf1.org/v1", transport=transport) as http:
        with OpenF1Client(client=http, min_interval_seconds=0.0) as client:
            assert client.get_laps(session_key=11334) == [{"lap_number": 1}]

    assert seen["path"].endswith("/laps")
    assert seen["params"] == {"session_key": "11334"}


def test_get_location_sends_strict_date_filters() -> None:
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["params"] = dict(request.url.params)
        seen["raw"] = str(request.url)
        return httpx.Response(200, json=[{"x": 1, "y": 2}])

    start = datetime(2026, 7, 19, 14, 27, 10, tzinfo=timezone.utc)
    transport = httpx.MockTransport(handler)
    with httpx.Client(base_url="https://api.openf1.org/v1", transport=transport) as http:
        with OpenF1Client(client=http, min_interval_seconds=0.0) as client:
            rows = client.get_location(
                session_key=11334,
                driver_number=1,
                after=start,
                before=start + timedelta(seconds=100),
            )

    assert rows == [{"x": 1, "y": 2}]
    assert seen["path"].endswith("/location")
    assert seen["params"] == {
        "session_key": "11334",
        "driver_number": "1",
        "date>": "2026-07-19T14:27:10+00:00",
        "date<": "2026-07-19T14:28:50+00:00",
    }
    # A ">=" key would show up percent-encoded as "%3E%3D" and break the real API.
    assert "%3E%3D" not in seen["raw"]