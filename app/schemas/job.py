"""Pydantic schemas representing job requirements."""

from typing import Literal, Self

from pydantic import Field, model_validator

from app.schemas.common import DomainModel, NonEmptyStr

SeniorityLevel = Literal[
    "intern",
    "junior",
    "mid",
    "senior",
    "lead",
    "principal",
    "executive",
]


class ExperienceRequirement(DomainModel):
    """Experience expectations extracted from a job description."""

    min_years: float | None = Field(default=None, ge=0, le=50)
    max_years: float | None = Field(default=None, ge=0, le=50)
    level: SeniorityLevel | None = None

    @model_validator(mode="after")
    def validate_year_range(self) -> Self:
        """Ensure max_years is not less than min_years."""
        if (
            self.min_years is not None
            and self.max_years is not None
            and self.max_years < self.min_years
        ):
            raise ValueError("max_years must be greater than or equal to min_years.")
        return self


class EducationRequirement(DomainModel):
    """Education expectations for a target role."""

    minimum_degree: NonEmptyStr | None = None
    preferred_fields: list[NonEmptyStr] = Field(default_factory=list)
    is_required: bool = False


class JobRequirements(DomainModel):
    """Structured representation of a target job description."""

    title: NonEmptyStr
    company: NonEmptyStr | None = None
    location: NonEmptyStr | None = None
    summary: NonEmptyStr | None = None
    required_skills: list[NonEmptyStr] = Field(default_factory=list)
    preferred_skills: list[NonEmptyStr] = Field(default_factory=list)
    experience: ExperienceRequirement | None = None
    education: EducationRequirement | None = None
    responsibilities: list[NonEmptyStr] = Field(default_factory=list)
    languages: list[NonEmptyStr] = Field(default_factory=list)
