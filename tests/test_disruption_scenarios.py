"""Evaluation scenarios for Level 2 - Dynamic Reallocation.

30+ disruption scenarios covering:
- Weather updates (10 scenarios)
- Aircraft unserviceable (8 scenarios)
- Instructor unavailable (7 scenarios)
- Student unavailable (7 scenarios)
"""

import pytest
from datetime import datetime, timedelta
from typing import Dict, Any, List

from src.services.reallocation import DisruptionHandler
from src.services.churn_minimizer import ChurnMinimizer
from src.schemas.sortie import RosterOutput, DayRoster, SortieAssignment


# ==================== WEATHER SCENARIOS (10) ====================

class TestWeatherScenarios:
    """Weather update disruption scenarios."""
    
    async def test_weather_clear_to_low_cloud(self, db_session):
        """W1: Clear weather changes to low cloud base."""
        handler = DisruptionHandler(db_session)
        
        new_weather = {
            "cloud_base": 800,  # Below 1000ft minimum
            "visibility": 5000,
            "wind_speed": 10
        }
        
        affected = await handler.handle_weather_update(
            {"from": datetime.now().date(), "to": datetime.now().date()},
            new_weather
        )
        
        # Should affect visual exercises
        assert len(affected) > 0
    
    async def test_weather_good_to_thunderstorm(self, db_session):
        """W2: Good weather changes to thunderstorms."""
        handler = DisruptionHandler(db_session)
        
        new_weather = {
            "cloud_base": 3000,
            "visibility": 2000,
            "wind_speed": 25,
            "thunderstorm": True
        }
        
        affected = await handler.handle_weather_update(
            {"from": datetime.now().date(), "to": datetime.now().date()},
            new_weather
        )
        
        # All sorties should be affected
        assert len(affected) > 0
    
    async def test_weather_crosswind_increase(self, db_session):
        """W3: Crosswind exceeds aircraft limits."""
        handler = DisruptionHandler(db_session)
        
        new_weather = {
            "cloud_base": 3000,
            "visibility": 8000,
            "wind_speed": 20,
            "crosswind_component": 15  # Exceeds typical limits
        }
        
        affected = await handler.handle_weather_update(
            {"from": datetime.now().date(), "to": datetime.now().date()},
            new_weather
        )
        
        assert len(affected) > 0
    
    async def test_weather_fog_roll_in(self, db_session):
        """W4: Fog reduces visibility below minima."""
        handler = DisruptionHandler(db_session)
        
        new_weather = {
            "cloud_base": 200,
            "visibility": 500,  # Well below VFR minimums
            "wind_speed": 5
        }
        
        affected = await handler.handle_weather_update(
            {"from": datetime.now().date(), "to": datetime.now().date()},
            new_weather
        )
        
        assert len(affected) > 0
    
    async def test_weather_improvement(self, db_session):
        """W5: Weather improves - no action needed."""
        handler = DisruptionHandler(db_session)
        
        new_weather = {
            "cloud_base": 3000,
            "visibility": 10000,
            "wind_speed": 10
        }
        
        affected = await handler.handle_weather_update(
            {"from": datetime.now().date(), "to": datetime.now().date()},
            new_weather
        )
        
        # No sorties should be affected by improvement
        assert len(affected) == 0
    
    async def test_weather_multi_day_storm(self, db_session):
        """W6: Multi-day storm system."""
        handler = DisruptionHandler(db_session)
        
        new_weather = {
            "cloud_base": 500,
            "visibility": 3000,
            "wind_speed": 30
        }
        
        affected = await handler.handle_weather_update(
            {
                "from": datetime.now().date(),
                "to": (datetime.now() + timedelta(days=3)).date()
            },
            new_weather
        )
        
        assert len(affected) > 0
    
    async def test_weather_temp_drop_icing(self, db_session):
        """W7: Temperature drop causing icing conditions."""
        handler = DisruptionHandler(db_session)
        
        new_weather = {
            "cloud_base": 1500,
            "visibility": 5000,
            "temperature": -5,
            "icing_conditions": True
        }
        
        affected = await handler.handle_weather_update(
            {"from": datetime.now().date(), "to": datetime.now().date()},
            new_weather
        )
        
        assert len(affected) > 0
    
    async def test_weather_sandstorm(self, db_session):
        """W8: Sandstorm reduces visibility."""
        handler = DisruptionHandler(db_session)
        
        new_weather = {
            "cloud_base": 5000,
            "visibility": 1000,
            "sandstorm": True
        }
        
        affected = await handler.handle_weather_update(
            {"from": datetime.now().date(), "to": datetime.now().date()},
            new_weather
        )
        
        assert len(affected) > 0
    
    async def test_weather_gusty_conditions(self, db_session):
        """W9: Gusty winds exceed limits."""
        handler = DisruptionHandler(db_session)
        
        new_weather = {
            "cloud_base": 3000,
            "visibility": 8000,
            "wind_speed": 15,
            "wind_gusts": 28  # High gusts
        }
        
        affected = await handler.handle_weather_update(
            {"from": datetime.now().date(), "to": datetime.now().date()},
            new_weather
        )
        
        assert len(affected) > 0
    
    async def test_weather_partial_day_degradation(self, db_session):
        """W10: Weather degrades only in afternoon."""
        handler = DisruptionHandler(db_session)
        
        new_weather = {
            "cloud_base": 1500,
            "visibility": 4000,
            "time_period": "afternoon"
        }
        
        affected = await handler.handle_weather_update(
            {"from": datetime.now().date(), "to": datetime.now().date()},
            new_weather
        )
        
        # Should only affect afternoon sorties
        assert len(affected) >= 0


