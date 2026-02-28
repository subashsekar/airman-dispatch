"""Pydantic schemas for AIRMAN Dispatch Agent."""

from src.schemas.student import StudentInput, StudentOutput
from src.schemas.instructor import InstructorInput, InstructorOutput
from src.schemas.aircraft import AircraftInput, AircraftOutput
from src.schemas.simulator import SimulatorInput, SimulatorOutput
from src.schemas.time_slot import TimeSlotInput, TimeSlotOutput
from src.schemas.sortie import SortieAssignment, DayRoster, RosterOutput, RosterRequest, UnassignedEntry
from src.schemas.weather import WeatherData
from src.schemas.dispatch import DispatchDecision, RuleCitation
from src.schemas.ingestion import IngestionResult
from src.schemas.evaluation import EvalReport, ScenarioResult

__all__ = [
    "StudentInput",
    "StudentOutput",
    "InstructorInput",
    "InstructorOutput",
    "AircraftInput",
    "AircraftOutput",
    "SimulatorInput",
    "SimulatorOutput",
    "TimeSlotInput",
    "TimeSlotOutput",
    "SortieAssignment",
    "DayRoster",
    "RosterOutput",
    "RosterRequest",
    "UnassignedEntry",
    "WeatherData",
    "DispatchDecision",
    "RuleCitation",
    "IngestionResult",
    "EvalReport",
    "ScenarioResult",
]
