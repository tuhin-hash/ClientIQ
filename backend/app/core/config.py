from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]
ENV_PATH = ROOT_DIR / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ENV_PATH) if ENV_PATH.exists() else ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "ClientIQ"
    app_env: str = "development"
    debug: bool = False
    secret_key: str = "dev-insecure-fallback-change-in-env-immediately-32chars"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 720

    database_url: str = "postgresql+psycopg2://clientiq:clientiq@127.0.0.1:5436/clientiq_db"

    cors_origins: str = "http://localhost:5180,http://127.0.0.1:5180"

    ollama_enabled: bool = True
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3.2:3b"
    ollama_timeout_seconds: int = 12

    synthetic_data_disclosure: bool = True
    demo_admin_email: str = "admin@clientiq.demo"
    demo_admin_password: str = "ClientIQ!Admin2026"
    demo_csm_email: str = "csm@clientiq.demo"
    demo_csm_password: str = "ClientIQ!Csm2026"

    artifacts_dir: str = str(Path(__file__).resolve().parents[1] / "artifacts")
    reports_dir: str = str(Path(__file__).resolve().parents[2] / "generated_reports")

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
