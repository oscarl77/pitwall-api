from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

class Lap(Base):
    __tablename__ = "laps"
    __table_args__ = (
        UniqueConstraint(
            "session_key",
            "driver_number",
            "lap_number",
            name="uq_laps_session_driver_lap"
        ),
        Index("ix_laps_session_key_date_start", "session_key", "date_start")
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_key: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("sessions.session_key", ondelete="CASCADE"),
        nullable=False
    )
    meeting_key: Mapped[int | None] = mapped_column(Integer, nullable=True)
    driver_number: Mapped[int] = mapped_column(Integer, nullable=False)
    lap_number: Mapped[int] = mapped_column(Integer, nullable=False)
    # OpenF1 omits some of these (e.g. date_start on a lap that never began, durations on
    # in/out laps or red-flag laps), so everything except the key columns is nullable.
    date_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    lap_duration: Mapped[float | None] = mapped_column(Float, nullable=True)
    duration_sector_1: Mapped[float | None] = mapped_column(Float, nullable=True)
    duration_sector_2: Mapped[float | None] = mapped_column(Float, nullable=True)
    duration_sector_3: Mapped[float | None] = mapped_column(Float, nullable=True)
    i1_speed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    i2_speed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    st_speed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_pit_out_lap: Mapped[bool | None] = mapped_column(Boolean, nullable=True)