from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    database_hostname: str = Field(
        validation_alias=AliasChoices("database_hostname", "POSTGRES_HOST")
    )
    database_port: int = Field(
        validation_alias=AliasChoices("database_port", "POSTGRES_PORT")
    )
    database_username: str = Field(
        validation_alias=AliasChoices("database_username", "POSTGRES_USER")
    )
    database_name: str = Field(
        validation_alias=AliasChoices("database_name", "POSTGRES_DB")
    )
    database_password: str = Field(
        validation_alias=AliasChoices("database_password", "POSTGRES_PASSWORD")
    )

    # ==============================
    # Redis Configuration
    # ==============================

    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_TTL: int = 60


    secret_key: str
    algorithm: str
    access_token_expire_minutes: int

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        populate_by_name=True,
        extra="ignore",
    )


settings = Settings()