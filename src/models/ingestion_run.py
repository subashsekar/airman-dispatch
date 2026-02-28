"""IngestionRun model for tracking data ingestion."""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, DateTime, JSON, func
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base


class IngestionRun(Base):
    """IngestionRun model tracking data ingestion runs for idempotency."""
    
    __tablename__ = "ingestion_runs"
    
    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    run_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    file_hashes: Mapped[dict] = mapped_column(JSON, default=dict)  # filename -> sha256 hash
    changes_detected: Mapped[dict] = mapped_column(JSON, default=dict)  # Detailed diff log
    status: Mapped[str] = mapped_column(String(20), default="PENDING")  # PENDING, SUCCESS, FAILED
    error_message: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    
    def __repr__(self) -> str:
        return f"<IngestionRun(id={self.id}, status={self.status}, run_at={self.run_at})>"
