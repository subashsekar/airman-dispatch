"""Pydantic schemas for Sortie and Roster models."""

from datetime import date, datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class SortieAssignment(BaseModel):
    """Schema for a single sortie assignment."""
    slot_id: str
    start: str
    end: str
    activity: str = Field(..., pattern="^(FLIGHT|SIM)$")
    student_id: str
    instructor_id: str
    resource_id: str
    sortie_type: str
    dispatch_decision: str = Field(..., pattern="^(GO|NO_GO|NEEDS_REVIEW|PENDING)$")
    reasons: List[str] = Field(default_factory=list)
    citations: List[str] = Field(default_factory=list)
    weather_at_dispatch: Optional[Dict[str, Any]] = None


class DayRoster(BaseModel):
    """Schema for a single day's roster."""
    date: date
    slots: List[SortieAssignment] = Field(default_factory=list)


class UnassignedEntry(BaseModel):
    """Schema for unassigned entities."""
    entity: str
    id: str
    reason: str


class RosterOutput(BaseModel):
    """Output schema for generated roster."""
    week_start: date
    base_icao: str
    roster: List[DayRoster]
    unassigned: List[UnassignedEntry] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=datetime.utcnow)


class RosterRequest(BaseModel):
    """Request schema for roster generation."""
    week_start: date
    base_icao: str = Field(default="VOBG")


class RosterSlot(BaseModel):
    """Schema for a roster slot (used in reallocation)."""
    student_id: str
    instructor_id: str
    aircraft_id: str
    exercise: str
    start_time: datetime
    end_time: datetime
    go_no_go: bool = True
