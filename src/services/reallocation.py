"""Reallocation service for handling disruptions."""

import uuid
from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from src.models import Sortie, Aircraft, Instructor, Student, DisruptionEvent
from src.schemas import WeatherData, DispatchDecision
from src.services.dispatch import DispatchService
from src.services.weather import WeatherService


class DisruptionHandler:
    """Handle different types of disruptions."""
    
    def __init__(
        self,
        db: AsyncSession,
        dispatch: DispatchService,
        weather: WeatherService
    ):
        self.db = db
        self.dispatch = dispatch
        self.weather = weather
    
    async def _get_sorties_in_range(
        self,
        start_date: date,
        end_date: date,
        **filters
    ) -> List[Sortie]:
        """Get sorties within date range with optional filters."""
        query = select(Sortie).where(
            and_(
                Sortie.date >= start_date,
                Sortie.date <= end_date
            )
        )
        
        for key, value in filters.items():
            if hasattr(Sortie, key):
                query = query.where(getattr(Sortie, key) == value)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def handle_weather_update(
        self,
        date_range: Dict[str, date],
        new_weather: Dict[str, Any]
    ) -> List[str]:
        """
        Handle weather update disruption.
        
        Returns list of affected sortie IDs that become NO_GO.
        """
        start_date = date_range.get("from") or date_range.get("start")
        end_date = date_range.get("to") or date_range.get("end")
        
        affected = []
        sorties = await self._get_sorties_in_range(start_date, end_date)
        
        weather_data = WeatherData(**new_weather)
        
        for sortie in sorties:
            if sortie.activity == "FLIGHT":
                decision = await self.dispatch.decide_dispatch(sortie, weather_data)
                if decision.decision == "NO_GO":
                    affected.append(sortie.id)
        
        return affected
    
    async def handle_aircraft_unserviceable(
        self,
        aircraft_id: str,
        from_time: datetime,
        to_time: datetime
    ) -> List[str]:
        """
        Handle aircraft becoming unserviceable.
        
        Returns list of affected sortie IDs.
        """
        start_date = from_time.date()
        end_date = to_time.date()
        
        affected = []
        sorties = await self._get_sorties_in_range(
            start_date,
            end_date,
            resource_id=aircraft_id
        )
        
        for sortie in sorties:
            if sortie.date == from_time.date():
                # Check if sortie time overlaps with unserviceable period
                # For simplicity, we assume full day unserviceability
                affected.append(sortie.id)
            elif sortie.date > from_time.date() and sortie.date < to_time.date():
                affected.append(sortie.id)
            elif sortie.date == to_time.date():
                affected.append(sortie.id)
        
        return affected
    
    async def handle_instructor_unavailable(
        self,
        instructor_id: str,
        from_time: datetime,
        to_time: datetime
    ) -> List[str]:
        """
        Handle instructor becoming unavailable.
        
        Returns list of affected sortie IDs.
        """
        start_date = from_time.date()
        end_date = to_time.date()
        
        affected = []
        sorties = await self._get_sorties_in_range(
            start_date,
            end_date,
            instructor_id=instructor_id
        )
        
        for sortie in sorties:
            affected.append(sortie.id)
        
        return affected
    
    async def handle_student_unavailable(
        self,
        student_id: str,
        from_time: datetime,
        to_time: datetime
    ) -> List[str]:
        """
        Handle student becoming unavailable.
        
        Returns list of affected sortie IDs.
        """
        start_date = from_time.date()
        end_date = to_time.date()
        
        affected = []
        sorties = await self._get_sorties_in_range(
            start_date,
            end_date,
            student_id=student_id
        )
        
        for sortie in sorties:
            affected.append(sortie.id)
        
        return affected
    
    async def process_disruption(
        self,
        event_type: str,
        event_data: Dict[str, Any],
        date_range: Dict[str, date]
    ) -> List[str]:
        """
        Process a disruption event and return affected slots.
        """
        if event_type == "WEATHER_UPDATE":
            return await self.handle_weather_update(
                date_range,
                event_data.get("new_weather", {})
            )
        elif event_type == "AIRCRAFT_UNSERVICEABLE":
            from_time_str = event_data.get("from_time")
            to_time_str = event_data.get("to_time")
            if not from_time_str or not to_time_str:
                return []
            try:
                from_time = datetime.fromisoformat(from_time_str)
                to_time = datetime.fromisoformat(to_time_str)
            except ValueError:
                return []
            return await self.handle_aircraft_unserviceable(
                event_data.get("aircraft_id"),
                from_time,
                to_time
            )
        elif event_type == "INSTRUCTOR_UNAVAILABLE":
            from_time_str = event_data.get("from_time")
            to_time_str = event_data.get("to_time")
            if not from_time_str or not to_time_str:
                return []
            try:
                from_time = datetime.fromisoformat(from_time_str)
                to_time = datetime.fromisoformat(to_time_str)
            except ValueError:
                return []
            return await self.handle_instructor_unavailable(
                event_data.get("instructor_id"),
                from_time,
                to_time
            )
        elif event_type == "STUDENT_UNAVAILABLE":
            from_time_str = event_data.get("from_time")
            to_time_str = event_data.get("to_time")
            if not from_time_str or not to_time_str:
                return []
            try:
                from_time = datetime.fromisoformat(from_time_str)
                to_time = datetime.fromisoformat(to_time_str)
            except ValueError:
                return []
            return await self.handle_student_unavailable(
                event_data.get("student_id"),
                from_time,
                to_time
            )
        else:
            return []
    
    async def record_disruption_event(
        self,
        event_type: str,
        event_data: Dict[str, Any],
        date_range: Dict[str, date],
        correlation_id: Optional[str] = None
    ) -> DisruptionEvent:
        """Record a disruption event in the database."""
        event = DisruptionEvent(
            id=str(uuid.uuid4())[:8],
            event_type=event_type,
            event_data=event_data,
            affected_date_range=date_range,
            correlation_id=correlation_id,
            processed=False
        )
        self.db.add(event)
        await self.db.commit()
        return event
    
    async def mark_event_processed(
        self,
        event_id: str,
        result_summary: Dict[str, Any]
    ):
        """Mark a disruption event as processed."""
        result = await self.db.execute(
            select(DisruptionEvent).where(DisruptionEvent.id == event_id)
        )
        event = result.scalar_one_or_none()
        
        if event:
            event.processed = True
            event.processed_at = datetime.utcnow()
            event.result_summary = result_summary
            await self.db.commit()
