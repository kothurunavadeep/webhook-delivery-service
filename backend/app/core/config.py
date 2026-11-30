from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/relay"
    redis_url: str = "redis://localhost:6379/0"
    secret_key: str = "change-me-in-production"
    access_token_minutes: int = 60 * 24

    rate_limit_per_minute: int = 120
    # Delay before retry 1, 2, 3, 4 -> up to 5 attempts in total, then dead-letter.
    backoff_seconds: str = "60,300,1800,7200"
    auto_disable_after: int = 10  # consecutive failures before an endpoint is disabled
    delivery_timeout_seconds: int = 10
    allow_private_urls: bool = False  # keep False in production (SSRF protection)
    cors_origins: str = "http://localhost:5173"

    @field_validator("database_url")
    @classmethod
    def normalize_db_url(cls, v: str) -> str:
        # Render/Heroku style URLs -> SQLAlchemy driver URL
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg2://" + v[len(prefix):]
        return v

    @property
    def backoff(self) -> list[int]:
        return [int(x) for x in self.backoff_seconds.split(",") if x.strip()]

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
