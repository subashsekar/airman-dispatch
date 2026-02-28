"""Student model for flight school students."""

from datetime import datetime
from typing import Optional, List
from sqlalchemy import String, Integer, Boolean, JSON, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base


class Student(Base):
    """Student model representing a flight school student."""
    
    __tablename__ = "students"
    
    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    stage: Mapped[str] = mapped_column(String(20), nullable=False)  # PPL, CPL, IR, ME
    priority: Mapped[int] = mapped_column(Integer, default=3)
    solo_eligible: Mapped[bool] = mapped_column(Boolean, default=False)
    required_sorties_week: Mapped[int] = mapped_column(Integer, default=3)
    availability: Mapped[dict] = mapped_column(JSON, default=dict)  # day -> [slots]
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, 
        server_default=func.now(),
        onupdate=func.now()
    )
    
    def __repr__(self) -> str:
        return f"<Student(id={self.id}, name={self.name}, stage={self.stage})>"
