from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

class SessionDriver(Base):
    __tablename__ = "session_drivers"
    __table_args__ = (
        UniqueConstraint(
            "session_key",
            "driver_number",
            name="uq_session_drivers_session_driver",
        ),
        Index("ix_session_drivers_session_key", "session_key"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_key: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("sessions.session_key", ondelete="CASCADE"),
        nullable=False,
    )
    meeting_key: Mapped[int | None] = mapped_column(Integer, nullable=True)
    driver_number: Mapped[int] = mapped_column(Integer, nullable=False)
    name_acronym: Mapped[str | None] = mapped_column(String(16), nullable=True)
    broadcast_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    full_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    first_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    last_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    team_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    team_colour: Mapped[str | None] = mapped_column(String(16), nullable=True)
    headshot_url: Mapped[str | None] = mapped_column(String(512), nullable=True)