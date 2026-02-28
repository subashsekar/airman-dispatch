"""Pydantic schemas for Weather data."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class WeatherData(BaseModel):
    """Schema for weather data."""
    ceiling: Optional[int] = Field(None, description="Cloud ceiling in feet")
    visibility: Optional[float] = Field(None, description="Visibility in km")
    wind_speed: Optional[int] = Field(None, description="Wind speed in knots")
    wind_direction: Optional[int] = Field(None, description="Wind direction in degrees")
    temperature: Optional[float] = Field(None, description="Temperature in Celsius")
    fetched_at: datetime = Field(default_factory=datetime.utcnow)
    confidence: str = Field(default="medium", pattern="^(high|medium|low|unavailable)$")
    fallback_reason: Optional[str] = None
