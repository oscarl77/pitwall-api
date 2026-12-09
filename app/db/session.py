from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

# Read env config via caches settings loader so credentials arent hardcoded.
settings = get_settings()

# Build a connection pool, a reusable cache of TCP connections to PostgreSQL.
# Opening brand new TCP handshakes on every API call is slow.
engine = create_engine(
    settings.database_url,
    # Before handling a pooled connection to the code, a SELECT 1 check
    # is sent. If an idle connection was closed in the background, it is
    # discarded and a fresh one is opened instead of crashing the code
    # with an OperationalError
    pool_pre_ping=True,
)

# Every time SessionLocal is called, a fresh Session object representing
# one unit of work is created.
SessionLocal = sessionmaker(
    # Tells every created Session which pool to borrow connections from.
    bind=engine,
    # Changes stay staged in a transaction until you explicityly call db.commit()
    # allowing a db.rollback() if something fails in an ingestion batch.
    autocommit=False,
    # Prevents pending Python object changes to SQL being pushed before queries
    # run unless you explicitly flush or commit.
    autoflush=False,
    class_=Session,
)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        # get_db() to yield db is ran, creating a fresh Session and handing
        # it to a route function.
        # The route runs its queries using db, and even if it raises an
        # unhandled exception, enters the finally: blocl.
        yield db
    finally:
        # Returns the connection back to the engine pool, without a finally,
        # errors would leak open connections until PostgreSQL rejects new clients
        db.close()