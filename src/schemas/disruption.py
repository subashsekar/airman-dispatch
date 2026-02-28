"""Pydantic schemas for disruption handling."""

from datetime import datetime, date
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class WeatherUpdateEvent(BaseModel):
    """Weather update disruption event."""
    event_type: str = "WEATHER_UPDATE"
    date_from: date
    date_to: date
    weather_data: Dict[str, Any]  # WeatherData fields


class AircraftUnserviceableEvent(BaseModel):
    """Aircraft unserviceable disruption event."""
    event_type: str = "AIRCRAFT_UNSERVICEABLE"
    from_time: datetime
    to_time: datetime


class InstructorUnavailableEvent(BaseModel):
    """Instructor unavailable disruption event."""
    event_type: str = "INSTRUCTOR_UNAVAILABLE"
    from_time: datetime
    to_time: datetime


class StudentUnavailableEvent(BaseModel):
    """Student unavailable disruption event."""
    event_type: str = "STUDENT_UNAVAILABLE"
    from_time: datetime
    to_time: datetime


class DisruptionEventCreate(BaseModel):
    """Create schema for disruption events."""
    event_type: str = Field(..., pattern="^(WEATHER_UPDATE|AIRCRAFT_UNSERVICEABLE|INSTRUCTOR_UNAVAILABLE|STUDENT_UNAVAILABLE)$")
    data: Dict[str, Any]
    date_from: date
    date_to: date


class DisruptionEventResponse(BaseModel):
    """Response schema for disruption events."""
    id: str
    event_type: str
    status: str
    correlation_id: str
    message: str


class ReallocationResponse(BaseModel):
    """Response schema for reallocation."""
    status: str
    affected_sorties: List[str]
    new_roster: Optional[Dict[str, Any]] = None
    change_summary: Optional[Dict[str, Any]] = None
    correlation_id: Optional[str] = None
    message: Optional[str] = None


class DisruptionEventInput(BaseModel):
    """Input schema for disruption events."""
    event_type: str = Field(..., pattern="^(WEATHER_UPDATE|AIRCRAFT_UNSERVICEABLE|INSTRUCTOR_UNAVAILABLE|STUDENT_UNAVAILABLE)$")
    event_data: Dict[str, Any]
    affected_date_range: Dict[str, date]


class ReallocationResult(BaseModel):
    """Result of reallocation operation."""
    correlation_id: str
    original_roster: Dict[str, Any]
    new_roster: Dict[str, Any]
    affected_slots: List[str]
    changed_slots: List[Dict[str, Any]]
    churn_rate: float
    coverage_maintained: float
    change_summary: Dict[str, Any]
    created_version: int


class RosterVersionOutput(BaseModel):
    """Output schema for roster version."""
    id: str
    version: int
    week_start: date
    base_icao: str
    change_summary: Dict[str, Any]
    correlation_id: str
    created_at: datetime
    created_by: Optional[str]


class RosterDiffOutput(BaseModel):
    """Output schema for roster diff."""
    version_from: int
    version_to: int
    added_slots: List[Dict[str, Any]]
    removed_slots: List[Dict[str, Any]]
    modified_slots: List[Dict[str, Any]]
    unchanged_count: int
    churn_rate: float
