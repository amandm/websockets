"""Configuration loading from YAML and environment variables."""

from pathlib import Path
from functools import lru_cache

import yaml
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMConfig(BaseModel):
    """LLM configuration."""

    model: str = "gpt-4o-mini"
    temperature: float = 0.7
    max_tokens: int = 2048


class AppConfig(BaseModel):
    """Application configuration."""

    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: list[str] = ["http://localhost:3000", "null"]


class PromptsConfig(BaseModel):
    """Prompt templates."""

    system: str = "You are a helpful Japanese language tutor."
    preset_generator: str = "Generate 3 follow-up questions as a JSON array."


class YAMLConfig(BaseModel):
    """Configuration loaded from YAML file."""

    llm: LLMConfig = LLMConfig()
    app: AppConfig = AppConfig()
    prompts: PromptsConfig = PromptsConfig()


class Settings(BaseSettings):
    """Settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: str = ""


def load_yaml_config(config_path: Path | None = None) -> YAMLConfig:
    """Load configuration from YAML file."""
    if config_path is None:
        # Look for config.yaml in the backend directory
        config_path = Path(__file__).parent.parent.parent.parent / "config.yaml"

    if not config_path.exists():
        return YAMLConfig()

    with open(config_path) as f:
        data = yaml.safe_load(f)

    return YAMLConfig.model_validate(data)


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


@lru_cache
def get_config() -> YAMLConfig:
    """Get cached YAML config instance."""
    return load_yaml_config()
