"""Pydantic schemas for Dispatch decisions."""

from typing import List, Optional
from pydantic import BaseModel, Field


class DispatchDecision(BaseModel):
    """Schema for dispatch decision."""
    decision: str = Field(..., pattern="^(GO|NO_GO|NEEDS_REVIEW|PENDING)$")
    reasons: List[str] = Field(default_factory=list)
    citations: List[str] = Field(default_factory=list)
    notes: Optional[str] = None


class RuleCitation(BaseModel):
    """Schema for a rule citation."""
    chunk_id: str
    content: str
    source: str
    relevance_score: float = Field(..., ge=0.0, le=1.0)
