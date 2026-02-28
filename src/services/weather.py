"""Weather service for fetching and caching weather data."""

import httpx
import redis.asyncio as redis
from datetime import datetime, date
from typing import Optional, Dict, Any

from src.config import get_settings
from src.schemas import WeatherData

settings = get_settings()

# ICAO to coordinates mapping (simplified for demo)
ICAO_COORDINATES = {
    "VOBG": {"lat": 12.95, "lon": 77.67, "name": "Bangalore"},
    "VIDP": {"lat": 28.56, "lon": 77.10, "name": "Delhi"},
    "VABB": {"lat": 19.09, "lon": 72.87, "name": "Mumbai"},
    "VECC": {"lat": 22.65, "lon": 88.45, "name": "Kolkata"},
    "VOMM": {"lat": 13.00, "lon": 80.18, "name": "Chennai"},
}


class WeatherService:
    """Service for fetching and caching weather data from Open-Meteo."""
    
    def __init__(self):
        self.base_url = "https://api.open-meteo.com/v1/forecast"
        self.cache_ttl = settings.weather_cache_ttl
        self.timeout = settings.weather_timeout
        self.retries = settings.weather_retries
        self._redis: Optional[redis.Redis] = None
    
    async def _get_redis(self) -> redis.Redis:
        """Get or create Redis connection."""
        if self._redis is None:
            self._redis = redis.from_url(settings.redis_url, decode_responses=True)
        return self._redis
    
    def _get_cache_key(self, icao: str, target_date: date) -> str:
        """Generate cache key for weather data."""
        return f"weather:{icao}:{target_date.isoformat()}"
    
    async def _get_from_cache(self, cache_key: str) -> Optional[WeatherData]:
        """Try to get weather data from cache."""
        try:
            r = await self._get_redis()
            cached = await r.get(cache_key)
            if cached:
                import json
                data = json.loads(cached)
                return WeatherData(**data)
        except Exception:
            # Cache miss or error, continue to fetch
            pass
        return None
    
    async def _save_to_cache(self, cache_key: str, weather: WeatherData):
        """Save weather data to cache."""
        try:
            r = await self._get_redis()
            await r.setex(
                cache_key,
                self.cache_ttl,
                weather.model_dump_json()
            )
        except Exception:
            # Cache error, continue without caching
            pass
    
    def _estimate_ceiling(self, cloud_cover: int, cloud_base: Optional[float] = None) -> Optional[int]:
        """Estimate cloud ceiling from cloud cover data."""
        # Open-Meteo provides cloud cover percentage
        # We'll estimate ceiling based on typical patterns
        if cloud_cover < 20:
            # Clear skies, assume high ceiling
            return 5000
        elif cloud_cover < 50:
            # Scattered clouds
            return 3500
        elif cloud_cover < 80:
            # Broken clouds
            return 2000
        else:
            # Overcast
            return 1200
    
    def _estimate_visibility(self, weather_code: int) -> Optional[float]:
        """Estimate visibility from WMO weather code."""
        # WMO Weather interpretation codes
        visibility_map = {
            0: 10.0,   # Clear sky
            1: 10.0,   # Mainly clear
            2: 8.0,    # Partly cloudy
            3: 6.0,    # Overcast
            45: 5.0,   # Fog
            48: 3.0,   # Depositing rime fog
            51: 8.0,   # Light drizzle
            53: 6.0,   # Moderate drizzle
            55: 4.0,   # Dense drizzle
            61: 7.0,   # Slight rain
            63: 5.0,   # Moderate rain
            65: 3.0,   # Heavy rain
            71: 6.0,   # Slight snow
            73: 4.0,   # Moderate snow
            75: 2.0,   # Heavy snow
        }
        return visibility_map.get(weather_code, 5.0)
    
    async def _fetch_from_api(
        self, 
        icao: str, 
        target_date: date
    ) -> Optional[WeatherData]:
        """Fetch weather data from Open-Meteo API."""
        
        coords = ICAO_COORDINATES.get(icao)
        if not coords:
            return None
        
        params = {
            "latitude": coords["lat"],
            "longitude": coords["lon"],
            "start_date": target_date.isoformat(),
            "end_date": target_date.isoformat(),
            "hourly": [
                "temperature_2m",
                "cloudcover",
                "windspeed_10m",
                "winddirection_10m",
                "weathercode"
            ],
            "timezone": "auto"
        }
        
        for attempt in range(self.retries):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.get(self.base_url, params=params)
                    response.raise_for_status()
                    data = response.json()
                    
                    # Extract midday data (most relevant for flight ops)
                    hourly = data.get("hourly", {})
                    if hourly:
                        # Use 12:00 (noon) data as representative
                        noon_index = 12
                        
                        cloud_cover = hourly.get("cloudcover", [50])[noon_index]
                        weather_code = hourly.get("weathercode", [0])[noon_index]
                        wind_speed = hourly.get("windspeed_10m", [0])[noon_index]
                        wind_direction = hourly.get("winddirection_10m", [0])[noon_index]
                        temperature = hourly.get("temperature_2m", [20])[noon_index]
                        
                        # Convert wind speed from km/h to knots
                        wind_speed_knots = int(wind_speed * 0.539957)
                        
                        return WeatherData(
                            ceiling=self._estimate_ceiling(cloud_cover),
                            visibility=self._estimate_visibility(weather_code),
                            wind_speed=wind_speed_knots,
                            wind_direction=int(wind_direction) if wind_direction else None,
                            temperature=temperature,
                            fetched_at=datetime.utcnow(),
                            confidence="medium"
                        )
                        
            except httpx.TimeoutException:
                if attempt == self.retries - 1:
                    break
                continue
            except Exception:
                if attempt == self.retries - 1:
                    break
                continue
        
        return None
    
    def _get_fallback_weather(self, icao: str) -> WeatherData:
        """Return fallback weather data when API is unavailable."""
        return WeatherData(
            ceiling=None,
            visibility=None,
            wind_speed=None,
            wind_direction=None,
            temperature=None,
            fetched_at=datetime.utcnow(),
            confidence="unavailable",
            fallback_reason="Weather API unavailable or timeout"
        )
    
    async def get_weather(
        self, 
        icao: str, 
        target_date: Optional[date] = None
    ) -> WeatherData:
        """
        Get weather data for an ICAO code and date.
        
        Args:
            icao: ICAO airport code
            target_date: Date for weather forecast (defaults to today)
            
        Returns:
            WeatherData object with ceiling, visibility, wind, etc.
        """
        if target_date is None:
            target_date = date.today()
        
        cache_key = self._get_cache_key(icao, target_date)
        
        # Try cache first
        cached = await self._get_from_cache(cache_key)
        if cached:
            return cached
        
        # Fetch from API
        weather = await self._fetch_from_api(icao, target_date)
        
        if weather is None:
            weather = self._get_fallback_weather(icao)
        
        # Save to cache
        await self._save_to_cache(cache_key, weather)
        
        return weather
    
    async def get_weather_for_range(
        self,
        icao: str,
        start_date: date,
        end_date: date
    ) -> Dict[date, WeatherData]:
        """Get weather data for a date range."""
        results = {}
        current = start_date
        
        while current <= end_date:
            weather = await self.get_weather(icao, current)
            results[current] = weather
            current = date.fromordinal(current.toordinal() + 1)
        
        return results
