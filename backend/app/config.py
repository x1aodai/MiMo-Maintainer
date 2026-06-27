from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Maintainer Workbench"
    env: str = "development"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    frontend_origin: str = "http://localhost:3000"

    database_url: str = "sqlite:///./mimo.db"
    workspace_dir: Path = Path(".mimo-workspace")
    artifacts_dir: Path = Path(".mimo-workspace/artifacts")

    github_token: str | None = None
    github_api_base: str = "https://api.github.com"
    github_write_enabled: bool = False
    github_default_base_branch: str | None = None
    authorized_repos: str = ""
    require_authorized_repo: bool = True
    allow_wildcard_authorized_repos: bool = False

    llm_provider: str = "OpenAI"
    llm_api_base_url: str | None = "http://localhost:4000/v1"
    llm_api_key: str | None = None
    llm_model: str = "gpt-5.4-mini"
    llm_temperature: float = 0.1
    llm_max_tokens: int = 6000

    use_celery: bool = False
    celery_broker_url: str = "redis://redis:6379/0"
    celery_result_backend: str = "redis://redis:6379/1"

    sandbox_network: str = "bridge"
    sandbox_host_workspace_dir: Path | None = None

    @field_validator("sandbox_host_workspace_dir", mode="before")
    @classmethod
    def empty_path_to_none(cls, value):
        return None if value == "" else value

    sandbox_default_image: str = "python:3.12-bookworm"
    sandbox_node_image: str = "node:22-bookworm"
    sandbox_python_image: str = "python:3.12-bookworm"
    sandbox_go_image: str = "golang:1.23-bookworm"
    sandbox_rust_image: str = "rust:1.83-bookworm"
    sandbox_timeout_seconds: int = 600
    sandbox_memory_limit: str = "2g"
    sandbox_cpus: int = 2
    max_repair_attempts: int = Field(default=2, ge=1, le=5)
    patch_policy_max_files: int = Field(default=20, ge=1)
    patch_policy_max_diff_lines: int = Field(default=2000, ge=1)
    patch_policy_allow_workflow_changes: bool = False

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.workspace_dir.mkdir(parents=True, exist_ok=True)
    settings.artifacts_dir.mkdir(parents=True, exist_ok=True)
    return settings
