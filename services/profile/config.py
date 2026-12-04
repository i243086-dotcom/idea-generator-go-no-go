from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore", hide_input_in_errors=True)
    database_url: str


class Settings(DatabaseSettings):
    redis_url: str
    internal_service_token: SecretStr = Field(min_length=32)
    jwt_secret: SecretStr = Field(min_length=32)
    token_ttl_seconds: int = Field(default=3600, ge=60, le=86400)
    profile_cache_ttl_seconds: int = Field(default=300, ge=1, le=3600)
