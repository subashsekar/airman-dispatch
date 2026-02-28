"""Pydantic schemas for metrics."""

from pydantic import BaseModel


class MetricsOutput(BaseModel):
    """Output schema for system metrics."""
    churn_rate: float
    coverage: float
    violations: int
    avg_replan_time_ms: float
    total_reallocations: int
