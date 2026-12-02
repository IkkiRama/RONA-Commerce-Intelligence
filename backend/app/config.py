from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    rona_env: str = Field(default="development")
    rona_api_host: str = Field(default="127.0.0.1")
    rona_api_port: int = Field(default=8000)
    rona_cors_origins: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000"
    )
    rona_duckdb_path: Path = Field(
        default=ROOT_DIR / "data" / "warehouse" / "rona.duckdb"
    )
    rona_data_dir: Path = Field(default=ROOT_DIR / "data")
    rona_pseudonym_salt: str = Field(default="rona-local-dev-salt-change-in-production")
    rona_admin_token: str = Field(default="rona-local-admin-change-me")
    rona_webhook_secret: str = Field(default="rona-local-webhook-secret-change-me")

    # Optional external connectors (never expose to frontend)
    kaggle_username: str = Field(default="")
    kaggle_key: str = Field(default="")
    google_application_credentials: str = Field(default="")
    bigquery_project_id: str = Field(default="")
    bigquery_max_bytes_billed: int = Field(default=104_857_600)
    shopify_store_domain: str = Field(default="")
    shopify_admin_token: str = Field(default="")
    woocommerce_url: str = Field(default="")
    woocommerce_key: str = Field(default="")
    woocommerce_secret: str = Field(default="")
    external_postgres_dsn: str = Field(default="")

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.rona_cors_origins.split(",") if o.strip()]

    @property
    def raw_dir(self) -> Path:
        return self.rona_data_dir / "raw"

    @property
    def uploads_dir(self) -> Path:
        return self.rona_data_dir / "uploads"

    @property
    def backups_dir(self) -> Path:
        return self.rona_data_dir / "backups"

    @property
    def warehouse_dir(self) -> Path:
        return self.rona_data_dir / "warehouse"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    for p in (
        settings.rona_data_dir,
        settings.raw_dir,
        settings.uploads_dir,
        settings.backups_dir,
        settings.warehouse_dir,
        settings.rona_duckdb_path.parent,
    ):
        os.makedirs(p, exist_ok=True)
    return settings
