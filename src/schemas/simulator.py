"""Pydantic schemas for Simulator model."""

from datetime import datetime
from typing import Dict, List
from pydantic import BaseModel, Field


class SimulatorInput(BaseModel):
    """Input schema for simulator data."""
    id: str
    type: str
    max_sessions_day: int = Field(default=8, ge=1, le=20)
    availability: Dict[str, List[str]] = Field(default_factory=dict)


class SimulatorOutput(BaseModel):
    """Output schema for simulator data."""
    id: str
    type: str
    max_sessions_day: int
    availability: Dict[str, List[str]]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
