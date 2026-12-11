# ORM Layer defining how sessions are stored in PostgreSQL via SQLAlchemy.
# Alembic reads this layer.

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Boolean, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

class RaceSession(Base):
    __tablename__ = "sessions"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )
    session_key: Mapped[int] = mapped_column(Integer, unique=True, nullable=False, index=True)
    meeting_key: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    country_name: Mapped[str] = mapped_column(String(120), nullable=True)
    circuit_key: Mapped[int] = mapped_column(Integer, nullable=False)
    circuit_short_name: Mapped[str] = mapped_column(String(64), nullable=False)
    session_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    session_name: Mapped[str] = mapped_column(String(64), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    date_start: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    date_end: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    is_cancelled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )