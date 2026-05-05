import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List, Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "DealLens Engine"
    API_V1_STR: str = "/api/v1"
    
    # Security
    SUPABASE_URL: str
    SUPABASE_ANON_KEY: str
    SUPABASE_JWT_SECRET: str
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    
    # Environment: "development" locally, "production" on Railway
    ENVIRONMENT: str = "development"

    # Dev bypass (local only — NEVER enable in production)
    DEV_BYPASS_AUTH: bool = False

    # OpenRouter (for OM extraction)
    OPENROUTER_API_KEY: Optional[str] = None

    # FRED (Federal Reserve Economic Data)
    FRED_API_KEY: Optional[str] = None

    # CORS
    # Override in production via BACKEND_CORS_ORIGINS env var
    # (JSON array string: '["https://your-frontend.example.com"]')
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
    ]

    # We use env_file to load from .env in local dev
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8", 
        case_sensitive=True,
        extra="ignore"
    )

settings = Settings()
