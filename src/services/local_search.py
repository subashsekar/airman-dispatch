"""Local search optimization using simulated annealing."""

import random
import math
from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass
from datetime import datetime

from src.schemas.roster import RosterSlot, RosterOutput
from src.services.weighted_scheduler import WeightedScheduler, ObjectiveWeights


@dataclass
class AnnealingConfig:
    """Configuration for simulated annealing."""
    initial_temp: float = 100.0
    cooling_rate: float = 0.95
    min_temp: float = 0.01
    max_iterations: int = 1000


class LocalSearchScheduler:
    """Local search scheduler with simulated annealing."""
    
    def __init__(self, weighted_scheduler: WeightedScheduler):
        self.scheduler = weighted_scheduler
        self.config = AnnealingConfig()
    
    async def optimize_with_simulated_annealing(
        self,
        initial_roster: RosterOutput,
        score_function: Callable[[List[RosterSlot]], float],
        constraints: Optional[List[Callable[[List[RosterSlot]], bool]]] = None
    ) -> RosterOutput:
        """
        Optimize roster using simulated annealing.
        
        Args:
            initial_roster: Starting roster
            score_function: Function to maximize
            constraints: List of constraint functions
            
        Returns:
            Optimized roster
        """
        current_slots = initial_roster.slots.copy()
        current_score = score_function(current_slots)
        
        best_slots = current_slots.copy()
        best_score = current_score
        
        temp = self.config.initial_temp
        iteration = 0
        
        while temp > self.config.min_temp and iteration < self.config.max_iterations:
            iteration += 1
            
            # Generate neighbor
            neighbor_slots = self._generate_neighbor(current_slots)
            
            # Check constraints
            if constraints and not all(c(neighbor_slots) for c in constraints):
                continue
            
            # Calculate neighbor score
            neighbor_score = score_function(neighbor_slots)
            
            # Decide whether to accept
            delta = neighbor_score - current_score
            
            if delta > 0:
                # Better solution, always accept
                current_slots = neighbor_slots
                current_score = neighbor_score
                
                if current_score > best_score:
                    best_slots = current_slots.copy()
                    best_score = current_score
            else:
                # Worse solution, accept with probability
                if random.random() < math.exp(delta / temp):
                    current_slots = neighbor_slots
                    current_score = neighbor_score
            
            # Cool down
            temp *= self.config.cooling_rate
        
        return RosterOutput(
            slots=best_slots,
            generated_at=datetime.utcnow(),
            coverage_percentage=initial_roster.coverage_percentage,
            metrics={
                **(initial_roster.metrics or {}),
                "optimization_iterations": iteration,
                "final_temperature": temp,
                "best_score": best_score
            }
        )
    
    def _generate_neighbor(self, slots: List[RosterSlot]) -> List[RosterSlot]:
        """Generate a neighboring solution."""
        if len(slots) < 2:
            return slots.copy()
        
        neighbor = slots.copy()
        
        # Choose random operation
        operation = random.choice(["swap", "reassign_instructor", "reassign_aircraft"])
        
        if operation == "swap" and len(slots) >= 2:
            # Swap two random slots
            i, j = random.sample(range(len(slots)), 2)
            neighbor[i], neighbor[j] = neighbor[j], neighbor[i]
            
        elif operation == "reassign_instructor":
            # Change instructor for random slot
            idx = random.randint(0, len(slots) - 1)
            # This would need access to available instructors
            # For now, just swap with another slot's instructor
            other_idx = random.randint(0, len(slots) - 1)
            if other_idx != idx:
                slot = neighbor[idx]
                other_slot = neighbor[other_idx]
                neighbor[idx] = RosterSlot(
                    student_id=slot.student_id,
                    instructor_id=other_slot.instructor_id,
                    aircraft_id=slot.aircraft_id,
                    exercise=slot.exercise,
                    start_time=slot.start_time,
                    end_time=slot.end_time,
                    go_no_go=slot.go_no_go
                )
                
        elif operation == "reassign_aircraft":
            # Change aircraft for random slot
            idx = random.randint(0, len(slots) - 1)
            other_idx = random.randint(0, len(slots) - 1)
            if other_idx != idx:
                slot = neighbor[idx]
                other_slot = neighbor[other_idx]
                neighbor[idx] = RosterSlot(
                    student_id=slot.student_id,
                    instructor_id=slot.instructor_id,
                    aircraft_id=other_slot.aircraft_id,
                    exercise=slot.exercise,
                    start_time=slot.start_time,
                    end_time=slot.end_time,
                    go_no_go=slot.go_no_go
                )
        
        return neighbor
    
    async def optimize_for_reallocation(
        self,
        current_roster: RosterOutput,
        affected_slots: List[str],
        data: Any,
        previous_roster: Optional[RosterOutput] = None
    ) -> RosterOutput:
        """
        Optimize specifically for reallocation scenarios.
        
        Focuses on:
        1. Minimizing changes to unaffected slots
        2. Finding valid reassignments for affected slots
        3. Maintaining constraint satisfaction
        """
        # Create score function that prioritizes churn minimization
        def score_function(slots: List[RosterSlot]) -> float:
            score = 0.0
            
            # Churn score (higher is better - less change)
            if previous_roster:
                unchanged = sum(
                    1 for s in slots
                    if s.student_id not in affected_slots and
                    any(
                        ps.student_id == s.student_id and
                        ps.start_time == s.start_time and
                        ps.instructor_id == s.instructor_id and
                        ps.aircraft_id == s.aircraft_id
                        for ps in previous_roster.slots
                    )
                )
                score += unchanged * 2.0
            
            # Valid assignment score
            for slot in slots:
                if slot.student_id in affected_slots:
                    # Check if this is a valid reassignment
                    # (would need access to constraints)
                    score += 1.0
            
            return score
        
        return await self.optimize_with_simulated_annealing(
            current_roster,
            score_function
        )
