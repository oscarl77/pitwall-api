# Pytest fixture provider to set up and tear down shared test infrastructure
# so that actual test files stay clean.
import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.db.base import Base
from app.db.session import get_db
from app.main import create_app

from dotenv import load_dotenv

load_dotenv()

def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--run-live",
        action="store_true",
        default=False,
        help="Run tests marked with @pytest.mark.live against external APIs",
    )


def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    if config.getoption("--run-live"):
        return

    skip_live = pytest.mark.skip(reason="need --run-live option to run")
    for item in items:
        if "live" in item.keywords:
            item.add_marker(skip_live)

@pytest.fixture(scope="session")
def test_engine():
    """Creates an SQLAlchemy engine pointing to database for the test run and
        disposes of it when pytest finishes.
    """
    test_url = os.getenv("TEST_DATABASE_URL")
    if not test_url:
        raise RuntimeError(" Set TEST_DATABASE_URL pointing to pitwall_test")
    engine = create_engine(test_url, pool_pre_ping=True)
    yield engine
    engine.dispose()

@pytest.fixture()
def db_session(test_engine) -> Generator[Session, None, None]:
    """
        Opens a connection and starts an outer transaction per test, handing a
        Session to the test and rolling back the transatction on teardown
        so that test rows dont remain and pollute later tests.
    """
    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False
    )
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        with test_engine.begin() as conn:
            table_names = ", ".join(f'"{t.name}"' for t in reversed(Base.metadata.sorted_tables))
            if table_names:
                conn.execute(text(f"TRUNCATE TABLE {table_names} CASCADE;"))

@pytest.fixture()
def dev_db_session() -> Generator[Session, None, None]:
    dev_url = os.getenv("DATABASE_URL")
    if not dev_url:
        pytest.skip("DATABASE_URL not set")

    engine = create_engine(dev_url, pool_pre_ping=True)
    SessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()

@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """Instantiates a fresh app via create_app(), overrides get_db so route
    handlers use the test's db_session and wraps it in a TestClient so tests
    can send simulated HTTP requests.
    """
    app = create_app()

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()