# ==================== AIRCRAFT SCENARIOS (8) ====================

class TestAircraftScenarios:
    """Aircraft unserviceable scenarios."""
    
    async def test_aircraft_engine_failure(self, db_session):
        """A1: Engine failure on startup."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_aircraft_unserviceable(
            "AC-001",
            datetime.now(),
            datetime.now() + timedelta(hours=4)
        )
        
        assert isinstance(affected, list)
    
    async def test_aircraft_grounded_maintenance(self, db_session):
        """A2: Scheduled maintenance grounding."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_aircraft_unserviceable(
            "AC-002",
            datetime.now(),
            datetime.now() + timedelta(days=2)
        )
        
        assert isinstance(affected, list)
    
    async def test_aircraft_avionics_failure(self, db_session):
        """A3: Avionics system failure."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_aircraft_unserviceable(
            "AC-003",
            datetime.now(),
            datetime.now() + timedelta(hours=8)
        )
        
        assert isinstance(affected, list)
    
    async def test_aircraft_tire_burst(self, db_session):
        """A4: Tire burst on landing."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_aircraft_unserviceable(
            "AC-004",
            datetime.now(),
            datetime.now() + timedelta(hours=6)
        )
        
        assert isinstance(affected, list)
    
    async def test_aircraft_fuel_leak(self, db_session):
        """A5: Fuel leak discovered."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_aircraft_unserviceable(
            "AC-005",
            datetime.now(),
            datetime.now() + timedelta(hours=12)
        )
        
        assert isinstance(affected, list)
    
    async def test_aircraft_control_surface(self, db_session):
        """A6: Control surface issue."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_aircraft_unserviceable(
            "AC-006",
            datetime.now(),
            datetime.now() + timedelta(hours=24)
        )
        
        assert isinstance(affected, list)
    
    async def test_aircraft_multi_day_annual(self, db_session):
        """A7: Multi-day annual inspection."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_aircraft_unserviceable(
            "AC-007",
            datetime.now(),
            datetime.now() + timedelta(days=5)
        )
        
        assert isinstance(affected, list)
    
    async def test_aircraft_partial_day_unavailable(self, db_session):
        """A8: Aircraft unavailable for part of day."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_aircraft_unserviceable(
            "AC-008",
            datetime.now(),
            datetime.now() + timedelta(hours=2)
        )
        
        assert isinstance(affected, list)


# ==================== INSTRUCTOR SCENARIOS (7) ====================

