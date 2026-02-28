"""Unit tests for Pydantic schemas."""

import pytest
from datetime import datetime
from src.schemas import (
    StudentInput, InstructorInput, AircraftInput,
    SimulatorInput, TimeSlotInput, WeatherData, DispatchDecision
)


class TestStudentInput:
    def test_valid_student(self):
        student = StudentInput(
            id="S001",
            name="John Doe",
            stage="PPL",
            priority=3,
            solo_eligible=False,
            required_sorties_week=3
        )
        assert student.id == "S001"
        assert student.stage == "PPL"
    
    def test_invalid_stage(self):
        with pytest.raises(ValueError):
            StudentInput(
                id="S001",
                name="John Doe",
                stage="INVALID"
            )
    
    def test_priority_out_of_range(self):
        with pytest.raises(ValueError):
            StudentInput(
                id="S001",
                name="John Doe",
                stage="PPL",
                priority=10
            )


class TestInstructorInput:
    def test_valid_instructor(self):
        instructor = InstructorInput(
            id="I001",
            name="Captain Smith",
            ratings=["CIRCUITS", "NAV"],
            max_duty_hours_day=8,
            sim_instructor=True
        )
        assert instructor.sim_instructor is True
        assert "CIRCUITS" in instructor.ratings


class TestAircraftInput:
    def test_valid_aircraft(self):
        aircraft = AircraftInput(
            id="AC01",
            type="C172",
            maintenance_status="available"
        )
        assert aircraft.type == "C172"
    
    def test_invalid_maintenance_status(self):
        with pytest.raises(ValueError):
            AircraftInput(
                id="AC01",
                type="C172",
                maintenance_status="invalid_status"
            )


class TestSimulatorInput:
    def test_valid_simulator(self):
        sim = SimulatorInput(
            id="SIM01",
            type="FTD_C172",
            max_sessions_day=10
        )
        assert sim.max_sessions_day == 10


class TestTimeSlotInput:
    def test_valid_time_slot(self):
        slot = TimeSlotInput(
            id="S1",
            start_time="07:00",
            end_time="09:00",
            duration_minutes=120
        )
        assert slot.duration_minutes == 120
    
    def test_invalid_time_format(self):
        with pytest.raises(ValueError):
            TimeSlotInput(
                id="S1",
                start_time="7:00",  # Missing leading zero
                end_time="09:00",
                duration_minutes=120
            )


class TestWeatherData:
    def test_valid_weather(self):
        weather = WeatherData(
            ceiling=3000,
            visibility=10.0,
            wind_speed=10,
            wind_direction=270
        )
        assert weather.ceiling == 3000
        assert weather.confidence == "medium"
    
    def test_fallback_weather(self):
        weather = WeatherData(
            confidence="unavailable",
            fallback_reason="API timeout"
        )
        assert weather.ceiling is None


class TestDispatchDecision:
    def test_go_decision(self):
        decision = DispatchDecision(
            decision="GO",
            reasons=["WX_ABOVE_MINIMA"],
            citations=["rules:weather_minima#chunk1"]
        )
        assert decision.decision == "GO"
    
    def test_invalid_decision(self):
        with pytest.raises(ValueError):
            DispatchDecision(
                decision="MAYBE"
            )
