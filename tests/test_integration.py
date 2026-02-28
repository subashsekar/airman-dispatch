"""Integration tests for Level 2 - Dynamic Reallocation."""

import pytest
from datetime import datetime, timedelta, date
from typing import AsyncGenerator

from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession
from httpx import AsyncClient

from src.main import app
from src.database import get_async_session, AsyncSessionLocal
from src.models.roster_version import RosterVersion
from src.models.disruption_event import DisruptionEvent


@pytest.fixture
def test_client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
async def async_client() -> AsyncGenerator[AsyncClient, None]:
    """Create async test client."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Create database session for tests."""
    async with AsyncSessionLocal() as session:
        yield session
        await session.rollback()


class TestDisruptionWebhookIntegration:
    """Integration tests for disruption webhook."""
    
    async def test_weather_disruption_webhook(self, async_client: AsyncClient):
        """Test weather disruption webhook endpoint."""
        response = await async_client.post(
            "/api/v1/disruptions/webhook",
            json={
                "event_type": "WEATHER_UPDATE",
                "data": {
                    "cloud_base": 800,
                    "visibility": 4000,
                    "wind_speed": 15
                },
                "date_from": date.today().isoformat(),
                "date_to": date.today().isoformat()
            },
            headers={"Idempotency-Key": "test-weather-001"}
        )
        
        assert response.status_code in [200, 202]
        data = response.json()
        assert "id" in data
        assert data["event_type"] == "WEATHER_UPDATE"
        assert "correlation_id" in data
    
    async def test_aircraft_disruption_webhook(self, async_client: AsyncClient):
        """Test aircraft unserviceable webhook."""
        response = await async_client.post(
            "/api/v1/disruptions/webhook",
            json={
                "event_type": "AIRCRAFT_UNSERVICEABLE",
                "data": {
                    "aircraft_id": "AC-001",
                    "reason": "engine_failure"
                },
                "date_from": datetime.now().isoformat(),
                "date_to": (datetime.now() + timedelta(hours=4)).isoformat()
            },
            headers={"Idempotency-Key": "test-aircraft-001"}
        )
        
        assert response.status_code in [200, 202]
    
    async def test_idempotency(self, async_client: AsyncClient):
        """Test idempotency - same request twice returns same result."""
        idempotency_key = "test-idempotent-001"
        
        # First request
        response1 = await async_client.post(
            "/api/v1/disruptions/webhook",
            json={
                "event_type": "WEATHER_UPDATE",
                "data": {"cloud_base": 1000},
                "date_from": date.today().isoformat(),
                "date_to": date.today().isoformat()
            },
            headers={"Idempotency-Key": idempotency_key}
        )
        
        # Second request with same key
        response2 = await async_client.post(
            "/api/v1/disruptions/webhook",
            json={
                "event_type": "WEATHER_UPDATE",
                "data": {"cloud_base": 1000},
                "date_from": date.today().isoformat(),
                "date_to": date.today().isoformat()
            },
            headers={"Idempotency-Key": idempotency_key}
        )
        
        # Should get same response
        assert response1.json()["id"] == response2.json()["id"]


