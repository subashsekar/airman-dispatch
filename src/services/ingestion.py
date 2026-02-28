"""Ingestion service for loading and validating data from bucket."""

import json
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from src.config import get_settings
from src.models import Student, Instructor, Aircraft, Simulator, TimeSlot, IngestionRun
from src.schemas import (
    StudentInput, InstructorInput, AircraftInput, 
    SimulatorInput, TimeSlotInput, IngestionResult
)

settings = get_settings()


class IngestionService:
    """Service for ingesting data from bucket files."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.bucket_path = Path(settings.bucket_path)
    
    def _calculate_file_hash(self, file_path: Path) -> str:
        """Calculate SHA256 hash of file contents."""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    
    def _load_json(self, filename: str) -> dict:
        """Load JSON file from bucket."""
        file_path = self.bucket_path / filename
        with open(file_path, "r") as f:
            return json.load(f)
    
    async def _get_last_run(self) -> Optional[IngestionRun]:
        """Get the last successful ingestion run."""
        result = await self.db.execute(
            select(IngestionRun)
            .where(IngestionRun.status == "SUCCESS")
            .order_by(IngestionRun.run_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()
    
    def _detect_changes(self, old_data: dict, new_data: dict) -> dict:
        """Detect changes between old and new data."""
        changes = {
            "added": [],
            "modified": [],
            "removed": []
        }
        
        old_ids = {item["id"] for item in old_data.get("students", [])}
        new_ids = {item["id"] for item in new_data.get("students", [])}
        
        changes["added"] = list(new_ids - old_ids)
        changes["removed"] = list(old_ids - new_ids)
        
        # Check for modifications
        old_map = {item["id"]: item for item in old_data.get("students", [])}
        new_map = {item["id"]: item for item in new_data.get("students", [])}
        
        for id in old_ids & new_ids:
            if old_map[id] != new_map[id]:
                changes["modified"].append(id)
        
        return changes
    
    async def _ingest_students(self, data: dict) -> int:
        """Ingest students from JSON data."""
        count = 0
        for student_data in data.get("students", []):
            validated = StudentInput(**student_data)
            
            # Check if student exists
            result = await self.db.execute(
                select(Student).where(Student.id == validated.id)
            )
            existing = result.scalar_one_or_none()
            
            if existing:
                # Update existing
                existing.name = validated.name
                existing.stage = validated.stage
                existing.priority = validated.priority
                existing.solo_eligible = validated.solo_eligible
                existing.required_sorties_week = validated.required_sorties_week
                existing.availability = validated.availability
            else:
                # Create new
                student = Student(
                    id=validated.id,
                    name=validated.name,
                    stage=validated.stage,
                    priority=validated.priority,
                    solo_eligible=validated.solo_eligible,
                    required_sorties_week=validated.required_sorties_week,
                    availability=validated.availability
                )
                self.db.add(student)
                count += 1
        
        return count
    
    async def _ingest_instructors(self, data: dict) -> int:
        """Ingest instructors from JSON data."""
        count = 0
        for instructor_data in data.get("instructors", []):
            validated = InstructorInput(**instructor_data)
            
            result = await self.db.execute(
                select(Instructor).where(Instructor.id == validated.id)
            )
            existing = result.scalar_one_or_none()
            
            if existing:
                existing.name = validated.name
                existing.ratings = validated.ratings
                existing.currency = validated.currency
                existing.max_duty_hours_day = validated.max_duty_hours_day
                existing.sim_instructor = validated.sim_instructor
                existing.availability = validated.availability
            else:
                instructor = Instructor(
                    id=validated.id,
                    name=validated.name,
                    ratings=validated.ratings,
                    currency=validated.currency,
                    max_duty_hours_day=validated.max_duty_hours_day,
                    sim_instructor=validated.sim_instructor,
                    availability=validated.availability
                )
                self.db.add(instructor)
                count += 1
        
        return count
    
    async def _ingest_aircraft(self, data: dict) -> int:
        """Ingest aircraft from JSON data."""
        count = 0
        for aircraft_data in data.get("aircraft", []):
            validated = AircraftInput(**aircraft_data)
            
            result = await self.db.execute(
                select(Aircraft).where(Aircraft.id == validated.id)
            )
            existing = result.scalar_one_or_none()
            
            if existing:
                existing.type = validated.type
                existing.maintenance_status = validated.maintenance_status
                existing.availability_windows = validated.availability_windows
                existing.sim_equivalent = validated.sim_equivalent
            else:
                aircraft = Aircraft(
                    id=validated.id,
                    type=validated.type,
                    maintenance_status=validated.maintenance_status,
                    availability_windows=validated.availability_windows,
                    sim_equivalent=validated.sim_equivalent
                )
                self.db.add(aircraft)
                count += 1
        
        return count
    
    async def _ingest_simulators(self, data: dict) -> int:
        """Ingest simulators from JSON data."""
        count = 0
        for simulator_data in data.get("simulators", []):
            validated = SimulatorInput(**simulator_data)
            
            result = await self.db.execute(
                select(Simulator).where(Simulator.id == validated.id)
            )
            existing = result.scalar_one_or_none()
            
            if existing:
                existing.type = validated.type
                existing.max_sessions_day = validated.max_sessions_day
                existing.availability = validated.availability
            else:
                simulator = Simulator(
                    id=validated.id,
                    type=validated.type,
                    max_sessions_day=validated.max_sessions_day,
                    availability=validated.availability
                )
                self.db.add(simulator)
                count += 1
        
        return count
    
    async def _ingest_time_slots(self, data: dict) -> int:
        """Ingest time slots from JSON data."""
        count = 0
        for slot_data in data.get("time_slots", []):
            validated = TimeSlotInput(**slot_data)
            
            result = await self.db.execute(
                select(TimeSlot).where(TimeSlot.id == validated.id)
            )
            existing = result.scalar_one_or_none()
            
            if existing:
                existing.start_time = validated.start_time
                existing.end_time = validated.end_time
                existing.duration_minutes = validated.duration_minutes
            else:
                slot = TimeSlot(
                    id=validated.id,
                    start_time=validated.start_time,
                    end_time=validated.end_time,
                    duration_minutes=validated.duration_minutes
                )
                self.db.add(slot)
                count += 1
        
        return count
    
    async def ingest_all(self) -> IngestionResult:
        """Run full ingestion from bucket."""
        import uuid
        
        run_id = str(uuid.uuid4())[:8]
        run_at = datetime.utcnow()
        
        # Calculate file hashes
        files_to_check = [
            "students.json",
            "instructors.json",
            "aircraft.json",
            "simulators.json",
            "time_slots.json"
        ]
        
        file_hashes = {}
        for filename in files_to_check:
            file_path = self.bucket_path / filename
            if file_path.exists():
                file_hashes[filename] = self._calculate_file_hash(file_path)
        
        # Check if any files changed
        last_run = await self._get_last_run()
        files_changed = []
        
        if last_run:
            for filename, hash_value in file_hashes.items():
                if last_run.file_hashes.get(filename) != hash_value:
                    files_changed.append(filename)
        else:
            files_changed = list(file_hashes.keys())
        
        # Create ingestion run record
        ingestion_run = IngestionRun(
            id=run_id,
            run_at=run_at,
            file_hashes=file_hashes,
            status="PENDING"
        )
        self.db.add(ingestion_run)
        await self.db.commit()
        
        try:
            # Load and ingest data
            records_created = 0
            records_updated = 0
            changes_detected = {}
            
            # Ingest each file type
            if "students.json" in files_changed or not last_run:
                data = self._load_json("students.json")
                if last_run:
                    old_data = {}  # Would need to store old data for comparison
                    changes_detected["students"] = {"status": "re-ingested"}
                records_created += await self._ingest_students(data)
            
            if "instructors.json" in files_changed or not last_run:
                data = self._load_json("instructors.json")
                records_created += await self._ingest_instructors(data)
            
            if "aircraft.json" in files_changed or not last_run:
                data = self._load_json("aircraft.json")
                records_created += await self._ingest_aircraft(data)
            
            if "simulators.json" in files_changed or not last_run:
                data = self._load_json("simulators.json")
                records_created += await self._ingest_simulators(data)
            
            if "time_slots.json" in files_changed or not last_run:
                data = self._load_json("time_slots.json")
                records_created += await self._ingest_time_slots(data)
            
            # Update ingestion run status
            ingestion_run.status = "SUCCESS"
            ingestion_run.changes_detected = changes_detected
            await self.db.commit()
            
            return IngestionResult(
                run_id=run_id,
                status="SUCCESS",
                run_at=run_at,
                files_processed=list(file_hashes.keys()),
                files_changed=files_changed,
                changes_detected=changes_detected,
                records_created=records_created,
                records_updated=records_updated
            )
            
        except Exception as e:
            ingestion_run.status = "FAILED"
            ingestion_run.error_message = str(e)
            await self.db.commit()
            
            return IngestionResult(
                run_id=run_id,
                status="FAILED",
                run_at=run_at,
                files_processed=list(file_hashes.keys()),
                files_changed=files_changed,
                changes_detected={},
                records_created=0,
                records_updated=0,
                error_message=str(e)
            )
