"""
StockMarket AI - Core Configuration
Centralizes all application settings loaded from environment variables.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional
from enum import Enum


class TradingMode(str, Enum):
    PAPER = "paper"
    LIVE = "live"


class Settings(BaseSettings):
    """Application settings loaded from .env file."""

    # --- Application ---
    app_env: str = "development"
    app_debug: bool = True
    app_secret_key: str = "change-me-in-production"
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    # --- Database ---
    database_url: str = "postgresql+asyncpg://postgres:password@localhost:5432/stockmarket_ai"
    database_sync_url: str = "postgresql://postgres:password@localhost:5432/stockmarket_ai"

    # --- Redis ---
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"

    # --- Broker API (Dhan) ---
    dhan_client_id: Optional[str] = None
    dhan_access_token: Optional[str] = None

    # --- Broker API (Angel One) ---
    angel_api_key: Optional[str] = None
    angel_client_id: Optional[str] = None
    angel_password: Optional[str] = None
    angel_totp_secret: Optional[str] = None

    # --- LLM Provider ---
    google_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    azure_openai_api_key: Optional[str] = None
    azure_openai_endpoint: Optional[str] = None
    azure_openai_api_version: str = "2024-02-15-preview"
    azure_openai_deployment_name: Optional[str] = None

    # --- News APIs ---
    finnhub_api_key: Optional[str] = None
    newsapi_key: Optional[str] = None

    # --- Trading Configuration ---
    trading_mode: TradingMode = TradingMode.PAPER
    default_capital: float = 100000.0
    max_position_size_pct: float = 10.0
    max_daily_loss_pct: float = 3.0
    max_concurrent_positions: int = 5

    # --- Indices ---
    tracked_indices: str = "NIFTY,BANKNIFTY"

    @property
    def tracked_indices_list(self) -> list[str]:
        return [idx.strip() for idx in self.tracked_indices.split(",")]

    @property
    def is_paper_trading(self) -> bool:
        return self.trading_mode == TradingMode.PAPER

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
    }


# Singleton instance
settings = Settings()
