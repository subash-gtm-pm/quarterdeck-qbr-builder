"""Environment settings. Empty defaults keep `make demo` offline with no .env file."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from quarterdeck.errors import DataQualityError


def repo_root() -> Path:
    """Repository root when the package lives in src/quarterdeck."""
    return Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    quarterdeck_env: str = "local"
    quarterdeck_fixture_dir: str = ""
    quarterdeck_output_dir: str = "out"
    quarterdeck_default_quarter: str = "2026Q3"
    quarterdeck_hourly_rate_usd: float = 92.0
    quarterdeck_minutes_per_workflow: float = 18.0
    quarterdeck_minutes_per_deflected_ticket: float = 22.0
    quarterdeck_narrative_polish: str = "off"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-5"
    ollama_host: str = ""
    ollama_model: str = "llama3.2"
    usage_api_base_url: str = ""
    usage_api_token: str = ""
    crm_api_base_url: str = ""
    crm_api_token: str = ""
    crm_provider: str = "native"
    support_api_base_url: str = ""
    support_api_token: str = ""
    google_slides_access_token: str = ""
    google_slides_template_presentation_id: str = ""
    quarterdeck_api_host: str = "127.0.0.1"
    quarterdeck_api_port: int = 8841
    quarterdeck_portal_port: int = 8842

    theme_id: str = Field(default="bramble")

    def fixture_dir(self) -> Path:
        if self.quarterdeck_fixture_dir:
            path = Path(self.quarterdeck_fixture_dir)
        else:
            path = repo_root() / "data" / "fixtures"
        if not path.is_dir():
            raise DataQualityError(f"Fixture directory does not exist: {path}")
        return path

    def output_dir(self) -> Path:
        path = Path(self.quarterdeck_output_dir)
        if not path.is_absolute():
            path = repo_root() / path
        return path
