import time
from typing import Any

import httpx

class OpenF1RateLimitError(Exception):
    """Raised when OpenF1 rejects a request due to rate limiting."""


class OpenF1Client:
    def __init__(
        self,
        base_url: str = "https://api.openf1.org/v1",
        min_interval_seconds: float = 2.0,
        timeout_seconds: float = 15.0,
        client: httpx.Client | None = None
    ):
        self.base_url = base_url.rstrip("/")
        self.min_interval_seconds = min_interval_seconds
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

    def _get_list(self, path: str, params: dict[str, Any]) -> list[dict[str, Any]]:
            self._pace()
            response = self._client.get(path, params=params)
            self._last_request_at = time.monotonic()
    
            if response.status_code == 429:
                raise OpenF1RateLimitError(f"Rate limit hit on {path}")
    
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, list):
                raise ValueError(f"Expected a JSON list from {path}")
            return payload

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

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "OpenF1Client":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()