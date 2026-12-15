from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class TrackOutline(Base):
    __tablename__ = "track_outlines"
    __table_args__ = (
        UniqueConstraint("circuit_key", "year", name="uq_track_outlines_circuit_year"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    circuit_key: Mapped[int] = mapped_column(Integer, nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    # Where the outline came from: the race session and the single lap that was traced.
    session_key: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("sessions.session_key", ondelete="CASCADE"),
        nullable=False,
    )
    driver_number: Mapped[int] = mapped_column(Integer, nullable=False)
    lap_number: Mapped[int] = mapped_column(Integer, nullable=False)
    # Simplified closed loop as [[x, y], ...] in OpenF1's own units. The first point is the
    # start/finish line, because a lap begins there.
    points: Mapped[list[list[int]]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )