from pydantic import Field, HttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore", hide_input_in_errors=True)
    profile_url: HttpUrl
    orchestrator_url: HttpUrl
    internal_service_token: SecretStr = Field(min_length=32)
    rate_limit_per_minute: int = Field(default=120, ge=1, le=10000)
    auth_limit_per_minute: int = Field(default=10, ge=1, le=1000)
