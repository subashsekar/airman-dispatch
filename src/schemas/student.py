"""Pydantic schemas for Student model."""

from datetime import datetime
from typing import Dict, List
from pydantic import BaseModel, Field


class StudentInput(BaseModel):
    """Input schema for student data."""
    id: str
    name: str
    stage: str = Field(..., pattern="^(PPL|CPL|IR|ME)$")
    priority: int = Field(default=3, ge=1, le=5)
    solo_eligible: bool = False
    required_sorties_week: int = Field(default=3, ge=0, le=10)
    availability: Dict[str, List[str]] = Field(default_factory=dict)


class StudentOutput(BaseModel):
    """Output schema for student data."""
    id: str
    name: str
    stage: str
    priority: int
    solo_eligible: bool
    required_sorties_week: int
    availability: Dict[str, List[str]]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
