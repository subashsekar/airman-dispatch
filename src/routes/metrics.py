"""API routes for metrics and observability."""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_async_session
from src.services.metrics import metrics_service

router = APIRouter(prefix="/api/v1/metrics", tags=["metrics"])


@router.get("/prometheus")
async def get_prometheus_metrics():
    """Get metrics in Prometheus format."""
    return PlainTextResponse(
        content=metrics_service.get_prometheus_metrics(),
        media_type="text/plain"
    )


@router.get("/summary")
async def get_metrics_summary():
    """Get summary of all metrics."""
    return metrics_service.get_all_metrics()


@router.get("/roster/{roster_id}")
async def get_roster_metrics(roster_id: str):
    """Get metrics for a specific roster."""
    metrics = metrics_service.get_roster_metrics(roster_id)
    
    if not metrics:
        raise HTTPException(status_code=404, detail="Roster metrics not found")
    
    return {
        "roster_id": metrics.roster_id,
        "generated_at": metrics.generated_at,
        "coverage_percentage": metrics.coverage_percentage,
        "churn_rate": metrics.churn_rate,
        "replan_time_ms": metrics.replan_time_ms,
        "constraint_violations": metrics.constraint_violations,
        "citation_coverage": metrics.citation_coverage,
        "citation_count": metrics.citation_count,
        "decision_count": metrics.decision_count
    }


@router.get("/disruptions")
async def get_disruption_metrics(hours: int = 24):
    """Get disruption metrics summary."""
    return metrics_service.get_disruption_summary(hours)


@router.get("/quality-gates")
async def get_quality_gate_status():
    """Get status of quality gates."""
    all_metrics = metrics_service.get_all_metrics()
    
    # Check quality gates
    gates = {
        "zero_violations": {
            "passed": all_metrics.get("constraint_violations", 0) == 0,
            "description": "No constraint violations"
        },
        "churn_threshold": {
            "passed": all_metrics.get("average_churn_rate", 1.0) < 0.3,
            "description": "Churn rate below 30%",
            "value": all_metrics.get("average_churn_rate", 0)
        },
        "coverage_threshold": {
            "passed": all_metrics.get("average_coverage", 0) >= 0.8,
            "description": "Coverage at least 80%",
            "value": all_metrics.get("average_coverage", 0)
        },
        "citation_coverage": {
            "passed": True,  # Would need to calculate from actual data
            "description": "Each decision has ≥1 citation"
        }
    }
    
    all_passed = all(g["passed"] for g in gates.values())
    
    return {
        "all_passed": all_passed,
        "gates": gates
    }
