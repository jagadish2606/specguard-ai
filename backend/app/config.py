"""Reads everything configurable from the environment (or `.env`) into one place."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Application
    app_name: str = "SpecGuard AI"
    app_env: str = "development"
    app_debug: bool = True
    secret_key: str = "change-this-to-a-random-secret-string"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # Database
    database_url: str = "postgresql+psycopg2://specguard:specguard@localhost:5432/specguard"

    # Azure OpenAI / Microsoft Foundry
    azure_openai_endpoint: str = ""
    azure_openai_api_key: str = ""
    azure_openai_api_version: str = "2024-10-21"
    azure_openai_deployment_name: str = "gpt-4o"

    # Microsoft Foundry IQ
    foundry_iq_endpoint: str = ""
    foundry_iq_api_key: str = ""
    foundry_iq_index_name: str = "specguard-knowledge"

    # File uploads
    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 25

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
