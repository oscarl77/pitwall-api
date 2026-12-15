from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.lap import Lap
from app.models.session import RaceSession
from app.repositories.laps import load_fastest_clean_lap
from app.repositories.track_outlines import (
    load_race_sessions_needing_outline,
    load_track_outline_for_session,
    upsert_track_outline,
)

T0 = datetime(2024, 7, 28, 13, 0, tzinfo=timezone.utc)


def _session(
    key: int, *, circuit: int = 7, year: int = 2024, name: str = "Race", cancelled: bool = False
) -> RaceSession:
    return RaceSession(
        session_key=key, meeting_key=key // 10, circuit_key=circuit,
        circuit_short_name="Spa-Francorchamps", session_type="Race", session_name=name,
        year=year, is_cancelled=cancelled,
    )


def _lap(session_key: int, driver: int, number: int, duration: float | None, **kw) -> Lap:
    kw.setdefault("date_start", T0)
    return Lap(
        session_key=session_key, driver_number=driver, lap_number=number,
        lap_duration=duration, **kw,
    )


def _outline(db: Session, session_key: int, points: list[list[int]], circuit: int = 7) -> None:
    upsert_track_outline(
        db, circuit_key=circuit, year=2024, session_key=session_key,
        driver_number=1, lap_number=5, points=points,
    )


def test_fastest_clean_lap_ignores_lap_one_pit_out_and_incomplete_laps(db_session: Session) -> None:
    db_session.add(_session(101))
    db_session.flush()
    db_session.add_all([
        _lap(101, 1, 1, 80.0),                                # lap 1: standing start
        _lap(101, 1, 2, 70.0, is_pit_out_lap=True),           # pit-out lap
        _lap(101, 1, 3, None),                                # no duration
        _lap(101, 1, 4, 71.0, date_start=None),               # no start time
        _lap(101, 1, 5, 95.0, is_pit_out_lap=False),
        _lap(101, 44, 6, 94.0),                               # NULL pit flag is fine -> fastest
        _lap(101, 44, 7, 96.0),
    ])
    db_session.commit()

    best = load_fastest_clean_lap(db_session, 101)

    assert best is not None
    assert (best.driver_number, best.lap_number) == (44, 6)


def test_fastest_clean_lap_is_none_without_laps(db_session: Session) -> None:
    db_session.add(_session(101))
    db_session.commit()
    assert load_fastest_clean_lap(db_session, 101) is None


def test_upsert_replaces_the_outline_for_a_circuit_and_year(db_session: Session) -> None:
    db_session.add_all([_session(101), _session(102)])
    db_session.flush()

    _outline(db_session, 101, [[0, 0], [1, 1]])
    _outline(db_session, 102, [[5, 5], [6, 6], [7, 7]])
    db_session.commit()

    found = load_track_outline_for_session(db_session, 101)
    assert found is not None
    assert found.points == [[5, 5], [6, 6], [7, 7]]
    assert found.session_key == 102


def test_outline_is_shared_by_every_session_of_that_circuit_and_year(db_session: Session) -> None:
    db_session.add_all([
        _session(101),
        _session(102, name="Qualifying"),   # same weekend
        _session(201, year=2023),           # same circuit, different year
    ])
    db_session.flush()
    _outline(db_session, 101, [[0, 0], [1, 1]])
    db_session.commit()

    from_qualifying = load_track_outline_for_session(db_session, 102)
    assert from_qualifying is not None
    assert from_qualifying.points == [[0, 0], [1, 1]]
    assert load_track_outline_for_session(db_session, 201) is None


def test_sessions_needing_outline(db_session: Session) -> None:
    db_session.add_all([
        _session(101, circuit=7),                    # needs one
        _session(102, circuit=8),                    # already has one
        _session(103, circuit=9),                    # no laps loaded yet
        _session(104, circuit=10, name="Sprint"),    # only the Grand Prix is used
        _session(105, circuit=11, cancelled=True),   # cancelled
        _session(106, circuit=12, year=2023),        # outside the year range
    ])
    db_session.flush()
    db_session.add_all([_lap(k, 1, 2, 90.0) for k in (101, 102, 104, 105, 106)])
    _outline(db_session, 102, [[0, 0], [1, 1]], circuit=8)
    db_session.commit()

    result = load_race_sessions_needing_outline(db_session, start_year=2024, end_year=2024)

    assert [s.session_key for s in result] == [101]