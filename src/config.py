"""Configuration settings for AIRMAN Dispatch Agent."""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/airman"
    
    # Redis
    redis_url: str = "redis://localhost:6379"
    
    # Ollama
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    embedding_model: str = "nomic-embed-text"
    
    # ChromaDB
    chroma_url: str = "http://localhost:8001"  # Default, overridden by environment variable in docker
    
    # Data paths
    bucket_path: str = "./data/bucket"
    scenarios_path: str = "./data/scenarios"
    
    # Weather
    weather_cache_ttl: int = 1800  # 30 minutes
    weather_timeout: int = 10  # seconds
    weather_retries: int = 3
    
    # API
    api_title: str = "AIRMAN Dispatch Agent"
    api_version: str = "1.0.0"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
