import time
from typing import Any
from datetime import datetime

import httpx

RETRYABLE_STATUS_CODES = {500, 502, 503, 504}
MAX_BACKOFF_SECONDS = 60.0

class OpenF1RateLimitError(Exception):
    """Raised when OpenF1 rejects a request due to rate limiting."""


class OpenF1Client:
    def __init__(
        self,
        base_url: str = "https://api.openf1.org/v1",
        min_interval_seconds: float = 2.0,
        timeout_seconds: float = 15.0,
        client: httpx.Client | None = None,
        max_retries: int = 4,
        backoff_seconds: float = 5.0
    ):
        self.base_url = base_url.rstrip("/")
        self.min_interval_seconds = min_interval_seconds
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds
        self._last_request_at: float | None = None
        self._owns_client = client is None
        self._client = client or httpx.Client(
            base_url=self.base_url,
            timeout=httpx.Timeout(connect=5.0, read=timeout_seconds, write=10.0, pool=5.0),
            headers={"User-Agent": "pitwall-api/0.1"}
        )

    def _pace(self) -> None:
        if self._last_request_at is None:
            return
        elapsed = time.monotonic() - self._last_request_at
        remaining = self.min_interval_seconds - elapsed
        if remaining > 0:
            time.sleep(remaining)

    def _backoff(self, attempt: int, response: httpx.Response | None = None) -> None:
        delay = min(self.backoff_seconds * (2**attempt), MAX_BACKOFF_SECONDS)
        retry_after = response.headers.get("Retry-After") if response else None
        if retry_after and retry_after.isdigit():
            delay = min(float(retry_after), MAX_BACKOFF_SECONDS)
        time.sleep(delay)

    def _get_list(self, path: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        for attempt in range(self.max_retries  + 1):
            is_last = attempt == self.max_retries
            self._pace()
            try:
                response = self._client.get(path, params=params)
            except httpx.TransportError:
                self._last_request_at = time.monotonic()
                if is_last:
                    raise
                self._backoff(attempt)
                continue
            self._last_request_at = time.monotonic()

            retryable = (
                response.status_code == 429
                or response.status_code in RETRYABLE_STATUS_CODES
            )
            if retryable and not is_last:
                self._backoff(attempt, response)
                continue
            if response.status_code == 429:
                raise OpenF1RateLimitError(f"Rate limit hit on {path}")

            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, list):
                raise ValueError(f"Expected a JSON list from {path}")
            return payload

        raise AssertionError("unreachable")

    def get_sessions(
        self,
        *,
        year: int | None = None,
        session_key: int | None = None,
        date_start_gte: str | None = None
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {}
        if year is not None:
            params["year"] = year
        if session_key is not None:
            params["session_key"] = session_key
        if date_start_gte is not None:
            params["date_start>="] = date_start_gte

        return self._get_list("/sessions", params)

    def get_drivers(
        self,
        *,
        session_key: int | None = None,
        driver_number: int | None = None,
        meeting_key: int | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {}
        if session_key is not None:
            params["session_key"] = session_key
        if driver_number is not None:
            params["driver_number"] = driver_number
        if meeting_key is not None:
            params["meeting_key"] = meeting_key
        return self._get_list("/drivers", params)

    def get_positions(
        self,
        *,
        session_key: int | None = None,
        driver_number: int | None = None,
        meeting_key: int | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {}
        if session_key is not None:
            params["session_key"] = session_key
        if driver_number is not None:
            params["driver_number"] = driver_number
        if meeting_key is not None:
            params["meeting_key"] = meeting_key
        return self._get_list("/position", params)

    def get_laps(
        self,
        *,
        session_key: int | None = None,
        driver_number: int | None = None,
        meeting_key: int | None = None
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {}
        if session_key is not None:
            params["session_key"] = session_key
        if driver_number is not None:
            params["driver_number"] = driver_number
        if meeting_key is not None:
            params["meeting_key"] = meeting_key
        return self._get_list("/laps", params)

    def get_location(
        self,
        *,
        session_key: int,
        driver_number: int,
        after: datetime | None = None,
        before: datetime | None = None
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {
            "session_key": session_key,
            "driver_number": driver_number
        }
        # OpenF1 filters use plain "date>" / "date<". A "date>=" key is percent-encoded
        # into an invalid query (the API answers 404/500), so only strict bounds are used.
        if after is not None:
            params["date>"] = after.isoformat()
        if before is not None:
            params["date<"] = before.isoformat()
        return self._get_list("/location", params)

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "OpenF1Client":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

