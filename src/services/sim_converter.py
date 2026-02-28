"""SIM Converter service for converting NO-GO flights to simulator sessions."""

from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import date

from src.models import Sortie, Simulator, Instructor
from src.schemas import SortieAssignment
from src.services.rag_engine import RAGEngine


class SimConverter:
    """Service for converting NO-GO flight sorties to SIM sessions."""
    
    # Sortie types that can be converted to SIM
    SIM_COMPATIBLE_TYPES = [
        "INSTRUMENT",
        "PROCEDURES",
        "EMERGENCY",
        "CHK_PREP",
        "SYSTEMS"
    ]
    
    def __init__(self, db: AsyncSession, rag_engine: RAGEngine):
        self.db = db
        self.rag = rag_engine
    
    async def _get_available_simulators(self) -> List[Simulator]:
        """Get all simulators."""
        result = await self.db.execute(select(Simulator))
        return result.scalars().all()
    
    async def _get_sim_instructors(self) -> List[Instructor]:
        """Get instructors qualified for simulator instruction."""
        result = await self.db.execute(
            select(Instructor).where(Instructor.sim_instructor == True)
        )
        return result.scalars().all()
    
    async def _count_sim_sessions(self, sim_id: str, target_date: date) -> int:
        """Count existing simulator sessions for a simulator on a date."""
        result = await self.db.execute(
            select(func.count())
            .select_from(Sortie)
            .where(
                Sortie.resource_id == sim_id,
                Sortie.date == target_date,
                Sortie.activity == "SIM"
            )
        )
        return result.scalar()
    
    async def _is_sim_available(
        self,
        simulator: Simulator,
        target_date: date,
        slot_id: str,
        sim_instructors: List[Instructor]
    ) -> bool:
        """Check if simulator is available for a slot."""
        import calendar
        day_name = calendar.day_name[target_date.weekday()].lower()
        
        # Check simulator availability
        availability = simulator.availability or {}
        if day_name not in availability or slot_id not in availability[day_name]:
            return False
        
        # Check max sessions per day
        current_sessions = await self._count_sim_sessions(simulator.id, target_date)
        if current_sessions >= simulator.max_sessions_day:
            return False
        
        # Check if any sim instructor is available
        for instructor in sim_instructors:
            instructor_availability = instructor.availability or {}
            if day_name in instructor_availability and slot_id in instructor_availability[day_name]:
                # Check instructor not double-booked
                result = await self.db.execute(
                    select(func.count())
                    .select_from(Sortie)
                    .where(
                        Sortie.instructor_id == instructor.id,
                        Sortie.date == target_date,
                        Sortie.slot_id == slot_id
                    )
                )
                if result.scalar() == 0:
                    return True
        
        return False
    
    async def can_convert_to_sim(self, sortie_type: str) -> tuple[bool, List[str]]:
        """
        Check if a sortie type can be converted to simulator.
        
        Returns:
            Tuple of (can_convert, citations)
        """
        # Check against known compatible types
        can_convert = any(
            compatible in sortie_type.upper() 
            for compatible in self.SIM_COMPATIBLE_TYPES
        )
        
        # Also check RAG for rules
        is_eligible, citations = await self.rag.check_sim_substitution_eligible(sortie_type)
        
        return can_convert or is_eligible, citations
    
    async def convert_to_sim(
        self,
        sortie: Sortie
    ) -> Optional[SortieAssignment]:
        """
        Try to convert a NO-GO flight sortie to a SIM session.
        
        Args:
            sortie: The NO-GO sortie to convert
            
        Returns:
            New SortieAssignment for SIM session, or None if conversion not possible
        """
        # Check if sortie type is SIM-compatible
        can_convert, citations = await self.can_convert_to_sim(sortie.sortie_type)
        
        if not can_convert:
            return None
        
        # Get available simulators
        simulators = await self._get_available_simulators()
        sim_instructors = await self._get_sim_instructors()
        
        if not simulators or not sim_instructors:
            return None
        
        # Find suitable simulator and instructor
        for simulator in simulators:
            if await self._is_sim_available(
                simulator, 
                sortie.date, 
                sortie.slot_id,
                sim_instructors
            ):
                # Find an available sim instructor
                import calendar
                day_name = calendar.day_name[sortie.date.weekday()].lower()
                
                for instructor in sim_instructors:
                    instructor_availability = instructor.availability or {}
                    if day_name in instructor_availability and sortie.slot_id in instructor_availability[day_name]:
                        # Check not double-booked
                        result = await self.db.execute(
                            select(func.count())
                            .select_from(Sortie)
                            .where(
                                Sortie.instructor_id == instructor.id,
                                Sortie.date == sortie.date,
                                Sortie.slot_id == sortie.slot_id
                            )
                        )
                        if result.scalar() == 0:
                            # Create SIM sortie
                            return SortieAssignment(
                                slot_id=sortie.slot_id,
                                start="",  # Will be filled from time slot
                                end="",
                                activity="SIM",
                                student_id=sortie.student_id,
                                instructor_id=instructor.id,
                                resource_id=simulator.id,
                                sortie_type=sortie.sortie_type,
                                dispatch_decision="GO",
                                reasons=["CONVERTED_FROM_NO_GO", "WX_BELOW_MINIMA"],
                                citations=citations + ["rules:weather_minima#sim_substitution"]
                            )
        
        return None
    
    async def process_no_go_sorties(
        self,
        target_date: date
    ) -> tuple[List[Sortie], List[Sortie]]:
        """
        Process all NO-GO sorties for a date and attempt SIM conversion.
        
        Returns:
            Tuple of (converted_sorties, unconverted_sorties)
        """
        result = await self.db.execute(
            select(Sortie).where(
                Sortie.date == target_date,
                Sortie.dispatch_decision == "NO_GO",
                Sortie.activity == "FLIGHT"
            )
        )
        no_go_sorties = result.scalars().all()
        
        converted = []
        unconverted = []
        
        for sortie in no_go_sorties:
            sim_assignment = await self.convert_to_sim(sortie)
            
            if sim_assignment:
                # Update the sortie
                sortie.activity = "SIM"
                sortie.resource_id = sim_assignment.resource_id
                sortie.instructor_id = sim_assignment.instructor_id
                sortie.dispatch_decision = "GO"
                sortie.reasons = sim_assignment.reasons
                sortie.citations = sim_assignment.citations
                
                converted.append(sortie)
            else:
                unconverted.append(sortie)
        
        await self.db.commit()
        return converted, unconverted
