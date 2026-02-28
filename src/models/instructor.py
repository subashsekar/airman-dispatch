"""Instructor model for flight instructors."""

from datetime import datetime
from typing import Optional, List
from sqlalchemy import String, Integer, Boolean, JSON, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base


class Instructor(Base):
    """Instructor model representing a flight instructor."""
    
    __tablename__ = "instructors"
    
    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    ratings: Mapped[list] = mapped_column(JSON, default=list)  # ["CIRCUITS", "NAV", "INSTRUMENT"]
    currency: Mapped[dict] = mapped_column(JSON, default=dict)  # rating -> last_flight_date
    max_duty_hours_day: Mapped[int] = mapped_column(Integer, default=8)
    sim_instructor: Mapped[bool] = mapped_column(Boolean, default=False)
    availability: Mapped[dict] = mapped_column(JSON, default=dict)  # day -> [slots]
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now()
    )
    
    def __repr__(self) -> str:
        return f"<Instructor(id={self.id}, name={self.name})>"
    
    def is_current_for(self, sortie_type: str) -> bool:
        """Check if instructor is current for a specific sortie type."""
        if sortie_type not in self.currency:
            return False
        # Currency check: within 90 days
        from datetime import timedelta
        last_flight = datetime.fromisoformat(self.currency[sortie_type])
        return (datetime.now() - last_flight).days <= 90
