from pathlib import Path
from typing import Annotated
import json

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict, NoDecode

ROOT_DIR = Path(__file__).resolve().parents[3]
ROOT_ENV_PATH = ROOT_DIR / ".env"


class Settings(BaseSettings):
    PROJECT_NAME: str = "ResearchIQ API"
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api/v1"

    DATABASE_URL: str
    SUPABASE_URL: str
    SUPABASE_KEY: str

    CORS_ORIGINS: Annotated[list[str], NoDecode] = [
        "http://localhost:5173",
        "http://localhost:3000",
    ]

    MAX_UPLOAD_SIZE_BYTES: int = 25 * 1024 * 1024

    # Embedding & AI Settings (Milestone 5.3)
    BGE_M3_MODEL_PATH: str = (
        r"C:\Users\riteshgupta\.cache\huggingface\hub\models--BAAI--bge-m3\snapshots\5617a9f61b028005a4858fdac845db406aefb181"
    )
    EMBEDDING_DIMENSION: int = 1024
    EMBEDDING_DEVICE: str = "cpu"
    EMBEDDING_MAX_CONCURRENCY: int = 1

    # LLM Settings (Core MVP)
    LLM_PROVIDER: str = "auto"
    LLM_API_KEY: str | None = None
    LLM_BASE_URL: str = "https://api.openai.com/v1"
    LLM_MODEL_NAME: str = "gpt-4o-mini"
    LLM_TEMPERATURE: float = 0.2
    LLM_MAX_TOKENS: int = 2500

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, value):
        if isinstance(value, str):
            value = value.strip()

            if not value:
                return []

            if value.startswith("["):
                return json.loads(value)

            return [
                origin.strip()
                for origin in value.split(",")
                if origin.strip()
            ]

        return value

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env", str(ROOT_ENV_PATH)),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()

__all__ = ["Settings", "settings"]