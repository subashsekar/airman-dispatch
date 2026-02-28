"""State definitions for LangGraph workflow."""

from typing import TypedDict, List, Optional, Dict, Any


class RosterState(TypedDict):
    """State for roster reallocation workflow."""
    current_roster: Dict[str, Any]
    disruption_event: Optional[Dict[str, Any]]
    affected_slots: List[str]
    candidate_reallocations: List[Dict[str, Any]]
    validation_result: Optional[Dict[str, Any]]
    final_roster: Optional[Dict[str, Any]]
    change_summary: Optional[Dict[str, Any]]
    correlation_id: str
    iteration_count: int
    max_iterations: int
