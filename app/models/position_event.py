from datetime import datetime
from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

class PositionEvent(Base):
    __tablename__ = "position_events"
    __table_args__ = (
        UniqueConstraint(
            "session_key",
            "driver_number",
            "date",
            name="uq_position_events_session_driver_date",
        ),
        Index("ix_position_events_session_key_date", "session_key", "date"),
        Index(
            "ix_position_events_session_driver_date",
            "session_key",
            "driver_number",
            "date",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_key: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("sessions.session_key", ondelete="CASCADE"),
        nullable=False,
    )
    meeting_key: Mapped[int | None] = mapped_column(Integer, nullable=True)
    driver_number: Mapped[int] = mapped_column(Integer, nullable=False)
    date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    position: Mapped[int | None] = mapped_column(Integer, nullable=True)