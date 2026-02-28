"""DisruptionEvent model for tracking disruptions."""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, DateTime, JSON, Boolean, func
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base


class DisruptionEvent(Base):
    """DisruptionEvent model for tracking disruption events."""
    
    __tablename__ = "disruption_events"
    
    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    event_data: Mapped[dict] = mapped_column(JSON, nullable=False)
    affected_date_range: Mapped[dict] = mapped_column(JSON, nullable=False)
    processed: Mapped[bool] = mapped_column(Boolean, default=False)
    processed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    correlation_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    result_summary: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    
    def __repr__(self) -> str:
        return f"<DisruptionEvent(id={self.id}, type={self.event_type}, processed={self.processed})>"
