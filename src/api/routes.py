"""FastAPI routes for AIRMAN Dispatch Agent."""

from datetime import date
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.config import get_settings
from src.schemas import (
    IngestionResult, RosterOutput, RosterRequest,
    EvalReport, WeatherData
)
from src.models.roster_version import RosterVersion
from src.services.ingestion import IngestionService
from src.services.scheduler import Scheduler
from src.services.weather import WeatherService
from src.services.rag_engine import RAGEngine
from src.services.dispatch import DispatchService
from src.services.sim_converter import SimConverter
from src.services.evaluation import EvalService

router = APIRouter()
settings = get_settings()


# Dependency injection
def get_ingestion_service(db: AsyncSession = Depends(get_db)) -> IngestionService:
    return IngestionService(db)


def get_scheduler(db: AsyncSession = Depends(get_db)) -> Scheduler:
    return Scheduler(db)


def get_weather_service() -> WeatherService:
    return WeatherService()


def get_rag_engine() -> RAGEngine:
    return RAGEngine()


def get_dispatch_service(
    db: AsyncSession = Depends(get_db),
    rag: RAGEngine = Depends(get_rag_engine),
    weather: WeatherService = Depends(get_weather_service)
) -> DispatchService:
    return DispatchService(db, rag, weather)


def get_sim_converter(
    db: AsyncSession = Depends(get_db),
    rag: RAGEngine = Depends(get_rag_engine)
) -> SimConverter:
    return SimConverter(db, rag)


def get_eval_service(
    db: AsyncSession = Depends(get_db),
    scheduler: Scheduler = Depends(get_scheduler),
    dispatch: DispatchService = Depends(get_dispatch_service),
    weather: WeatherService = Depends(get_weather_service),
    rag: RAGEngine = Depends(get_rag_engine)
) -> EvalService:
    return EvalService(db, scheduler, dispatch, weather, rag)


