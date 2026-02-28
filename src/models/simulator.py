"""Simulator model for flight simulators."""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, JSON, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base


class Simulator(Base):
    """Simulator model representing a flight simulator."""
    
    __tablename__ = "simulators"
    
    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    type: Mapped[str] = mapped_column(String(50), nullable=False)  # FTD, FFS, etc
    max_sessions_day: Mapped[int] = mapped_column(Integer, default=8)
    availability: Mapped[dict] = mapped_column(JSON, default=dict)  # day -> [slots]
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now()
    )
    
    def __repr__(self) -> str:
        return f"<Simulator(id={self.id}, type={self.type})>"
