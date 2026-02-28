"""RequestIdempotency model for idempotent request handling."""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, DateTime, Integer, func
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base


class RequestIdempotency(Base):
    """RequestIdempotency model for tracking processed requests."""
    
    __tablename__ = "request_idempotency"
    
    request_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    request_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="processing")
    response_body: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    response_status: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    
    def __repr__(self) -> str:
        return f"<RequestIdempotency(request_id={self.request_id}, status={self.status})>"
