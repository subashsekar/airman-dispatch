"""TimeSlot model for daily scheduling slots."""

from datetime import datetime
from sqlalchemy import String, Integer, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base


class TimeSlot(Base):
    """TimeSlot model representing a daily time slot for scheduling."""
    
    __tablename__ = "time_slots"
    
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    start_time: Mapped[str] = mapped_column(String(10), nullable=False)  # "HH:MM"
    end_time: Mapped[str] = mapped_column(String(10), nullable=False)  # "HH:MM"
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    
    def __repr__(self) -> str:
        return f"<TimeSlot(id={self.id}, {self.start_time}-{self.end_time})>"
