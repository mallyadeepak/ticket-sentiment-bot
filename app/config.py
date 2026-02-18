"""Configuration management for the application."""
from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # API Settings
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    debug: bool = False

    # Database
    database_url: str = "sqlite:///./sentiment_analysis.db"

    # News API keys
    finnhub_api_key: Optional[str] = None
    news_api_key: Optional[str] = None  # fallback

    # Dimension weights (default values)
    news_weight: float = 0.30
    technical_weight: float = 0.25
    volume_weight: float = 0.15
    options_weight: float = 0.15
    insider_weight: float = 0.15

    # Analysis settings
    news_lookback_days: int = 7
    technical_lookback_days: int = 30

    # Scheduler settings
    scheduler_enabled: bool = False
    scheduler_interval_minutes: int = 60

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
