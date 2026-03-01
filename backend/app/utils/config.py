"""
Environment variable management using Pydantic Settings.
All configuration is read from environment variables or .env file.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # API Keys
    alpha_vantage_api_key: str = ""  # Optional; yfinance used as primary
    
    # Application
    app_env: str = "development"
    log_level: str = "INFO"
    allowed_origins: str = "http://localhost:3000,http://localhost:5173"
    
    # Model configuration
    model_dir: str = "./models"
    lstm_sequence_length: int = 60       # Days of history for LSTM input
    lstm_epochs: int = 50
    lstm_batch_size: int = 32
    train_split_ratio: float = 0.80      # 80% train / 20% test
    
    # Rate limiting
    rate_limit_per_minute: int = 30
    
    # Redis (optional caching)
    redis_url: str = ""
    cache_ttl_seconds: int = 300         # 5-minute cache for predictions
    
    # PostgreSQL (optional logging)
    database_url: str = ""
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """Cached settings accessor — reads .env once at startup."""
    return Settings()
