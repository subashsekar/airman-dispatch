"""Pydantic schemas for Instructor model."""

from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class InstructorInput(BaseModel):
    """Input schema for instructor data."""
    id: str
    name: str
    ratings: List[str] = Field(default_factory=list)
    currency: Dict[str, str] = Field(default_factory=dict)
    max_duty_hours_day: int = Field(default=8, ge=1, le=12)
    sim_instructor: bool = False
    availability: Dict[str, List[str]] = Field(default_factory=dict)


class InstructorOutput(BaseModel):
    """Output schema for instructor data."""
    id: str
    name: str
    ratings: List[str]
    currency: Dict[str, str]
    max_duty_hours_day: int
    sim_instructor: bool
    availability: Dict[str, List[str]]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
