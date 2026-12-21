from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
ENV_FILE_PATH = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    APP_NAME: str = "ROOTSENSE AI"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    DEBUG: bool = True
    READ_ONLY_MODE: bool = True  # Level 1 Read-Only Diagnosis Guarantee

    SECRET_KEY: str = "rootsense-dev-secret-change-in-production-2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    REMEMBER_ME_DAYS: int = 30
    DATABASE_URL: str = "sqlite:///./rootsense.db"
    APP_BASE_URL: str = "http://localhost:5180"

    # AI Provider configuration: deterministic | ollama | gemini | openai
    AI_PROVIDER: str = "deterministic"
    AI_MODEL: str = "gemini-2.0-flash"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2:3b"
    GEMINI_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    AI_TIMEOUT_SECONDS: int = 15
    AI_MAX_RETRIES: int = 2

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5180,http://127.0.0.1:5180"

    model_config = SettingsConfigDict(env_file=str(ENV_FILE_PATH), env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
