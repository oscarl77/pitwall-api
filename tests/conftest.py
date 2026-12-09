# Pytest fixture provider to set up and tear down shared test infrastructure
# so that actual test files stay clean.

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.db.session import get_db
from app.main import create_app

@pytest.fixture(scope="session")
def db_engine():
    """Creates an SQLAlchemy engine pointing to database for the test run and
        disposes of it when pytest finishes.
    """
    db_url = get_settings().database_url.get_secret_value()
    engine = create_engine(db_url, pool_pre_ping=True)
    yield engine
    engine.dispose()

@pytest.fixture()
def db_session(db_engine) -> Generator[Session, None, None]:
    """
        Opens a connection and starts an outer transaction per test, handing a
        Session to the test and rolling back the transatction on teardown
        so that test rows dont remain and pollute later tests.
    """
    connection = db_engine.connect()
    transaction = connection.begin()
    TestingSessionLocal = sessionmaker(bind=connection, autoflush=False, autocommit=False)
    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()

@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """Instantiates a fresh app via create_app(), overrides get_db so route
    handlers use the test's db_session and wraps it in a TestClient so tests
    can send simulated HTTP requests.
    """
    app = create_app

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()