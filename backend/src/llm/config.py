"""LLM configuration settings loaded from environment variables."""

import os
from pydantic import BaseModel, Field


class LLMSettings(BaseModel):
    base_url: str = Field(default_factory=lambda: os.getenv("LLM_BASE_URL", "http://localhost:11434/v1"))
    model: str = Field(default_factory=lambda: os.getenv("LLM_MODEL", "qwen3:4b"))
    api_key: str = Field(default_factory=lambda: os.getenv("LLM_API_KEY", "none"))
    mock_llm: bool = Field(default_factory=lambda: os.getenv("MOCK_LLM", "1").lower() in ("1", "true", "yes", "on"))
    timeout: float = Field(default_factory=lambda: float(os.getenv("LLM_TIMEOUT", "30.0")))


def get_llm_settings() -> LLMSettings:
    return LLMSettings()
