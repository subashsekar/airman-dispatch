"""Pydantic schemas for Ingestion."""

from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel


class IngestionResult(BaseModel):
    """Schema for ingestion run result."""
    run_id: str
    status: str
    run_at: datetime
    files_processed: List[str]
    files_changed: List[str]
    changes_detected: Dict[str, dict]
    records_created: int
    records_updated: int
    error_message: Optional[str] = None
