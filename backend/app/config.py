from __future__ import annotations

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "InverAgentes Cloud — Análisis Cuantitativo Multi-Agente"
    database_url: str = "sqlite:///./quant_agents.db"

    # LLM opcionales para el Agente Analista
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    # Configuración financiera por defecto
    default_start_date: str = "2025-04-01"
    default_end_date: str = "2026-12-01"
    annual_risk_free_rate: float = 0.15
    monthly_risk_free_rate: float = 0.02
    annual_trading_days: int = 252
    monthly_trading_days: int = 22

    # Programador cada 15 días
    biweekly_interval_days: int = 15
    enable_internal_scheduler: bool = True
    cron_secret: str = "dev-cron-secret"

    # CORS
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        return origins or ["*"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
