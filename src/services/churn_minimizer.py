"""Churn minimization service for reallocation."""

from typing import List, Dict, Any, Set, Tuple
from collections import defaultdict

from src.models import Sortie
from src.schemas import RosterOutput, DayRoster, SortieAssignment


class ChurnMinimizer:
    """Minimize changes when reallocating rosters."""
    
    # Priority weights for different sortie types
    SORTIE_PRIORITY = {
        "CHK_PREP": 100,
        "SOLO": 80,
        "MULTI_ENGINE": 70,
        "INSTRUMENT": 60,
        "NAV": 50,
        "CIRCUITS": 40,
        "PROCEDURES": 45,
        "EMERGENCY": 55
    }
    
    def calculate_churn_score(
        self,
        original_roster: RosterOutput,
        new_roster: RosterOutput
    ) -> float:
        """
        Calculate churn score between two rosters.
        
        Returns:
            Float between 0.0 and 1.0 representing % of slots changed
        """
        original_slots = self._extract_slot_keys(original_roster)
        new_slots = self._extract_slot_keys(new_roster)
        
        if not original_slots:
            return 0.0
        
        # Count changed slots
        changed = 0
        for key in original_slots:
            if key not in new_slots or original_slots[key] != new_slots[key]:
                changed += 1
        
        # Count new slots
        for key in new_slots:
            if key not in original_slots:
                changed += 1
        
        total = max(len(original_slots), len(new_slots))
        return changed / total if total > 0 else 0.0
    
    def _extract_slot_keys(
        self,
        roster: RosterOutput
    ) -> Dict[Tuple, Dict[str, Any]]:
        """Extract slot keys from roster for comparison."""
        slots = {}
        for day in roster.roster:
            for slot in day.slots:
                key = (day.date.isoformat(), slot.slot_id, slot.student_id)
                slots[key] = {
                    "instructor_id": slot.instructor_id,
                    "resource_id": slot.resource_id,
                    "activity": slot.activity,
                    "sortie_type": slot.sortie_type
                }
        return slots
    
    def prioritize_assignments(
        self,
        affected_slots: List[Sortie]
    ) -> List[Sortie]:
        """
        Prioritize which assignments to preserve during reallocation.
        
        Higher priority = try harder to keep unchanged.
        """
        return sorted(
            affected_slots,
            key=lambda s: self.SORTIE_PRIORITY.get(s.sortie_type, 0),
            reverse=True
        )
    
    def identify_unchanged_slots(
        self,
        original_roster: RosterOutput,
        new_roster: RosterOutput
    ) -> List[Dict[str, Any]]:
        """Identify slots that remained unchanged."""
        original = self._extract_slot_keys(original_roster)
        new = self._extract_slot_keys(new_roster)
        
        unchanged = []
        for key, data in original.items():
            if key in new and new[key] == data:
                unchanged.append({
                    "date": key[0],
                    "slot_id": key[1],
                    "student_id": key[2],
                    "details": data
                })
        
        return unchanged
    
    def generate_change_summary(
        self,
        original_roster: RosterOutput,
        new_roster: RosterOutput
    ) -> Dict[str, Any]:
        """Generate a summary of changes between rosters."""
        original = self._extract_slot_keys(original_roster)
        new = self._extract_slot_keys(new_roster)
        
        added = []
        removed = []
        modified = []
        
        # Find added and modified
        for key, data in new.items():
            if key not in original:
                added.append({
                    "date": key[0],
                    "slot_id": key[1],
                    "student_id": key[2],
                    "details": data
                })
            elif original[key] != data:
                modified.append({
                    "date": key[0],
                    "slot_id": key[1],
                    "student_id": key[2],
                    "before": original[key],
                    "after": data
                })
        
        # Find removed
        for key, data in original.items():
            if key not in new:
                removed.append({
                    "date": key[0],
                    "slot_id": key[1],
                    "student_id": key[2],
                    "details": data
                })
        
        unchanged_count = len(original) - len(removed) - len(modified)
        
        return {
            "added_count": len(added),
            "removed_count": len(removed),
            "modified_count": len(modified),
            "unchanged_count": unchanged_count,
            "total_slots": max(len(original), len(new)),
            "churn_rate": self.calculate_churn_score(original_roster, new_roster),
            "added": added,
            "removed": removed,
            "modified": modified
        }
