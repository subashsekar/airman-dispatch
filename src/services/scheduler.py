"""Scheduler service for generating rosters."""

import uuid
from datetime import date, timedelta
from typing import List, Dict, Set, Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func

from src.models import Student, Instructor, Aircraft, Simulator, TimeSlot, Sortie
from src.schemas import (
    SortieAssignment, DayRoster, RosterOutput, UnassignedEntry,
    WeatherData
)


class Scheduler:
    """Service for generating flight school rosters."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def _get_active_students(self) -> List[Student]:
        """Get all active students."""
        result = await self.db.execute(select(Student))
        return result.scalars().all()
    
    async def _get_available_instructors(self) -> List[Instructor]:
        """Get all available instructors."""
        result = await self.db.execute(select(Instructor))
        return result.scalars().all()
    
    async def _get_available_aircraft(self) -> List[Aircraft]:
        """Get available aircraft."""
        result = await self.db.execute(
            select(Aircraft).where(Aircraft.maintenance_status == "available")
        )
        return result.scalars().all()
    
    async def _get_available_simulators(self) -> List[Simulator]:
        """Get all simulators."""
        result = await self.db.execute(select(Simulator))
        return result.scalars().all()
    
    async def _get_time_slots(self) -> List[TimeSlot]:
        """Get all time slots."""
        result = await self.db.execute(select(TimeSlot).order_by(TimeSlot.start_time))
        return result.scalars().all()
    
    def _get_day_name(self, d: date) -> str:
        """Get lowercase day name from date."""
        return d.strftime("%A").lower()
    
    def _is_student_available(self, student: Student, day: str, slot_id: str) -> bool:
        """Check if student is available for a slot."""
        availability = student.availability or {}
        return day in availability and slot_id in availability[day]
    
    def _is_instructor_available(self, instructor: Instructor, day: str, slot_id: str) -> bool:
        """Check if instructor is available for a slot."""
        availability = instructor.availability or {}
        return day in availability and slot_id in availability[day]
    
    def _instructor_has_rating(self, instructor: Instructor, sortie_type: str, stage: str) -> bool:
        """Check if instructor has required rating."""
        ratings = instructor.ratings or []
        
        # Map sortie types to required ratings
        rating_map = {
            "CIRCUITS": ["CIRCUITS"],
            "NAV": ["NAV"],
            "INSTRUMENT": ["INSTRUMENT"],
            "SOLO": ["SOLO"],
            "CHK_PREP": ["CHECK_PILOT"],
            "MULTI_ENGINE": ["MULTI_ENGINE"],
        }
        
        required = rating_map.get(sortie_type, [])
        return any(r in ratings for r in required)
    
    def _get_aircraft_for_stage(self, aircraft_list: List[Aircraft], stage: str) -> List[Aircraft]:
        """Filter aircraft suitable for student stage."""
        stage_aircraft_map = {
            "PPL": ["C172", "PA28"],
            "CPL": ["C172", "PA28", "BE76"],
            "IR": ["C172", "PA28"],
            "ME": ["BE76"],
        }
        
        allowed_types = stage_aircraft_map.get(stage, ["C172"])
        return [ac for ac in aircraft_list if ac.type in allowed_types]
    
    async def _get_existing_sorties(self, target_date: date) -> List[Sortie]:
        """Get existing sorties for a date."""
        result = await self.db.execute(
            select(Sortie).where(Sortie.date == target_date)
        )
        return result.scalars().all()
    
    def _is_resource_available(
        self,
        existing_sorties: List[Sortie],
        slot_id: str,
        resource_id: str,
        instructor_id: str,
        student_id: str
    ) -> bool:
        """Check if resources are not double-booked."""
        for sortie in existing_sorties:
            if sortie.slot_id == slot_id:
                if (sortie.resource_id == resource_id or
                    sortie.instructor_id == instructor_id or
                    sortie.student_id == student_id):
                    return False
        return True
    
    def _determine_sortie_type(self, student: Student) -> str:
        """Determine appropriate sortie type for student."""
        # Simple logic - can be enhanced
        if student.stage == "PPL":
            if student.solo_eligible:
                return "SOLO"
            return "CIRCUITS"
        elif student.stage == "CPL":
            return "NAV"
        elif student.stage == "IR":
            return "INSTRUMENT"
        elif student.stage == "ME":
            return "MULTI_ENGINE"
        return "CIRCUITS"
    
    async def _assign_sortie(
        self,
        target_date: date,
        slot: TimeSlot,
        student: Student,
        instructors: List[Instructor],
        aircraft: List[Aircraft],
        existing_sorties: List[Sortie]
    ) -> Optional[SortieAssignment]:
        """Try to assign a sortie for a student in a slot."""
        day = self._get_day_name(target_date)
        
        # Check student availability
        if not self._is_student_available(student, day, slot.id):
            return None
        
        # Determine sortie type
        sortie_type = self._determine_sortie_type(student)
        
        # Find suitable instructor
        suitable_instructors = [
            i for i in instructors
            if (self._is_instructor_available(i, day, slot.id) and
                self._instructor_has_rating(i, sortie_type, student.stage))
        ]
        
        if not suitable_instructors:
            return None
        
        # Find suitable aircraft
        suitable_aircraft = self._get_aircraft_for_stage(aircraft, student.stage)
        
        if not suitable_aircraft:
            return None
        
        # Try combinations
        for instructor in suitable_instructors:
            for ac in suitable_aircraft:
                if self._is_resource_available(
                    existing_sorties, slot.id, ac.id, instructor.id, student.id
                ):
                    return SortieAssignment(
                        slot_id=slot.id,
                        start=slot.start_time,
                        end=slot.end_time,
                        activity="FLIGHT",
                        student_id=student.id,
                        instructor_id=instructor.id,
                        resource_id=ac.id,
                        sortie_type=sortie_type,
                        dispatch_decision="PENDING",
                        reasons=[],
                        citations=[]
                    )
        
        return None
    
    async def generate_roster(
        self,
        week_start: date,
        base_icao: str
    ) -> RosterOutput:
        """
        Generate a 7-day roster.
        
        Args:
            week_start: Start date of the week
            base_icao: ICAO code of the base airport
            
        Returns:
            RosterOutput with assignments and unassigned list
        """
        # Load resources
        students = await self._get_active_students()
        instructors = await self._get_available_instructors()
        aircraft = await self._get_available_aircraft()
        simulators = await self._get_available_simulators()
        slots = await self._get_time_slots()
        
        # Sort students by priority (highest first)
        students = sorted(students, key=lambda s: -s.priority)
        
        # Generate roster for each day
        roster_days = []
        unassigned = []
        
        for day_offset in range(7):
            current_date = week_start + timedelta(days=day_offset)
            day_name = self._get_day_name(current_date)
            
            # Get existing sorties for this date
            existing_sorties = await self._get_existing_sorties(current_date)
            
            day_roster = DayRoster(date=current_date)
            assigned_students_today = set()
            
            for slot in slots:
                for student in students:
                    if student.id in assigned_students_today:
                        continue
                    
                    assignment = await self._assign_sortie(
                        current_date,
                        slot,
                        student,
                        instructors,
                        aircraft,
                        existing_sorties
                    )
                    
                    if assignment:
                        day_roster.slots.append(assignment)
                        assigned_students_today.add(student.id)
                        
                        # Create Sortie record
                        sortie = Sortie(
                            id=f"S-{current_date.isoformat()}-{slot.id}-{student.id}",
                            date=current_date,
                            slot_id=slot.id,
                            activity=assignment.activity,
                            sortie_type=assignment.sortie_type,
                            student_id=student.id,
                            instructor_id=assignment.instructor_id,
                            resource_id=assignment.resource_id,
                            dispatch_decision="PENDING"
                        )
                        self.db.add(sortie)
                        existing_sorties.append(sortie)
                        break
            
            roster_days.append(day_roster)
        
        # Identify unassigned students
        all_assigned = set()
        for day in roster_days:
            for slot in day.slots:
                all_assigned.add(slot.student_id)
        
        for student in students:
            if student.id not in all_assigned:
                unassigned.append(UnassignedEntry(
                    entity="student",
                    id=student.id,
                    reason="No suitable slot available"
                ))
        
        await self.db.commit()
        
        return RosterOutput(
            week_start=week_start,
            base_icao=base_icao,
            roster=roster_days,
            unassigned=unassigned
        )
    
    async def get_sorties_for_date(self, target_date: date) -> List[Sortie]:
        """Get all sorties for a specific date."""
        result = await self.db.execute(
            select(Sortie)
            .where(Sortie.date == target_date)
            .order_by(Sortie.slot_id)
        )
        return result.scalars().all()
