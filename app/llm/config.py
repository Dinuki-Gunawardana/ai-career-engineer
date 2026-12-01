"""Configuration loading for the Gemini API provider."""

import os
from pathlib import Path
from typing import Annotated

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.llm.exceptions import LLMConfigurationError

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class GeminiConfig(BaseModel):
    """Validated configuration for the Gemini API client."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    api_key: NonEmptyStr = Field(repr=False)
    model: NonEmptyStr = "gemini-3.8-flash"


def load_gemini_config(env_file: str | Path | None = None) -> GeminiConfig:
    """Load and validate Gemini settings from environment variables and optional .env file."""
    if env_file is not None:
        load_dotenv(dotenv_path=env_file, override=True)
    else:
        load_dotenv(override=False)

    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    model = (os.getenv("GEMINI_MODEL") or "").strip()

    missing: list[str] = []
    if not api_key:
        missing.append("GEMINI_API_KEY")
    if not model:
        missing.append("GEMINI_MODEL")

    if missing:
        joined = ", ".join(missing)
        raise LLMConfigurationError(
            f"Missing required Gemini configuration: {joined}."
        )

    return GeminiConfig(api_key=api_key, model=model)
