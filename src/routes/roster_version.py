"""API routes for roster versioning."""

from typing import List, Optional
from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from src.database import get_async_session
from src.models.roster_version import RosterVersion
from src.schemas.sortie import RosterOutput

router = APIRouter(prefix="/api/v1/rosters", tags=["roster-versions"])


@router.get("/versions", response_model=List[dict])
async def list_roster_versions(
    from_date: Optional[date] = Query(None),
    to_date: Optional[date] = Query(None),
    limit: int = Query(10, ge=1, le=100),
    session: AsyncSession = Depends(get_async_session)
):
    """List roster versions with optional date filtering."""
    query = select(RosterVersion).order_by(desc(RosterVersion.created_at))
    
    if from_date:
        query = query.where(RosterVersion.week_start >= from_date)
    if to_date:
        # Assuming a week roster, compare with week_start + 6 days
        from sqlalchemy import and_
        query = query.where(RosterVersion.week_start <= to_date)
    
    query = query.limit(limit)
    
    result = await session.execute(query)
    versions = result.scalars().all()
    
    return [
        {
            "id": v.id,
            "version_number": v.version,
            "date_from": v.week_start,
            "date_to": v.week_start + timedelta(days=6),  # Assuming 7-day weeks
            "status": "active",  # This is a simplification
            "correlation_id": v.correlation_id,
            "created_at": v.created_at,
            "created_by": v.created_by
        }
        for v in versions
    ]


@router.get("/versions/{version_id}")
async def get_roster_version(
    version_id: str,
    session: AsyncSession = Depends(get_async_session)
):
    """Get specific roster version."""
    result = await session.execute(
        select(RosterVersion).where(RosterVersion.id == version_id)
    )
    version = result.scalar_one_or_none()
    
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    
    return {
        "id": version.id,
        "version_number": version.version,
        "date_from": version.week_start,
        "date_to": version.week_start + timedelta(days=6),  # Assuming 7-day weeks
        "roster_data": version.roster_data,
        "status": "active",  # This is a simplification
        "correlation_id": version.correlation_id,
        "change_summary": version.change_summary,
        "created_at": version.created_at,
        "created_by": version.created_by
    }


@router.get("/versions/{version_id}/diff/{compare_version_id}")
async def compare_roster_versions(
    version_id: str,
    compare_version_id: str,
    session: AsyncSession = Depends(get_async_session)
):
    """Compare two roster versions and return diff."""
    from jsondiff import diff
    
    # Get both versions
    result = await session.execute(
        select(RosterVersion).where(RosterVersion.id.in_([version_id, compare_version_id]))
    )
    versions = result.scalars().all()
    
    if len(versions) != 2:
        raise HTTPException(status_code=404, detail="One or both versions not found")
    
    version_map = {v.id: v for v in versions}
    v1 = version_map[version_id]
    v2 = version_map[compare_version_id]
    
    # Calculate diff
    differences = diff(v1.roster_data, v2.roster_data)
    
    return {
        "version_1": {
            "id": v1.id,
            "version_number": v1.version_number,
            "created_at": v1.created_at
        },
        "version_2": {
            "id": v2.id,
            "version_number": v2.version_number,
            "created_at": v2.created_at
        },
        "differences": differences,
        "change_summary": v2.change_summary if v2.version > v1.version else v1.change_summary
    }


@router.post("/versions/{version_id}/rollback")
async def rollback_to_version(
    version_id: str,
    session: AsyncSession = Depends(get_async_session)
):
    """Rollback to a specific roster version."""
    result = await session.execute(
        select(RosterVersion).where(RosterVersion.id == version_id)
    )
    version = result.scalar_one_or_none()
    
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    
    # Create new version based on old one
    latest_result = await session.execute(
        select(RosterVersion).order_by(desc(RosterVersion.version)).limit(1)
    )
    latest = latest_result.scalar_one_or_none()
    new_version_num = (latest.version + 1) if latest else 1
    
    rollback_version = RosterVersion(
        version=new_version_num,
        week_start=version.week_start,
        roster_data=version.roster_data,
        status="active",
        correlation_id=f"rollback-{version_id}",
        change_summary={
            "action": "rollback",
            "from_version": version_id,
            "from_version_number": version.version
        }
    )
    
    session.add(rollback_version)
    await session.commit()
    await session.refresh(rollback_version)
    
    return {
        "message": "Rolled back successfully",
        "new_version_id": rollback_version.id,
        "new_version_number": rollback_version.version_number,
        "rolled_back_to": version_id
    }


@router.get("/current")
async def get_current_roster(
    from_date: Optional[date] = Query(None),
    to_date: Optional[date] = Query(None),
    session: AsyncSession = Depends(get_async_session)
):
    """Get current active roster."""
    query = select(RosterVersion).where(
        RosterVersion.status == "active"
    ).order_by(desc(RosterVersion.version_number))
    
    if from_date:
        query = query.where(RosterVersion.week_start >= from_date)
    if to_date:
        query = query.where(RosterVersion.week_start <= to_date)
    
    query = query.limit(1)
    
    result = await session.execute(query)
    version = result.scalar_one_or_none()
    
    if not version:
        raise HTTPException(status_code=404, detail="No active roster found")
    
    return {
        "id": version.id,
        "version_number": version.version,
        "date_from": version.week_start,
        "date_to": version.week_start + timedelta(days=6),  # Assuming 7-day weeks
        "roster_data": version.roster_data,
        "created_at": version.created_at,
        "correlation_id": version.correlation_id
    }
