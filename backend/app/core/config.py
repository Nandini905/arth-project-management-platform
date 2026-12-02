from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    secret_key: SecretStr = Field(min_length=32)
    access_token_expire_minutes: int = Field(default=60, gt=0, le=1440)
    cors_allowed_origins: list[str] = Field(default_factory=list)
    log_level: str = "INFO"
    refresh_token_expire_days: int = Field(default=14, gt=0, le=90)
    redis_url: str = ""
    smtp_host: str = ""
    smtp_port: int = Field(default=1025, gt=0, le=65535)
    smtp_sender: str = "orbit@localhost"
    smtp_username: str = ""
    smtp_password: SecretStr = SecretStr("")
    smtp_starttls: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
