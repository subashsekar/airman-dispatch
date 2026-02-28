"""Pydantic schemas for Aircraft model."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class AircraftInput(BaseModel):
    """Input schema for aircraft data."""
    id: str
    type: str
    maintenance_status: str = Field(default="available", pattern="^(available|maintenance|unavailable)$")
    availability_windows: List[dict] = Field(default_factory=list)
    sim_equivalent: Optional[str] = None


class AircraftOutput(BaseModel):
    """Output schema for aircraft data."""
    id: str
    type: str
    maintenance_status: str
    availability_windows: List[dict]
    sim_equivalent: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
