"""API routes for disruption handling."""

from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Header, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_async_session
from src.schemas.disruption import (
    DisruptionEventCreate,
    DisruptionEventResponse,
    ReallocationResponse,
    WeatherUpdateEvent,
    AircraftUnserviceableEvent,
    InstructorUnavailableEvent,
    StudentUnavailableEvent
)
from src.services.reallocation import DisruptionHandler
from src.services.churn_minimizer import ChurnMinimizer
from src.agents.workflow import reallocation_workflow
from src.models.roster_version import RosterVersion

router = APIRouter(prefix="/api/v1/disruptions", tags=["disruptions"])


@router.post("/webhook", response_model=DisruptionEventResponse)
async def receive_disruption(
    event: DisruptionEventCreate,
    background_tasks: BackgroundTasks,
    idempotency_key: Optional[str] = Header(None),
    session: AsyncSession = Depends(get_async_session)
):
    """
    Receive disruption event webhook.
    
    Supports:
    - WEATHER_UPDATE: Weather conditions changed
    - AIRCRAFT_UNSERVICEABLE: Aircraft went unserviceable
    - INSTRUCTOR_UNAVAILABLE: Instructor became unavailable
    - STUDENT_UNAVAILABLE: Student became unavailable
    """
    # Store disruption event
    from src.models.disruption_event import DisruptionEvent
    import uuid
    
    disruption = DisruptionEvent(
        id=str(uuid.uuid4())[:8],
        event_type=event.event_type,
        event_data=event.data,
        affected_date_range={"from": event.date_from.isoformat(), "to": event.date_to.isoformat()},
        correlation_id=idempotency_key or str(datetime.utcnow().timestamp()),
        processed=False
    )
    session.add(disruption)
    await session.commit()
    await session.refresh(disruption)
    
    # Trigger reallocation in background
    background_tasks.add_task(
        process_disruption,
        disruption.id,
        event,
        idempotency_key
    )
    
    return DisruptionEventResponse(
        id=disruption.id,
        event_type=event.event_type,
        status="received",
        correlation_id=idempotency_key or str(datetime.utcnow().timestamp()),
        message="Disruption received, processing in background"
    )


@router.post("/weather", response_model=ReallocationResponse)
async def handle_weather_update(
    event: WeatherUpdateEvent,
    idempotency_key: Optional[str] = Header(None),
    session: AsyncSession = Depends(get_async_session)
):
    """Handle weather update disruption."""
    from src.services.dispatch import DispatchService
    from src.services.weather import WeatherService
    from src.services.rag_engine import RAGEngine
    
    rag_engine = RAGEngine()
    weather_service = WeatherService()
    dispatch = DispatchService(session, rag_engine, weather_service)
    handler = DisruptionHandler(session, dispatch, weather_service)
    
    affected = await handler.handle_weather_update(
        {"from": event.date_from, "to": event.date_to},
        event.weather_data
    )
    
    if not affected:
        return ReallocationResponse(
            status="no_impact",
            affected_sorties=[],
            message="Weather update did not affect any sorties"
        )
    
    # Trigger reallocation workflow
    result = await reallocation_workflow.ainvoke({
        "disruption_event": {
            "type": "WEATHER_UPDATE",
            "data": event.dict(),
            "affected_slots": affected
        },
        "correlation_id": idempotency_key or str(datetime.utcnow().timestamp())
    })
    
    return ReallocationResponse(
        status="reallocated",
        affected_sorties=affected,
        new_roster=result.get("final_roster"),
        change_summary=result.get("change_summary"),
        correlation_id=result.get("correlation_id")
    )


@router.post("/aircraft/{aircraft_id}/unserviceable", response_model=ReallocationResponse)
async def handle_aircraft_unserviceable(
    aircraft_id: str,
    event: AircraftUnserviceableEvent,
    idempotency_key: Optional[str] = Header(None),
    session: AsyncSession = Depends(get_async_session)
):
    """Mark aircraft as unserviceable and reallocate affected sorties."""
    from src.services.dispatch import DispatchService
    from src.services.weather import WeatherService
    from src.services.rag_engine import RAGEngine
    
    rag_engine = RAGEngine()
    weather_service = WeatherService()
    dispatch = DispatchService(session, rag_engine, weather_service)
    handler = DisruptionHandler(session, dispatch, weather_service)
    
    affected = await handler.handle_aircraft_unserviceable(
        aircraft_id,
        event.from_time,
        event.to_time
    )
    
    if not affected:
        return ReallocationResponse(
            status="no_impact",
            affected_sorties=[],
            message="No sorties affected by aircraft unserviceability"
        )
    
    result = await reallocation_workflow.ainvoke({
        "disruption_event": {
            "type": "AIRCRAFT_UNSERVICEABLE",
            "aircraft_id": aircraft_id,
            "affected_slots": affected
        },
        "correlation_id": idempotency_key or str(datetime.utcnow().timestamp())
    })
    
    return ReallocationResponse(
        status="reallocated",
        affected_sorties=affected,
        new_roster=result.get("final_roster"),
        change_summary=result.get("change_summary"),
        correlation_id=result.get("correlation_id")
    )


