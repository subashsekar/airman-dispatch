"""Pydantic schemas for TimeSlot model."""

import re
from datetime import datetime
from pydantic import BaseModel, Field, field_validator


class TimeSlotInput(BaseModel):
    """Input schema for time slot data."""
    id: str
    start_time: str
    end_time: str
    duration_minutes: int = Field(..., ge=30, le=300)
    
    @field_validator('start_time', 'end_time')
    @classmethod
    def validate_time_format(cls, v: str) -> str:
        """Validate time is in strict HH:MM 24-hour format."""
        # Strict pattern: requires leading zero for hours 0-9
        pattern = r'^(0[0-9]|1[0-9]|2[0-3]):[0-5][0-9]$'
        if not re.match(pattern, v):
            raise ValueError(f"Invalid time format: '{v}'. Expected HH:MM (24-hour format with leading zero)")
        return v


class TimeSlotOutput(BaseModel):
    """Output schema for time slot data."""
    id: str
    start_time: str
    end_time: str
    duration_minutes: int
    created_at: datetime

    class Config:
        from_attributes = True
