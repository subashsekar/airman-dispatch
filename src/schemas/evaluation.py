"""Pydantic schemas for Evaluation harness."""

from datetime import datetime
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field


class ScenarioResult(BaseModel):
    """Schema for scenario evaluation result."""
    scenario_id: str
    scenario_name: str
    hard_violations: int
    coverage_rate: float = Field(..., ge=0.0, le=1.0)
    go_rate: float = Field(..., ge=0.0, le=1.0)
    no_go_rate: float = Field(..., ge=0.0, le=1.0)
    sim_conversion_rate: float = Field(..., ge=0.0, le=1.0)
    citation_coverage: float = Field(..., ge=0.0, le=1.0)
    weather_accuracy: float = Field(..., ge=0.0, le=1.0)
    passed: bool
    details: Dict[str, Any] = Field(default_factory=dict)


class EvalReport(BaseModel):
    """Schema for evaluation report."""
    run_id: str
    run_at: datetime
    total_scenarios: int
    passed_scenarios: int
    failed_scenarios: int
    overall_metrics: Dict[str, float]
    scenario_results: List[ScenarioResult]
    summary: str
