from sqlalchemy.orm import Session

from app.models.session import RaceSession
from app.repositories.laps import load_laps, upsert_laps
from app.schemas.lap import LapIngest

SESSION_KEY = 9001


def _seed_session(db: Session) -> None:
    db.add(RaceSession(
        session_key=SESSION_KEY, meeting_key=1, circuit_key=1,
        circuit_short_name="Spa-Francorchamps", session_type="Race",
        session_name="Race", year=2024,
    ))
    db.flush()


def _lap(driver: int, lap: int, **extra) -> dict:
    return {"session_key": SESSION_KEY, "driver_number": driver, "lap_number": lap, **extra}


def test_upsert_laps_is_idempotent_and_updates(db_session: Session) -> None:
    _seed_session(db_session)
    upsert_laps(db_session, [_lap(1, 1, lap_duration=90.0)])
    upsert_laps(db_session, [_lap(1, 1, lap_duration=89.5)])
    db_session.commit()

    laps = load_laps(db_session, SESSION_KEY)
    assert len(laps) == 1
    assert laps[0].lap_duration == 89.5


def test_upsert_laps_dedupes_within_a_batch_last_wins(db_session: Session) -> None:
    _seed_session(db_session)
    total = upsert_laps(db_session, [_lap(1, 1, lap_duration=1.0), _lap(1, 1, lap_duration=2.0)])
    db_session.commit()

    assert total == 1
    assert load_laps(db_session, SESSION_KEY)[0].lap_duration == 2.0


def test_upsert_laps_chunks(db_session: Session) -> None:
    _seed_session(db_session)
    rows = [_lap(d, n) for d in (1, 2) for n in range(1, 8)]  # 14 laps
    assert upsert_laps(db_session, rows, chunk_size=3) == 14
    db_session.commit()

    assert len(load_laps(db_session, SESSION_KEY)) == 14


def test_ingest_ignores_openf1_extras_and_allows_missing_fields() -> None:
    lap = LapIngest.model_validate(
        _lap(1, 1, segments_sector_1=[2048, 2049], lap_duration=None, date_start=None)
    )
    assert lap.lap_duration is None
    assert not hasattr(lap, "segments_sector_1")