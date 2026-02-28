"""Aircraft model for flight school aircraft."""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, JSON, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base


class Aircraft(Base):
    """Aircraft model representing a flight school aircraft."""
    
    __tablename__ = "aircraft"
    
    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    type: Mapped[str] = mapped_column(String(50), nullable=False)  # C172, PA28, etc
    maintenance_status: Mapped[str] = mapped_column(String(20), default="available")  # available, maintenance, unavailable
    availability_windows: Mapped[list] = mapped_column(JSON, default=list)  # [{day, start, end}]
    sim_equivalent: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # Maps to simulator type
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now()
    )
    
    def __repr__(self) -> str:
        return f"<Aircraft(id={self.id}, type={self.type}, status={self.maintenance_status})>"
    
    def is_available(self) -> bool:
        """Check if aircraft is available for scheduling."""
        return self.maintenance_status == "available"