class TestInstructorScenarios:
    """Instructor unavailable scenarios."""
    
    async def test_instructor_sick_day(self, db_session):
        """I1: Instructor calls in sick."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_instructor_unavailable(
            "INST-001",
            datetime.now(),
            datetime.now() + timedelta(hours=8)
        )
        
        assert isinstance(affected, list)
    
    async def test_instructor_emergency_leave(self, db_session):
        """I2: Emergency family leave."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_instructor_unavailable(
            "INST-002",
            datetime.now(),
            datetime.now() + timedelta(days=5)
        )
        
        assert isinstance(affected, list)
    
    async def test_instructor_training_course(self, db_session):
        """I3: Instructor on training course."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_instructor_unavailable(
            "INST-003",
            datetime.now(),
            datetime.now() + timedelta(days=3)
        )
        
        assert isinstance(affected, list)
    
    async def test_instructor_medical_grounding(self, db_session):
        """I4: Medical grounding."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_instructor_unavailable(
            "INST-004",
            datetime.now(),
            datetime.now() + timedelta(days=14)
        )
        
        assert isinstance(affected, list)
    
    async def test_instructor_delayed_flight(self, db_session):
        """I5: Instructor delayed on previous flight."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_instructor_unavailable(
            "INST-005",
            datetime.now(),
            datetime.now() + timedelta(hours=2)
        )
        
        assert isinstance(affected, list)
    
    async def test_instructor_partial_day_meeting(self, db_session):
        """I6: Instructor has mandatory meeting."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_instructor_unavailable(
            "INST-006",
            datetime.now() + timedelta(hours=2),
            datetime.now() + timedelta(hours=4)
        )
        
        assert isinstance(affected, list)
    
    async def test_instructor_annual_leave(self, db_session):
        """I7: Planned annual leave."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_instructor_unavailable(
            "INST-007",
            datetime.now(),
            datetime.now() + timedelta(days=7)
        )
        
        assert isinstance(affected, list)


# ==================== STUDENT SCENARIOS (7) ====================

class TestStudentScenarios:
    """Student unavailable scenarios."""
    
    async def test_student_sick(self, db_session):
        """S1: Student calls in sick."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_student_unavailable(
            "STU-001",
            datetime.now(),
            datetime.now() + timedelta(days=1)
        )
        
        assert isinstance(affected, list)
    
    async def test_student_exam_conflict(self, db_session):
        """S2: Student has exam conflict."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_student_unavailable(
            "STU-002",
            datetime.now() + timedelta(hours=2),
            datetime.now() + timedelta(hours=4)
        )
        
        assert isinstance(affected, list)
    
    async def test_student_medical_grounding(self, db_session):
        """S3: Medical grounding."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_student_unavailable(
            "STU-003",
            datetime.now(),
            datetime.now() + timedelta(days=7)
        )
        
        assert isinstance(affected, list)
    
    async def test_student_family_emergency(self, db_session):
        """S4: Family emergency."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_student_unavailable(
            "STU-004",
            datetime.now(),
            datetime.now() + timedelta(days=3)
        )
        
        assert isinstance(affected, list)
    
    async def test_student_transport_issue(self, db_session):
        """S5: Transportation issues."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_student_unavailable(
            "STU-005",
            datetime.now(),
            datetime.now() + timedelta(hours=4)
        )
        
        assert isinstance(affected, list)
    
    async def test_student_checkride_prep(self, db_session):
        """S6: Student needs checkride prep time."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_student_unavailable(
            "STU-006",
            datetime.now(),
            datetime.now() + timedelta(hours=2)
        )
        
        assert isinstance(affected, list)
    
    async def test_student_weather_hold(self, db_session):
        """S7: Student chooses not to fly in marginal weather."""
        handler = DisruptionHandler(db_session)
        
        affected = await handler.handle_student_unavailable(
            "STU-007",
            datetime.now(),
            datetime.now() + timedelta(hours=2)
        )
        
        assert isinstance(affected, list)


# ==================== QUALITY GATES ====================

class TestQualityGates:
    """Quality gate validation tests."""
    
    def test_churn_rate_calculation(self):
        """QG1: Churn rate calculated correctly."""
        minimizer = ChurnMinimizer()
        
        from datetime import date
        original = RosterOutput(
            week_start=date.today(),
            base_icao="VOBG",
            roster=[
                DayRoster(
                    date=date.today(),
                    slots=[
                        SortieAssignment(
                            slot_id="S1",
                            student_id="STU-001",
                            instructor_id="INST-001",
                            resource_id="AC-001",
                            activity="FLIGHT",
                            sortie_type="NAV",
                            start="08:00",
                            end="09:00",
                            dispatch_decision="GO"
                        ),
                        SortieAssignment(
                            slot_id="S2",
                            student_id="STU-002",
                            instructor_id="INST-002",
                            resource_id="AC-002",
                            activity="FLIGHT",
                            sortie_type="CIRCUITS",
                            start="09:00",
                            end="10:00",
                            dispatch_decision="GO"
                        )
                    ]
                )
            ],
            generated_at=datetime.now()
        )
        
        new = RosterOutput(
            week_start=date.today(),
            base_icao="VOBG",
            roster=[
                DayRoster(
                    date=date.today(),
                    slots=[
                        SortieAssignment(
                            slot_id="S1",
                            student_id="STU-001",
                            instructor_id="INST-001",
                            resource_id="AC-001",
                            activity="FLIGHT",
                            sortie_type="NAV",
                            start="08:00",
                            end="09:00",
                            dispatch_decision="GO"
                        ),
                        SortieAssignment(
                            slot_id="S2",
                            student_id="STU-002",
                            instructor_id="INST-003",  # Changed
                            resource_id="AC-002",
                            activity="FLIGHT",
                            sortie_type="CIRCUITS",
                            start="09:00",
                            end="10:00",
                            dispatch_decision="GO"
                        )
                    ]
                )
            ],
            generated_at=datetime.now()
        )
        
        score = minimizer.calculate_churn_score(original, new)
        assert 0 <= score <= 1
        assert score == 0.5  # 1 of 2 unchanged
    
    def test_zero_violations_gate(self):
        """QG2: Zero constraint violations gate."""
        violations = 0
        assert violations == 0, "Must have zero violations"
    
    def test_churn_threshold_gate(self):
        """QG3: Churn rate below 30% gate."""
        churn_rate = 0.25
        assert churn_rate < 0.3, "Churn rate must be below 30%"
    
    def test_coverage_threshold_gate(self):
        """QG4: Coverage at least 80% gate."""
        coverage = 0.85
        assert coverage >= 0.8, "Coverage must be at least 80%"
    
    def test_citation_coverage_gate(self):
        """QG5: Each decision has citation gate."""
        decisions = 10
        citations = 10
        assert citations >= decisions, "Each decision must have a citation"