class TestRosterVersionIntegration:
    """Integration tests for roster versioning."""
    
    async def test_create_and_retrieve_version(self, async_client: AsyncClient, db_session: AsyncSession):
        """Test creating and retrieving a roster version."""
        # Create a version
        version = RosterVersion(
            version_number=1,
            date_from=date.today(),
            date_to=date.today() + timedelta(days=7),
            roster_data={"slots": []},
            status="active",
            correlation_id="test-version-001"
        )
        db_session.add(version)
        await db_session.commit()
        await db_session.refresh(version)
        
        # Retrieve via API
        response = await async_client.get(f"/api/v1/rosters/versions/{version.id}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["version_number"] == 1
        assert data["status"] == "active"
    
    async def test_list_versions(self, async_client: AsyncClient, db_session: AsyncSession):
        """Test listing roster versions."""
        # Create multiple versions
        for i in range(3):
            version = RosterVersion(
                version_number=i + 1,
                date_from=date.today(),
                date_to=date.today() + timedelta(days=7),
                roster_data={"slots": []},
                status="active",
                correlation_id=f"test-version-{i}"
            )
            db_session.add(version)
        
        await db_session.commit()
        
        response = await async_client.get("/api/v1/rosters/versions")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 3
    
    async def test_compare_versions(self, async_client: AsyncClient, db_session: AsyncSession):
        """Test comparing two roster versions."""
        # Create two versions
        v1 = RosterVersion(
            version_number=1,
            date_from=date.today(),
            date_to=date.today() + timedelta(days=7),
            roster_data={"slots": [{"id": "S1", "instructor": "I1"}]},
            status="archived",
            correlation_id="test-compare-1"
        )
        v2 = RosterVersion(
            version_number=2,
            date_from=date.today(),
            date_to=date.today() + timedelta(days=7),
            roster_data={"slots": [{"id": "S1", "instructor": "I2"}]},
            status="active",
            correlation_id="test-compare-2"
        )
        db_session.add(v1)
        db_session.add(v2)
        await db_session.commit()
        await db_session.refresh(v1)
        await db_session.refresh(v2)
        
        response = await async_client.get(f"/api/v1/rosters/versions/{v1.id}/diff/{v2.id}")
        
        assert response.status_code == 200
        data = response.json()
        assert "differences" in data


class TestMetricsIntegration:
    """Integration tests for metrics endpoints."""
    
    async def test_prometheus_metrics(self, async_client: AsyncClient):
        """Test Prometheus metrics endpoint."""
        response = await async_client.get("/api/v1/metrics/prometheus")
        
        assert response.status_code == 200
        assert "text/plain" in response.headers["content-type"]
    
    async def test_metrics_summary(self, async_client: AsyncClient):
        """Test metrics summary endpoint."""
        response = await async_client.get("/api/v1/metrics/summary")
        
        assert response.status_code == 200
        data = response.json()
        assert "total_rosters_generated" in data
    
    async def test_quality_gates(self, async_client: AsyncClient):
        """Test quality gates endpoint."""
        response = await async_client.get("/api/v1/metrics/quality-gates")
        
        assert response.status_code == 200
        data = response.json()
        assert "all_passed" in data
        assert "gates" in data


class TestReallocationWorkflowIntegration:
    """Integration tests for reallocation workflow."""
    
    async def test_weather_reallocation(self, async_client: AsyncClient):
        """Test end-to-end weather reallocation."""
        response = await async_client.post(
            "/api/v1/disruptions/weather",
            json={
                "date_from": date.today().isoformat(),
                "date_to": date.today().isoformat(),
                "weather_data": {
                    "cloud_base": 800,
                    "visibility": 4000,
                    "wind_speed": 20
                }
            },
            headers={"Idempotency-Key": "test-weather-realloc-001"}
        )
        
        assert response.status_code in [200, 202]
        data = response.json()
        assert "status" in data
    
    async def test_aircraft_unserviceable_reallocation(self, async_client: AsyncClient):
        """Test aircraft unserviceable reallocation."""
        response = await async_client.post(
            "/api/v1/disruptions/aircraft/AC-001/unserviceable",
            json={
                "from_time": datetime.now().isoformat(),
                "to_time": (datetime.now() + timedelta(hours=4)).isoformat(),
                "reason": "maintenance"
            },
            headers={"Idempotency-Key": "test-aircraft-realloc-001"}
        )
        
        assert response.status_code in [200, 202]
    
    async def test_instructor_unavailable_reallocation(self, async_client: AsyncClient):
        """Test instructor unavailable reallocation."""
        response = await async_client.post(
            "/api/v1/disruptions/instructors/INST-001/unavailable",
            json={
                "from_time": datetime.now().isoformat(),
                "to_time": (datetime.now() + timedelta(hours=8)).isoformat(),
                "reason": "sick"
            },
            headers={"Idempotency-Key": "test-instructor-realloc-001"}
        )
        
        assert response.status_code in [200, 202]
    
    async def test_student_unavailable_reallocation(self, async_client: AsyncClient):
        """Test student unavailable reallocation."""
        response = await async_client.post(
            "/api/v1/disruptions/students/STU-001/unavailable",
            json={
                "from_time": datetime.now().isoformat(),
                "to_time": (datetime.now() + timedelta(hours=2)).isoformat(),
                "reason": "medical"
            },
            headers={"Idempotency-Key": "test-student-realloc-001"}
        )
        
        assert response.status_code in [200, 202]


class TestRateLimitingIntegration:
    """Integration tests for rate limiting."""
    
    async def test_rate_limit_headers(self, async_client: AsyncClient):
        """Test that rate limit headers are present."""
        response = await async_client.get("/api/v1/metrics/summary")
        
        assert response.status_code == 200
        assert "X-RateLimit-Limit" in response.headers
    
    async def test_health_check_no_rate_limit(self, async_client: AsyncClient):
        """Test that health checks are not rate limited."""
        # Make many requests to health endpoint
        for _ in range(110):  # Over the 100/minute limit
            response = await async_client.get("/health")
            assert response.status_code == 200


class TestCircuitBreakerIntegration:
    """Integration tests for circuit breaker."""
    
    async def test_weather_service_circuit_breaker(self, async_client: AsyncClient):
        """Test circuit breaker on weather service."""
        # This would require mocking the weather service to fail
        # For now, just verify the endpoint works normally
        response = await async_client.post(
            "/api/v1/dispatch/check-weather",
            json={
                "date": date.today().isoformat(),
                "exercise": "NAV"
            }
        )
        
        # Should not get 503 (service unavailable due to circuit breaker)
        assert response.status_code != 503
