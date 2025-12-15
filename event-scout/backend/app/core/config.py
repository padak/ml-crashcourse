from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    PERPLEXITY_API_KEY: str = "not-set"  # Will be required for actual searches
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/events.db"
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    MAX_QUERIES_PER_SEARCH: int = 5
    CORS_ORIGINS: str = "http://localhost:3000"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, list):
            return ",".join(v)
        return v

    @property
    def cors_origins_list(self) -> list[str]:
        """Return CORS origins as a list."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]


settings = Settings()
