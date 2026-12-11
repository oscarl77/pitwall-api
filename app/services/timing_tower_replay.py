from dataclasses import dataclass


@dataclass
class TimingTowerRow:
    driver_number: int
    position: int | None
    acronym: str | None = None
    team_name: str | None = None
    team_colour: str | None = None


class TimingTowerState:
    def __init__(self, driver_meta: dict[int, tuple[str | None, str | None, str | None]] | None = None) -> None:
        self._driver_meta = driver_meta or {}
        self._positions: dict[int, int | None] = {}

    def apply_events(self, events: list) -> list[TimingTowerRow] | None:
        """Apply due events; return sorted rows only if any position changed."""
        changed = False
        for ev in events:
            prev = self._positions.get(ev.driver_number, object())
            if prev != ev.position:
                self._positions[ev.driver_number] = ev.position
                changed = True

        if not changed:
            return None

        rows: list[TimingTowerRow] = []
        for driver_num, pos in self._positions.items():
            acronym, team_name, team_colour = self._driver_meta.get(driver_num, (None, None, None))
            rows.append(
                TimingTowerRow(
                    driver_number=driver_num,
                    position=pos,
                    acronym=acronym,
                    team_name=team_name,
                    team_colour=team_colour
                )
            )

        rows.sort(key=lambda r: (r.position is None, r.position if r.position is not None else 999, r.driver_number))
        return rows

    def reset(self) -> None:
        self._positions.clear()