@router.post("/instructors/{instructor_id}/unavailable", response_model=ReallocationResponse)
async def handle_instructor_unavailable(
    instructor_id: str,
    event: InstructorUnavailableEvent,
    idempotency_key: Optional[str] = Header(None),
    session: AsyncSession = Depends(get_async_session)
):
    """Mark instructor as unavailable and reallocate affected sorties."""
    from src.services.dispatch import DispatchService
    from src.services.weather import WeatherService
    from src.services.rag_engine import RAGEngine
    
    rag_engine = RAGEngine()
    weather_service = WeatherService()
    dispatch = DispatchService(session, rag_engine, weather_service)
    handler = DisruptionHandler(session, dispatch, weather_service)
    
    affected = await handler.handle_instructor_unavailable(
        instructor_id,
        event.from_time,
        event.to_time
    )
    
    if not affected:
        return ReallocationResponse(
            status="no_impact",
            affected_sorties=[],
            message="No sorties affected by instructor unavailability"
        )
    
    result = await reallocation_workflow.ainvoke({
        "disruption_event": {
            "type": "INSTRUCTOR_UNAVAILABLE",
            "instructor_id": instructor_id,
            "affected_slots": affected
        },
        "correlation_id": idempotency_key or str(datetime.utcnow().timestamp())
    })
    
    return ReallocationResponse(
        status="reallocated",
        affected_sorties=affected,
        new_roster=result.get("final_roster"),
        change_summary=result.get("change_summary"),
        correlation_id=result.get("correlation_id")
    )


@router.post("/students/{student_id}/unavailable", response_model=ReallocationResponse)
async def handle_student_unavailable(
    student_id: str,
    event: StudentUnavailableEvent,
    idempotency_key: Optional[str] = Header(None),
    session: AsyncSession = Depends(get_async_session)
):
    """Mark student as unavailable and reallocate affected sorties."""
    from src.services.dispatch import DispatchService
    from src.services.weather import WeatherService
    from src.services.rag_engine import RAGEngine
    
    rag_engine = RAGEngine()
    weather_service = WeatherService()
    dispatch = DispatchService(session, rag_engine, weather_service)
    handler = DisruptionHandler(session, dispatch, weather_service)
    
    affected = await handler.handle_student_unavailable(
        student_id,
        event.from_time,
        event.to_time
    )
    
    if not affected:
        return ReallocationResponse(
            status="no_impact",
            affected_sorties=[],
            message="No sorties affected by student unavailability"
        )
    
    result = await reallocation_workflow.ainvoke({
        "disruption_event": {
            "type": "STUDENT_UNAVAILABLE",
            "student_id": student_id,
            "affected_slots": affected
        },
        "correlation_id": idempotency_key or str(datetime.utcnow().timestamp())
    })
    
    return ReallocationResponse(
        status="reallocated",
        affected_sorties=affected,
        new_roster=result.get("final_roster"),
        change_summary=result.get("change_summary"),
        correlation_id=result.get("correlation_id")
    )


@router.get("/{disruption_id}/status")
async def get_disruption_status(
    disruption_id: str,
    session: AsyncSession = Depends(get_async_session)
):
    """Get status of a disruption event."""
    from src.models.disruption_event import DisruptionEvent
    from sqlalchemy import select
    
    result = await session.execute(
        select(DisruptionEvent).where(DisruptionEvent.id == disruption_id)
    )
    disruption = result.scalar_one_or_none()
    
    if not disruption:
        raise HTTPException(status_code=404, detail="Disruption not found")
    
    return {
        "id": disruption.id,
        "event_type": disruption.event_type,
        "status": "processed" if disruption.processed else "pending",
        "processed": disruption.processed,
        "correlation_id": disruption.correlation_id,
        "created_at": disruption.created_at,
        "processed_at": disruption.processed_at
    }


async def process_disruption(
    disruption_id: int,
    event: DisruptionEventCreate,
    correlation_id: Optional[str]
):
    """Background task to process disruption."""
    from src.database import AsyncSessionLocal
    from src.services.dispatch import DispatchService
    from src.services.weather import WeatherService
    from src.services.rag_engine import RAGEngine
    
    # Use the same session management as the main handlers
    async with AsyncSessionLocal() as session:
        try:
            rag_engine = RAGEngine()
            weather_service = WeatherService()
            dispatch = DispatchService(session, rag_engine, weather_service)
            handler = DisruptionHandler(session, dispatch, weather_service)
            
            # Process the disruption based on its type
            date_range = event.data.get("date_range", {})
            if not date_range:
                date_range = {"from": event.date_from, "to": event.date_to}
            
            affected = await handler.process_disruption(
                event.event_type,
                event.data,
                date_range
            )
            
            # Mark the disruption as processed
            await handler.mark_event_processed(disruption_id, {
                "affected_count": len(affected),
                "processed_at": datetime.utcnow().isoformat()
            })
            
            await session.commit()
        except Exception:
            await session.rollback()
            raise
