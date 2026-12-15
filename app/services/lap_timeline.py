from bisect import bisect_right
from collections.abc import Iterable
from datetime import datetime

class LapTimeline:
    """Maps a session time to the race lap number (the leader's current lap).
    
    The leader is alwasys on the highest lap, so the current lap is the highest
    lap that has started by 't' across all drivers. We kee[ the earliest start
    per lap number
    """

    def __init__(self, laps: Iterable[tuple[int, datetime | None]]) -> None:
        first_start: dict[int, datetime] = {}
        max_lap = 0
        for lap_number, date_start in laps:
            max_lap = max(max_lap, lap_number)
            if date_start is None:
                continue
            seen = first_start.get(lap_number)
            if seen is None or date_start < seen:
                first_start[lap_number] = date_start

        ordered = sorted(first_start.items(), key=lambda item: item[1])
        self._numbers = [number for number, _ in ordered]
        self._starts = [start for _, start in ordered]
        self.total_laps: int | None = max_lap or None

    def lap_at(self, t:datetime) -> int | None:
        """Lap in progress at 't', or None before lap 1 has started (or if there
        is no data).
        """
        index = bisect_right(self._starts, t)
        return self._numbers[index - 1] if index else None