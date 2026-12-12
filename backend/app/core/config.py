from pathlib import Path
from typing import Annotated
import json

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict, NoDecode

ROOT_DIR = Path(__file__).resolve().parents[3]
ROOT_ENV_PATH = ROOT_DIR / ".env"

DEFAULT_CLOUDFLARE_EMBEDDING_MODEL = "@cf/qwen/qwen3-embedding-0.6b"
DEFAULT_OPENROUTER_LLM_MODEL = "google/gemma-4-26b-a4b-it:free"
ALLOWED_FREE_EMBEDDING_PROVIDERS = {"cloudflare"}
ALLOWED_FREE_LLM_PROVIDERS = {"openrouter", "mock"}


def validate_free_embedding_config(
    *,
    provider: str,
    model: str,
    allow_paid_models: bool,
) -> None:
    """Validates embedding provider/model selection against strict free-only policy."""
    normalized_provider = (provider or "").strip().lower()
    normalized_model = (model or "").strip()

    if not normalized_model:
        raise ValueError("EMBEDDING_MODEL must not be empty.")

    if allow_paid_models:
        raise ValueError("Paid models are disabled in ResearchIQ; ALLOW_PAID_MODELS must remain false.")

    if normalized_provider not in ALLOWED_FREE_EMBEDDING_PROVIDERS:
        raise ValueError(
            f"Unsupported or paid embedding provider '{provider}'. "
            f"Allowed providers when ALLOW_PAID_MODELS=false: {sorted(ALLOWED_FREE_EMBEDDING_PROVIDERS)}."
        )

    if normalized_provider == "cloudflare":
        if not normalized_model.startswith("@cf/"):
            raise ValueError(
                f"Cloudflare embedding model '{model}' must use a '@cf/' Workers AI identifier."
            )
        if normalized_model != DEFAULT_CLOUDFLARE_EMBEDDING_MODEL:
            raise ValueError(
                f"Embedding model '{model}' is not in the approved free-tier allowlist "
                f"({DEFAULT_CLOUDFLARE_EMBEDDING_MODEL})."
            )


def validate_free_llm_config(
    *,
    provider: str,
    model: str,
    base_url: str,
    allow_paid_models: bool,
) -> None:
    """Validates LLM provider/model selection against strict free-only policy."""
    normalized_provider = (provider or "").strip().lower()
    normalized_model = (model or "").strip()

    if not normalized_model:
        raise ValueError("LLM_MODEL must not be empty.")

    if allow_paid_models:
        raise ValueError("Paid models are disabled in ResearchIQ; ALLOW_PAID_MODELS must remain false.")

    if normalized_provider not in ALLOWED_FREE_LLM_PROVIDERS:
        raise ValueError(
            f"Unsupported or paid LLM provider '{provider}'. "
            f"Allowed providers when ALLOW_PAID_MODELS=false: {sorted(ALLOWED_FREE_LLM_PROVIDERS)}."
        )

    if normalized_provider == "openrouter":
        if normalized_model.lower() == "openrouter/auto":
            raise ValueError("Automatic OpenRouter model routing ('openrouter/auto') is prohibited.")
        if not normalized_model.endswith(":free"):
            raise ValueError(
                f"OpenRouter model '{model}' must explicitly end with ':free' when ALLOW_PAID_MODELS=false."
            )
        if normalized_model != DEFAULT_OPENROUTER_LLM_MODEL:
            raise ValueError(
                f"OpenRouter model '{model}' is not in the approved free-tier allowlist "
                f"({DEFAULT_OPENROUTER_LLM_MODEL})."
            )
        if not (base_url or "").strip().lower().startswith("https://openrouter.ai/"):
            raise ValueError("OpenRouter LLM_BASE_URL must point to https://openrouter.ai/api/v1.")


# Pydantic Settings reads values from environment variables and validates them against your declared types.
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

    # Strict Free-Only Safety Flag
    ALLOW_PAID_MODELS: bool = False

    # Embedding Provider Settings (Cloudflare Workers AI Free Tier)
    EMBEDDING_PROVIDER: str = "cloudflare"
    EMBEDDING_MODEL: str = DEFAULT_CLOUDFLARE_EMBEDDING_MODEL
    EMBEDDING_DIMENSION: int = 1024
    EMBEDDING_BATCH_SIZE: int = 32
    EMBEDDING_TIMEOUT_SECONDS: float = 30.0
    EMBEDDING_MAX_RETRIES: int = 2
    CLOUDFLARE_ACCOUNT_ID: str | None = None
    CLOUDFLARE_API_TOKEN: str | None = None

    # LLM Provider Settings (OpenRouter Free Tier)
    LLM_PROVIDER: str = "openrouter"
    LLM_MODEL: str = DEFAULT_OPENROUTER_LLM_MODEL
    LLM_BASE_URL: str = "https://openrouter.ai/api/v1"
    LLM_TEMPERATURE: float = 0.2
    LLM_MAX_TOKENS: int = 2500
    LLM_TIMEOUT_SECONDS: float = 45.0
    LLM_MAX_RETRIES: int = 2
    LLM_MAX_RETRY_DELAY_SECONDS: float = 5.0
    OPENROUTER_API_KEY: str | None = None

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

    @model_validator(mode="after")
    def validate_free_tier_policy(self) -> "Settings":
        if self.EMBEDDING_DIMENSION != 1024:
            raise ValueError(
                f"EMBEDDING_DIMENSION must remain 1024 to match pgvector schema; got {self.EMBEDDING_DIMENSION}."
            )
        validate_free_embedding_config(
            provider=self.EMBEDDING_PROVIDER,
            model=self.EMBEDDING_MODEL,
            allow_paid_models=self.ALLOW_PAID_MODELS,
        )
        validate_free_llm_config(
            provider=self.LLM_PROVIDER,
            model=self.LLM_MODEL,
            base_url=self.LLM_BASE_URL,
            allow_paid_models=self.ALLOW_PAID_MODELS,
        )
        return self

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env", str(ROOT_ENV_PATH)),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()

__all__ = [
    "DEFAULT_CLOUDFLARE_EMBEDDING_MODEL",
    "DEFAULT_OPENROUTER_LLM_MODEL",
    "Settings",
    "settings",
    "validate_free_embedding_config",
    "validate_free_llm_config",
]
