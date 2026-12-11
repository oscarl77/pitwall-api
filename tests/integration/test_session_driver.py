import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.session import RaceSession
from app.models.session_driver import SessionDriver
from app.repositories.session_drivers import upsert_session_drivers


PAYLOAD = json.loads(
    """
    [
      {
        "broadcast_name": "M VERSTAPPEN",
        "driver_number": 1,
        "first_name": "Max",
        "full_name": "Max VERSTAPPEN",
        "headshot_url": "https://www.formula1.com/content/dam/fom-website/drivers/M/MAXVER01_Max_Verstappen/maxver01.png.transform/1col/image.png",
        "last_name": "Verstappen",
        "meeting_key": 1219,
        "name_acronym": "VER",
        "session_key": 9158,
        "team_colour": "3671C6",
        "team_name": "Red Bull Racing"
      }
    ]
    """
)


def test_insert_session_driver(db_session: Session) -> None:
    db_session.add(
        RaceSession(
            session_key=9158,
            meeting_key=1219,
            circuit_key=9,
            circuit_short_name="Silverstone",
            country_name="United Kingdom",
            session_type="Race",
            session_name="Race",
            year=2023,
        )
    )
    db_session.commit()

    upsert_session_drivers(db_session, PAYLOAD)
    db_session.commit()

    driver = db_session.execute(
        select(SessionDriver).where(
            SessionDriver.session_key == 9158,
            SessionDriver.driver_number == 1,
        )
    ).scalar_one()

    assert driver.name_acronym == "VER"
    assert driver.full_name == "Max VERSTAPPEN"
    assert driver.team_name == "Red Bull Racing"
    assert driver.team_colour == "3671C6"


