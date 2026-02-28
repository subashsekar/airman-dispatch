"""RosterVersion model for versioning and audit trail."""

from datetime import datetime, date
from typing import Optional
from sqlalchemy import String, Integer, Date, DateTime, JSON, func
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base


class RosterVersion(Base):
    """RosterVersion model for tracking roster changes over time."""
    
    __tablename__ = "roster_versions"
    
    id: Mapped[str] = mapped_column(String(50), primary_key=True, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    week_start: Mapped[date] = mapped_column(Date, nullable=False)
    base_icao: Mapped[str] = mapped_column(String(10), nullable=False)
    roster_data: Mapped[dict] = mapped_column(JSON, nullable=False)
    diff_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    change_summary: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(20), default="active", index=True)
    correlation_id: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    created_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    def __repr__(self) -> str:
        return f"<RosterVersion(id={self.id}, version={self.version}, week_start={self.week_start})>"
