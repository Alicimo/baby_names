from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///data/baby_names.db"
    alistair_names_file: Path = Path("data/alistair.txt")
    sophie_names_file: Path = Path("data/sophie.txt")
    initial_elo: float = 1500.0
    k_factor: float = 32.0
    elo_similarity_window: float = 150.0
    random_pair_probability: float = Field(default=0.15, ge=0, le=1)
    recent_name_cooldown: int = Field(default=2, ge=0)
    secret_key: str = "change-me-on-a-shared-network"


@lru_cache
def get_settings() -> Settings:
    return Settings()
