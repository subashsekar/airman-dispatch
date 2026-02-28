"""Dispatch service for making GO/NO-GO decisions."""

from datetime import date
from typing import Optional, List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.models import Sortie, Student
from src.schemas import WeatherData, DispatchDecision, SortieAssignment
from src.services.rag_engine import RAGEngine
from src.services.weather import WeatherService


class DispatchService:
    """Service for making dispatch decisions."""
    
    def __init__(self, db: AsyncSession, rag_engine: RAGEngine, weather_service: WeatherService):
        self.db = db
        self.rag = rag_engine
        self.weather = weather_service
    
    async def decide_dispatch(
        self,
        sortie: Sortie,
        weather: WeatherData
    ) -> DispatchDecision:
        """
        Make a dispatch decision for a sortie based on weather and rules.
        
        Args:
            sortie: The sortie to evaluate
            weather: Current weather data
            
        Returns:
            DispatchDecision with GO/NO-GO/NEEDS_REVIEW and citations
        """
        # Load student info
        result = await self.db.execute(
            select(Student).where(Student.id == sortie.student_id)
        )
        student = result.scalar_one_or_none()
        
        if not student:
            return DispatchDecision(
                decision="NEEDS_REVIEW",
                reasons=["STUDENT_NOT_FOUND"],
                citations=[]
            )
        
        # Get weather minima from RAG
        minima = await self.rag.get_weather_minima(
            student.stage,
            sortie.sortie_type
        )
        
        reasons = []
        citations = minima.get("citations", [])
        
        # Check if weather is available
        if weather.confidence == "unavailable":
            return DispatchDecision(
                decision="NEEDS_REVIEW",
                reasons=["WEATHER_UNAVAILABLE"],
                citations=citations
            )
        
        # Check ceiling
        if weather.ceiling is not None and minima["ceiling"] is not None:
            if weather.ceiling < minima["ceiling"]:
                reasons.append("WX_BELOW_MINIMA")
        
        # Check visibility
        if weather.visibility is not None and minima["visibility"] is not None:
            if weather.visibility < minima["visibility"]:
                reasons.append("WX_BELOW_MINIMA")
        
        # Check wind
        if weather.wind_speed is not None and minima["wind"] is not None:
            if weather.wind_speed > minima["wind"]:
                reasons.append("WX_HIGH_WIND")
        
        # Solo flight additional checks
        if sortie.sortie_type == "SOLO":
            if not student.solo_eligible:
                reasons.append("NOT_SOLO_ELIGIBLE")
            
            # Solo requires stricter weather
            if weather.ceiling is not None and weather.ceiling < 2000:
                reasons.append("WX_BELOW_SOLO_MINIMA")
            if weather.visibility is not None and weather.visibility < 8.0:
                reasons.append("WX_BELOW_SOLO_MINIMA")
        
        # Make decision
        if reasons:
            decision = "NO_GO"
        else:
            decision = "GO"
            reasons.append("WX_ABOVE_MINIMA")
        
        # Add rule citations
        citations.extend([
            "rules:weather_minima#stage_based",
            "rules:dispatch_rules#weather_constraints"
        ])
        
        return DispatchDecision(
            decision=decision,
            reasons=reasons,
            citations=list(set(citations))  # Remove duplicates
        )
    
    async def update_sortie_decision(
        self,
        sortie_id: str,
        decision: DispatchDecision,
        weather: WeatherData
    ) -> Sortie:
        """Update a sortie with dispatch decision."""
        result = await self.db.execute(
            select(Sortie).where(Sortie.id == sortie_id)
        )
        sortie = result.scalar_one()
        
        sortie.dispatch_decision = decision.decision
        sortie.reasons = decision.reasons
        sortie.citations = decision.citations
        sortie.weather_at_dispatch = weather.model_dump(mode='json')
        
        await self.db.commit()
        return sortie
    
    async def recompute_date(
        self,
        target_date: date,
        base_icao: str
    ) -> List[Sortie]:
        """
        Recompute dispatch decisions for all sorties on a date.
        
        Args:
            target_date: Date to recompute
            base_icao: ICAO code for weather lookup
            
        Returns:
            List of updated sorties
        """
        # Get current weather
        weather = await self.weather.get_weather(base_icao, target_date)
        
        # Get all sorties for date
        result = await self.db.execute(
            select(Sortie).where(Sortie.date == target_date)
        )
        sorties = result.scalars().all()
        
        updated = []
        for sortie in sorties:
            decision = await self.decide_dispatch(sortie, weather)
            await self.update_sortie_decision(sortie.id, decision, weather)
            updated.append(sortie)
        
        return updated
