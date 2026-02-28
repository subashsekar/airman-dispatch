"""Sortie model for scheduled flight/training sessions."""

from datetime import datetime, date
from typing import Optional, List
from sqlalchemy import String, Date, DateTime, ForeignKey, JSON, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base


class Sortie(Base):
    """Sortie model representing a scheduled flight or simulator session."""
    
    __tablename__ = "sorties"
    
    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    slot_id: Mapped[str] = mapped_column(String(20), nullable=False)
    
    # Activity details
    activity: Mapped[str] = mapped_column(String(10), nullable=False)  # FLIGHT, SIM
    sortie_type: Mapped[str] = mapped_column(String(50), nullable=False)  # CIRCUITS, NAV, SOLO, etc
    
    # Participants
    student_id: Mapped[str] = mapped_column(ForeignKey("students.id"), nullable=False)
    instructor_id: Mapped[str] = mapped_column(ForeignKey("instructors.id"), nullable=False)
    resource_id: Mapped[str] = mapped_column(String(50), nullable=False)  # Aircraft or Simulator ID
    
    # Dispatch decision
    dispatch_decision: Mapped[str] = mapped_column(String(20), default="PENDING")  # GO, NO_GO, NEEDS_REVIEW
    reasons: Mapped[list] = mapped_column(JSON, default=list)
    citations: Mapped[list] = mapped_column(JSON, default=list)
    weather_at_dispatch: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now()
    )
    
    # Relationships
    student = relationship("Student", foreign_keys=[student_id])
    instructor = relationship("Instructor", foreign_keys=[instructor_id])
    
    def __repr__(self) -> str:
        return f"<Sortie(id={self.id}, date={self.date}, type={self.sortie_type}, decision={self.dispatch_decision})>"
