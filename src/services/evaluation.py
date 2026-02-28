"""Evaluation service for testing scenarios."""

import yaml
import uuid
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.config import get_settings
from src.models import Sortie, Student
from src.schemas import EvalReport, ScenarioResult, RosterRequest
from src.services.scheduler import Scheduler
from src.services.dispatch import DispatchService
from src.services.weather import WeatherService
from src.services.rag_engine import RAGEngine

settings = get_settings()


class EvalService:
    """Service for running evaluation scenarios."""
    
    def __init__(
        self,
        db: AsyncSession,
        scheduler: Scheduler,
        dispatch: DispatchService,
        weather: WeatherService,
        rag: RAGEngine
    ):
        self.db = db
        self.scheduler = scheduler
        self.dispatch = dispatch
        self.weather = weather
        self.rag = rag
        self.scenarios_path = Path(settings.scenarios_path)
    
    def _load_scenario(self, scenario_id: str) -> Optional[Dict[str, Any]]:
        """Load a scenario definition from YAML file."""
        scenario_file = self.scenarios_path / f"{scenario_id}.yml"
        if not scenario_file.exists():
            return None
        
        with open(scenario_file, "r") as f:
            return yaml.safe_load(f)
    
    def _list_scenarios(self) -> List[str]:
        """List all available scenario files."""
        if not self.scenarios_path.exists():
            return []
        
        scenarios = []
        for file in self.scenarios_path.glob("*.yml"):
            scenarios.append(file.stem)
        return scenarios
    
    async def _count_hard_violations(self, sorties: List[Sortie]) -> int:
        """Count hard constraint violations in sorties."""
        violations = 0
        
        # Check for double-bookings
        bookings = {}  # (date, slot_id) -> list of (student, instructor, resource)
        
        for sortie in sorties:
            key = (sortie.date, sortie.slot_id)
            if key not in bookings:
                bookings[key] = []
            
            # Check for conflicts
            for existing in bookings[key]:
                if (existing["student"] == sortie.student_id or
                    existing["instructor"] == sortie.instructor_id or
                    existing["resource"] == sortie.resource_id):
                    violations += 1
            
            bookings[key].append({
                "student": sortie.student_id,
                "instructor": sortie.instructor_id,
                "resource": sortie.resource_id
            })
        
        # Check solo eligibility
        for sortie in sorties:
            if sortie.sortie_type == "SOLO":
                result = await self.db.execute(
                    select(Student).where(Student.id == sortie.student_id)
                )
                student = result.scalar_one_or_none()
                if student and not student.solo_eligible:
                    violations += 1
        
        return violations
    
    async def _check_citation_coverage(self, sorties: List[Sortie]) -> float:
        """Check if all decisions have citations."""
        if not sorties:
            return 1.0
        
        cited = sum(
            1 for s in sorties 
            if s.citations and len(s.citations) > 0
        )
        return cited / len(sorties)
    
    async def _compute_weather_accuracy(
        self,
        sorties: List[Sortie],
        expected_weather: Dict[str, Any]
    ) -> float:
        """Compute weather decision accuracy."""
        if not sorties:
            return 1.0
        
        correct = 0
        for sortie in sorties:
            # Check if decision matches expected based on weather
            ceiling = expected_weather.get("ceiling", 3000)
            
            if ceiling < 1500:  # Below minima
                if sortie.dispatch_decision in ["NO_GO", "NEEDS_REVIEW"]:
                    correct += 1
                elif sortie.activity == "SIM":
                    correct += 1  # Converted to SIM
            else:  # Above minima
                if sortie.dispatch_decision == "GO":
                    correct += 1
        
        return correct / len(sorties) if sorties else 1.0
    
    async def run_scenario(self, scenario_id: str) -> ScenarioResult:
        """Run a single evaluation scenario."""
        scenario = self._load_scenario(scenario_id)
        
        if not scenario:
            return ScenarioResult(
                scenario_id=scenario_id,
                scenario_name="Unknown",
                hard_violations=0,
                coverage_rate=0.0,
                go_rate=0.0,
                no_go_rate=0.0,
                sim_conversion_rate=0.0,
                citation_coverage=0.0,
                weather_accuracy=0.0,
                passed=False,
                details={"error": "Scenario not found"}
            )
        
        # Generate roster
        week_start = date.today() + timedelta(days=1)
        base_icao = scenario.get("base_icao", "VOBG")
        
        roster = await self.scheduler.generate_roster(
            week_start=week_start,
            base_icao=base_icao
        )
        
        # Apply weather from scenario
        weather_state = scenario.get("weather_state", {})
        base_weather = weather_state.get(base_icao, {})
        
        # Get all sorties
        all_sorties = []
        for day in roster.roster:
            day_sorties = await self.scheduler.get_sorties_for_date(day.date)
            all_sorties.extend(day_sorties)
        
        # Make dispatch decisions
        from src.schemas import WeatherData
        mock_weather = WeatherData(
            ceiling=base_weather.get("ceiling", 3000),
            visibility=base_weather.get("visibility", 10.0),
            wind_speed=base_weather.get("wind_speed", 5),
        )
        
        for sortie in all_sorties:
            decision = await self.dispatch.decide_dispatch(sortie, mock_weather)
            await self.dispatch.update_sortie_decision(sortie.id, decision, mock_weather)
        
        # Refresh sorties with decisions
        all_sorties = []
        for day in roster.roster:
            day_sorties = await self.scheduler.get_sorties_for_date(day.date)
            all_sorties.extend(day_sorties)
        
        # Compute metrics
        hard_violations = await self._count_hard_violations(all_sorties)
        
        total_sorties = len(all_sorties)
        go_count = sum(1 for s in all_sorties if s.dispatch_decision == "GO")
        no_go_count = sum(1 for s in all_sorties if s.dispatch_decision == "NO_GO")
        sim_count = sum(1 for s in all_sorties if s.activity == "SIM")
        
        coverage_rate = total_sorties / max(len(roster.roster) * 6, 1)  # Approximate
        go_rate = go_count / total_sorties if total_sorties > 0 else 0.0
        no_go_rate = no_go_count / total_sorties if total_sorties > 0 else 0.0
        sim_conversion_rate = sim_count / no_go_count if no_go_count > 0 else 0.0
        citation_coverage = await self._check_citation_coverage(all_sorties)
        weather_accuracy = await self._compute_weather_accuracy(all_sorties, base_weather)
        
        # Check expected outcomes
        expected = scenario.get("expected_outcomes", {})
        passed = hard_violations == 0
        
        if "coverage_rate" in expected:
            min_coverage = float(expected["coverage_rate"].replace(">=", "").replace(">", ""))
            passed = passed and coverage_rate >= min_coverage
        
        return ScenarioResult(
            scenario_id=scenario_id,
            scenario_name=scenario.get("name", scenario_id),
            hard_violations=hard_violations,
            coverage_rate=coverage_rate,
            go_rate=go_rate,
            no_go_rate=no_go_rate,
            sim_conversion_rate=sim_conversion_rate,
            citation_coverage=citation_coverage,
            weather_accuracy=weather_accuracy,
            passed=passed,
            details={
                "total_sorties": total_sorties,
                "go_count": go_count,
                "no_go_count": no_go_count,
                "sim_count": sim_count
            }
        )
    
    async def run_all_scenarios(self, scenario_ids: Optional[List[str]] = None) -> EvalReport:
        """Run all or specified evaluation scenarios."""
        run_id = str(uuid.uuid4())[:8]
        run_at = datetime.utcnow()
        
        if scenario_ids is None:
            scenario_ids = self._list_scenarios()
        
        if not scenario_ids:
            return EvalReport(
                run_id=run_id,
                run_at=run_at,
                total_scenarios=0,
                passed_scenarios=0,
                failed_scenarios=0,
                overall_metrics={},
                scenario_results=[],
                summary="No scenarios found"
            )
        
        results = []
        for scenario_id in scenario_ids:
            result = await self.run_scenario(scenario_id)
            results.append(result)
        
        passed = sum(1 for r in results if r.passed)
        failed = len(results) - passed
        
        # Compute overall metrics
        overall = {
            "avg_coverage": sum(r.coverage_rate for r in results) / len(results),
            "avg_citation_coverage": sum(r.citation_coverage for r in results) / len(results),
            "avg_weather_accuracy": sum(r.weather_accuracy for r in results) / len(results),
            "total_hard_violations": sum(r.hard_violations for r in results),
            "pass_rate": passed / len(results) if results else 0.0
        }
        
        summary = f"Passed {passed}/{len(results)} scenarios. "
        if overall["total_hard_violations"] > 0:
            summary += f"Found {overall['total_hard_violations']} hard constraint violations. "
        summary += f"Average coverage: {overall['avg_coverage']:.1%}"
        
        return EvalReport(
            run_id=run_id,
            run_at=run_at,
            total_scenarios=len(results),
            passed_scenarios=passed,
            failed_scenarios=failed,
            overall_metrics=overall,
            scenario_results=results,
            summary=summary
        )
