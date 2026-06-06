"""Application configuration from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    default_llm_provider: Literal["openai", "anthropic"] = "openai"
    default_llm_model: str = "gpt-4o"

    # Data sources
    github_token: str = ""
    openai_org_id: str = ""
    openai_admin_key: str = ""

    # Data engine
    data_engine: Literal["duckdb", "databricks"] = "duckdb"
    duckdb_path: str = str(ROOT_DIR / "data" / "demo.duckdb")

    databricks_host: str = ""
    databricks_token: str = ""
    databricks_warehouse_id: str = ""
    databricks_catalog: str = "workspace"
    databricks_schema: str = "ai_demo"
    databricks_genie_space_id: str = ""
    genie_enabled: bool = True
    genie_timeout_seconds: int = 30

    # MongoDB / Redis
    mongodb_uri: str = "mongodb://localhost:27017/ai_demo_app"
    redis_url: str = "redis://localhost:6379"

    # Auth
    default_api_key: str = "demo-key-12345"
    admin_api_key: str = "admin-key-67890"

    # Langfuse
    langfuse_host: str = ""
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""

    # Data ingestion
    enable_seed_data: bool = False
    demo_mode: bool = False

    # Rate limiting
    daily_token_budget: int = 500_000

    # Server
    host: str = "0.0.0.0"
    port: int = 8000

    @property
    def langfuse_enabled(self) -> bool:
        return bool(
            self.langfuse_host
            and self.langfuse_public_key
            and self.langfuse_secret_key
        )

    @property
    def sql_dir(self) -> Path:
        return ROOT_DIR / "data" / "sql"

    @property
    def skills_dir(self) -> Path:
        return Path(__file__).resolve().parent / "agents" / "insights" / "skills"


@lru_cache
def get_settings() -> Settings:
    return Settings()
