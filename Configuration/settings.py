from pydantic_settings import BaseSettings
from typing import Optional
import os
from pathlib import Path


class Settings(BaseSettings):
    """Application settings"""

    # Application
    APP_NAME: str = "AI Report Agent"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "dev-secret-key"

    # Database
    DB_TYPE: str = "postgresql"
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "report_agent_db"
    DB_USER: str = "postgres"
    DB_PASSWORD: str = "Admin@8"

    # AI Configuration
    OPENAI_API_KEY: Optional[str] = None
    CLAUDE_API_KEY: Optional[str] = None
    AI_MODEL: str = "gpt-4"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Paths
    REPORT_OUTPUT_DIR: Path = Path("generated_reports")
    TEMP_FILES_DIR: Path = Path("temp_files")

    # API
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    class Config:
        env_file = ".env"
        case_sensitive = True

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Create directories if they don't exist
        self.REPORT_OUTPUT_DIR.mkdir(exist_ok=True)
        self.TEMP_FILES_DIR.mkdir(exist_ok=True)


# Global settings instance
settings = Settings()