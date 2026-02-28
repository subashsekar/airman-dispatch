"""Metrics collection and reporting service."""

import time
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from collections import defaultdict

from prometheus_client import Counter, Histogram, Gauge, generate_latest


# Prometheus metrics
ROSTER_GENERATIONS = Counter(
    'roster_generations_total',
    'Total roster generations',
    ['status']
)

REALLOCATIONS = Counter(
    'reallocations_total',
    'Total reallocation events',
    ['disruption_type', 'status']
)

CHURN_RATE = Gauge(
    'roster_churn_rate',
    'Current roster churn rate',
    ['roster_id']
)

COVERAGE_PERCENTAGE = Gauge(
    'roster_coverage_percentage',
    'Roster coverage percentage',
    ['roster_id']
)

REPLAN_TIME = Histogram(
    'replan_duration_seconds',
    'Time spent on replanning',
    buckets=[.005, .01, .025, .05, .075, .1, .25, .5, .75, 1.0, 2.5, 5.0, 7.5, 10.0]
)

CONSTRAINT_VIOLATIONS = Counter(
    'constraint_violations_total',
    'Total constraint violations',
    ['violation_type']
)

CITATION_COVERAGE = Gauge(
    'citation_coverage_ratio',
    'Ratio of decisions with citations',
)


@dataclass
class RosterMetrics:
    """Metrics for a single roster."""
    roster_id: str
    generated_at: datetime
    coverage_percentage: float
    churn_rate: float = 0.0
    replan_time_ms: float = 0.0
    constraint_violations: int = 0
    citation_count: int = 0
    decision_count: int = 0
    
    @property
    def citation_coverage(self) -> float:
        """Calculate citation coverage ratio."""
        if self.decision_count == 0:
            return 0.0
        return self.citation_count / self.decision_count


class MetricsService:
    """Service for collecting and reporting metrics."""
    
    def __init__(self):
        self._roster_metrics: Dict[str, RosterMetrics] = {}
        self._disruption_stats: Dict[str, List[Dict]] = defaultdict(list)
        self._start_times: Dict[str, float] = {}
    
    def start_timer(self, operation_id: str):
        """Start timing an operation."""
        self._start_times[operation_id] = time.time()
    
    def end_timer(self, operation_id: str) -> float:
        """End timing and return duration in seconds."""
        if operation_id not in self._start_times:
            return 0.0
        
        duration = time.time() - self._start_times[operation_id]
        del self._start_times[operation_id]
        return duration
    
    def record_roster_generation(
        self,
        roster_id: str,
        success: bool,
        coverage_percentage: float,
        replan_time_ms: float = 0
    ):
        """Record roster generation metrics."""
        status = "success" if success else "failure"
        ROSTER_GENERATIONS.labels(status=status).inc()
        
        if success:
            COVERAGE_PERCENTAGE.labels(roster_id=roster_id).set(coverage_percentage)
            
            self._roster_metrics[roster_id] = RosterMetrics(
                roster_id=roster_id,
                generated_at=datetime.utcnow(),
                coverage_percentage=coverage_percentage,
                replan_time_ms=replan_time_ms
            )
    
    def record_reallocation(
        self,
        disruption_type: str,
        success: bool,
        affected_sorties: int,
        churn_rate: float,
        replan_time_ms: float
    ):
        """Record reallocation event metrics."""
        status = "success" if success else "failure"
        REALLOCATIONS.labels(disruption_type=disruption_type, status=status).inc()
        
        REPLAN_TIME.observe(replan_time_ms / 1000)
        
        self._disruption_stats[disruption_type].append({
            "timestamp": datetime.utcnow().isoformat(),
            "success": success,
            "affected_sorties": affected_sorties,
            "churn_rate": churn_rate,
            "replan_time_ms": replan_time_ms
        })
    
    def record_churn_rate(self, roster_id: str, churn_rate: float):
        """Record churn rate for a roster."""
        CHURN_RATE.labels(roster_id=roster_id).set(churn_rate)
        
        if roster_id in self._roster_metrics:
            self._roster_metrics[roster_id].churn_rate = churn_rate
    
    def record_constraint_violation(self, violation_type: str):
        """Record a constraint violation."""
        CONSTRAINT_VIOLATIONS.labels(violation_type=violation_type).inc()
    
    def record_citation(self, roster_id: str, has_citation: bool):
        """Record citation for a decision."""
        if roster_id not in self._roster_metrics:
            return
        
        metrics = self._roster_metrics[roster_id]
        metrics.decision_count += 1
        if has_citation:
            metrics.citation_count += 1
        
        CITATION_COVERAGE.set(metrics.citation_coverage)
    
    def get_roster_metrics(self, roster_id: str) -> Optional[RosterMetrics]:
        """Get metrics for a specific roster."""
        return self._roster_metrics.get(roster_id)
    
    def get_all_metrics(self) -> Dict[str, Any]:
        """Get all collected metrics."""
        total_rosters = len(self._roster_metrics)
        total_reallocations = sum(len(v) for v in self._disruption_stats.values())
        
        avg_churn = 0.0
        avg_coverage = 0.0
        
        if self._roster_metrics:
            avg_churn = sum(m.churn_rate for m in self._roster_metrics.values()) / total_rosters
            avg_coverage = sum(m.coverage_percentage for m in self._roster_metrics.values()) / total_rosters
        
        return {
            "total_rosters_generated": total_rosters,
            "total_reallocations": total_reallocations,
            "average_churn_rate": avg_churn,
            "average_coverage": avg_coverage,
            "disruption_breakdown": {
                k: len(v) for k, v in self._disruption_stats.items()
            }
        }
    
    def get_prometheus_metrics(self) -> bytes:
        """Get metrics in Prometheus format."""
        return generate_latest()
    
    def get_disruption_summary(self, hours: int = 24) -> Dict[str, Any]:
        """Get summary of disruptions in the last N hours."""
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        
        summary = {}
        for disruption_type, events in self._disruption_stats.items():
            recent = [e for e in events 
                     if datetime.fromisoformat(e["timestamp"]) > cutoff]
            
            if recent:
                summary[disruption_type] = {
                    "count": len(recent),
                    "success_rate": sum(1 for e in recent if e["success"]) / len(recent),
                    "avg_affected_sorties": sum(e["affected_sorties"] for e in recent) / len(recent),
                    "avg_churn_rate": sum(e["churn_rate"] for e in recent) / len(recent),
                    "avg_replan_time_ms": sum(e["replan_time_ms"] for e in recent) / len(recent)
                }
        
        return summary


# Global metrics instance
metrics_service = MetricsService()
