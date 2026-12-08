import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BASE_DIR / ".env"

# Load .env without overriding process environment variables in production
load_dotenv(ENV_FILE, override=False)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(ENV_FILE, ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Mentorship Lab API"
    debug: bool = False
    app_env: str = "development"

    database_url: str = "mysql+aiomysql://user:password@localhost:3306/mentorship_lab"
    db_echo: bool = False

    app_port: int = Field(
        default=8000,
        validation_alias=AliasChoices("PORT", "APP_PORT"),
    )
    app_host: str = "0.0.0.0"
    app_base_url: str = "http://127.0.0.1:8000"
    cors_origins: list[str] = []

    # Flutterwave payment configuration
    flutterwave_secret_key: str | None = None
    flutterwave_public_key: str | None = None
    flutterwave_encryption_key: str | None = None
    flutterwave_webhook_secret: str | None = None
    flutterwave_base_url: str = "https://api.flutterwave.com/v3"
    flutterwave_webhook_url: str | None = None
    flutterwave_callback_url: str | None = None

    # Google Gemini configuration
    google_api_key: str | None = None
    gemini_model: str = "gemini-3.5-flash-lite"

    @field_validator("app_port", mode="before")
    @classmethod
    def _fallback_empty_port(cls, value: object) -> object:
        if value in (None, ""):
            return os.getenv("APP_PORT") or 8000
        return value


settings = Settings()
