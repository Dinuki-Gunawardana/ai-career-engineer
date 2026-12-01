"""Shared schema primitives and base configuration."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class DomainModel(BaseModel):
    """Base Pydantic model for domain schemas."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )
