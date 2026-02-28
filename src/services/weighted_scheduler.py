"""Weighted scheduler with objective function optimization."""

import random
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, date
from dataclasses import dataclass

from src.schemas.roster import RosterInput, RosterSlot, RosterOutput
from src.services.scheduler import SchedulerService


@dataclass
class ObjectiveWeights:
    """Weights for multi-objective optimization."""
    instructor_pref: float = 1.0
    student_progress: float = 1.5
    aircraft_utilization: float = 1.0
    time_preference: float = 0.5
    churn_minimization: float = 2.0


class WeightedScheduler:
    """Scheduler with weighted objective function."""
    
    def __init__(self, base_scheduler: SchedulerService):
        self.base_scheduler = base_scheduler
        self.weights = ObjectiveWeights()
    
    async def generate_weighted_roster(
        self,
        data: RosterInput,
        previous_roster: Optional[RosterOutput] = None
    ) -> RosterOutput:
        """Generate roster using weighted scoring."""
        # Generate base roster
        base_roster = await self.base_scheduler.generate_roster(data)
        
        # Apply weighted optimization
        optimized = await self._optimize_roster(
            base_roster,
            data,
            previous_roster
        )
        
        return optimized
    
    async def _optimize_roster(
        self,
        roster: RosterOutput,
        data: RosterInput,
        previous_roster: Optional[RosterOutput]
    ) -> RosterOutput:
        """Optimize roster using weighted objective function."""
        slots = roster.slots.copy()
        
        # Calculate initial score
        best_score = self._calculate_objective_score(
            slots, data, previous_roster
        )
        best_slots = slots.copy()
        
        # Local search: try swapping slots
        for _ in range(100):  # Iterations
            # Pick two random slots to swap
            if len(slots) < 2:
                break
                
            i, j = random.sample(range(len(slots)), 2)
            
            # Try swap
            slots[i], slots[j] = slots[j], slots[i]
            score = self._calculate_objective_score(slots, data, previous_roster)
            
            if score > best_score:
                best_score = score
                best_slots = slots.copy()
            else:
                # Revert swap
                slots[i], slots[j] = slots[j], slots[i]
        
        return RosterOutput(
            slots=best_slots,
            generated_at=datetime.utcnow(),
            coverage_percentage=roster.coverage_percentage,
            metrics=roster.metrics
        )
    
    def _calculate_objective_score(
        self,
        slots: List[RosterSlot],
        data: RosterInput,
        previous_roster: Optional[RosterOutput]
    ) -> float:
        """Calculate weighted objective score."""
        score = 0.0
        
        # Instructor preference score
        instructor_score = self._calculate_instructor_score(slots, data)
        score += self.weights.instructor_pref * instructor_score
        
        # Student progress score
        progress_score = self._calculate_progress_score(slots, data)
        score += self.weights.student_progress * progress_score
        
        # Aircraft utilization score
        utilization_score = self._calculate_utilization_score(slots, data)
        score += self.weights.aircraft_utilization * utilization_score
        
        # Churn minimization score
        if previous_roster:
            churn_score = self._calculate_churn_score(slots, previous_roster.slots)
            score += self.weights.churn_minimization * churn_score
        
        return score
    
    def _calculate_instructor_score(
        self,
        slots: List[RosterSlot],
        data: RosterInput
    ) -> float:
        """Score based on instructor-student matching preferences."""
        score = 0.0
        
        for slot in slots:
            # Check if instructor is qualified for exercise
            instructor = next(
                (i for i in data.instructors if i.id == slot.instructor_id),
                None
            )
            if instructor and slot.exercise in instructor.qualified_exercises:
                score += 1.0
        
        return score / max(len(slots), 1)
    
    def _calculate_progress_score(
        self,
        slots: List[RosterSlot],
        data: RosterInput
    ) -> float:
        """Score based on student progression."""
        score = 0.0
        
        for slot in slots:
            student = next(
                (s for s in data.students if s.id == slot.student_id),
                None
            )
            if student:
                # Prefer exercises at student's current level
                exercise_level = self._get_exercise_level(slot.exercise)
                if exercise_level == student.level:
                    score += 1.0
                elif exercise_level == student.level + 1:
                    score += 0.5  # Slight preference for challenge
        
        return score / max(len(slots), 1)
    
    def _calculate_utilization_score(
        self,
        slots: List[RosterSlot],
        data: RosterInput
    ) -> float:
        """Score based on aircraft utilization balance."""
        if not slots:
            return 0.0
        
        # Count usage per aircraft
        usage: Dict[str, int] = {}
        for slot in slots:
            usage[slot.aircraft_id] = usage.get(slot.aircraft_id, 0) + 1
        
        # Calculate balance (lower variance is better)
        if not usage:
            return 0.0
        
        values = list(usage.values())
        mean = sum(values) / len(values)
        variance = sum((x - mean) ** 2 for x in values) / len(values)
        
        # Return inverse of variance (normalized)
        return 1.0 / (1.0 + variance)
    
    def _calculate_churn_score(
        self,
        new_slots: List[RosterSlot],
        old_slots: List[RosterSlot]
    ) -> float:
        """Score based on similarity to previous roster."""
        if not old_slots:
            return 0.0
        
        # Count unchanged assignments
        unchanged = 0
        old_map = {(s.student_id, s.start_time): s for s in old_slots}
        
        for new_slot in new_slots:
            key = (new_slot.student_id, new_slot.start_time)
            if key in old_map:
                old_slot = old_map[key]
                if (old_slot.instructor_id == new_slot.instructor_id and
                    old_slot.aircraft_id == new_slot.aircraft_id and
                    old_slot.exercise == new_slot.exercise):
                    unchanged += 1
        
        return unchanged / max(len(new_slots), len(old_slots), 1)
    
    def _get_exercise_level(self, exercise: str) -> int:
        """Get difficulty level for exercise."""
        levels = {
            "CIRCUITS": 1,
            "NAV": 2,
            "INSTRUMENT": 3,
            "MULTI_ENGINE": 4,
            "SOLO": 5,
            "CHK_PREP": 5,
        }
        return levels.get(exercise, 1)