@router.post("/ingest/run", response_model=IngestionResult)
async def run_ingestion(
    service: IngestionService = Depends(get_ingestion_service)
):
    """
    Run data ingestion from bucket.
    
    Loads and validates data from the configured bucket path,
    updating the database with any changes.
    """
    try:
        result = await service.ingest_all()
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/roster/generate", response_model=RosterOutput)
async def generate_roster(
    request: RosterRequest,
    db: AsyncSession = Depends(get_db),
    scheduler: Scheduler = Depends(get_scheduler),
    dispatch: DispatchService = Depends(get_dispatch_service),
    weather: WeatherService = Depends(get_weather_service),
    sim_converter: SimConverter = Depends(get_sim_converter)
):
    """
    Generate a 7-day roster with weather-aware dispatch decisions.
    
    Creates a draft roster and applies weather-based GO/NO-GO decisions,
    converting eligible NO-GO sorties to simulator sessions.
    """
    try:
        # Generate roster
        roster = await scheduler.generate_roster(
            week_start=request.week_start,
            base_icao=request.base_icao
        )
        
        # Apply weather and dispatch decisions for each day
        for day in roster.roster:
            # Get weather for this date
            weather_data = await weather.get_weather(request.base_icao, day.date)
            
            # Get sorties for this date
            sorties = await scheduler.get_sorties_for_date(day.date)
            
            # Make dispatch decisions
            for sortie in sorties:
                decision = await dispatch.decide_dispatch(sortie, weather_data)
                await dispatch.update_sortie_decision(sortie.id, decision, weather_data)
            
            # Convert NO-GO to SIM where possible
            await sim_converter.process_no_go_sorties(day.date)
        
        # Save the roster as a version in the roster_versions table
        import uuid
        from sqlalchemy import select, desc
        from datetime import timedelta
        
        # Get the latest version number to increment
        latest_result = await db.execute(
            select(RosterVersion).where(RosterVersion.base_icao == request.base_icao)
            .order_by(desc(RosterVersion.version)).limit(1)
        )
        latest = latest_result.scalar_one_or_none()
        new_version_num = (latest.version + 1) if latest else 1
        
        # Convert the roster to dict and handle date/datetime serialization
        import json
        from datetime import date, datetime
        from decimal import Decimal
        
        def json_serializer(obj):
            """Custom serializer for non-serializable objects."""
            if isinstance(obj, (date, datetime)):
                return obj.isoformat()
            if isinstance(obj, Decimal):
                return float(obj)
            raise TypeError(f"Object of type {type(obj)} is not JSON serializable")
        
        roster_dict = json.loads(json.dumps(roster.model_dump(), default=json_serializer))
        
        # Create a new roster version
        roster_version = RosterVersion(
            id=f"ver-{uuid.uuid4().hex[:8]}",  # Generate a unique ID
            version=new_version_num,
            week_start=request.week_start,
            base_icao=request.base_icao,
            roster_data=roster_dict,  # Convert the roster to JSON-serializable dict
            status="active",  # Mark as active
            correlation_id=f"gen-{uuid.uuid4().hex[:8]}"  # Generate correlation ID
        )
        
        # Add to database and commit
        db.add(roster_version)
        await db.commit()
        await db.refresh(roster_version)
        
        return roster
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/dispatch/recompute")
async def recompute_dispatch(
    target_date: date,
    base_icao: str = "VOBG",
    dispatch: DispatchService = Depends(get_dispatch_service),
    sim_converter: SimConverter = Depends(get_sim_converter)
):
    """
    Recompute dispatch decisions for a specific date.
    
    Useful when weather conditions change after initial roster generation.
    """
    try:
        # Recompute decisions
        updated = await dispatch.recompute_date(target_date, base_icao)
        
        # Try SIM conversion for new NO-GO sorties
        converted, unconverted = await sim_converter.process_no_go_sorties(target_date)
        
        return {
            "date": target_date.isoformat(),
            "sorties_updated": len(updated),
            "converted_to_sim": len(converted),
            "remaining_no_go": len(unconverted)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/weather/{icao}")
async def get_weather(
    icao: str,
    target_date: Optional[date] = None,
    weather: WeatherService = Depends(get_weather_service)
):
    """
    Get weather data for an ICAO code.
    
    Returns current or forecast weather including ceiling, visibility,
    wind, and confidence level.
    """
    try:
        weather_data = await weather.get_weather(icao, target_date)
        return weather_data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/rag/ingest")
async def ingest_rules(
    rag: RAGEngine = Depends(get_rag_engine)
):
    """
    Ingest rule documents into the RAG vector store.
    
    Loads weather_minima.md and dispatch_rules.md, chunks them,
    and stores embeddings for retrieval.
    """
    try:
        from pathlib import Path
        bucket_path = Path(settings.bucket_path)
        count = await rag.ingest_rules(bucket_path)
        return {"chunks_ingested": count}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/rag/query")
async def query_rules(
    query: str,
    stage: Optional[str] = None,
    sortie_type: Optional[str] = None,
    rag: RAGEngine = Depends(get_rag_engine)
):
    """
    Query the RAG system for relevant rules.
    
    Returns rule citations with relevance scores.
    """
    try:
        context = {}
        if stage:
            context["stage"] = stage
        if sortie_type:
            context["sortie_type"] = sortie_type
        
        citations = await rag.query_rules(query, context)
        return {"citations": [c.model_dump() for c in citations]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/eval/run", response_model=EvalReport)
async def run_evaluation(
    scenarios: Optional[List[str]] = None,
    eval_service: EvalService = Depends(get_eval_service)
):
    """
    Run the evaluation harness on scenario snapshots.
    
    Tests the system against predefined scenarios and returns
    metrics including constraint violations and weather accuracy.
    """
    try:
        report = await eval_service.run_all_scenarios(scenarios)
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/eval/scenarios")
async def list_scenarios():
    """List all available evaluation scenarios."""
    from pathlib import Path
    scenarios_path = Path(settings.scenarios_path)
    
    if not scenarios_path.exists():
        return {"scenarios": []}
    
    scenarios = [f.stem for f in scenarios_path.glob("*.yml")]
    return {"scenarios": scenarios}


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": settings.api_version,
        "service": settings.api_title
    }
