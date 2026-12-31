from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Central application configuration.

    Values can be supplied through environment variables.
    Environment variables use the SPECIMEN_CHAIN_ prefix.
    """

    model_config = SettingsConfigDict(
        env_prefix="SPECIMEN_CHAIN_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "SpecimenChain API"
    app_version: str = "0.1.0"
    environment: str = "development"
    debug: bool = False

    api_v1_prefix: str = "/api/v1"

    database_url: str = "postgresql+psycopg://localhost:5432/specimenchain"
    database_echo: bool = False

    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Return a cached settings instance.

    Caching prevents repeatedly loading configuration
    during the application's lifecycle.
    """
    return Settings()