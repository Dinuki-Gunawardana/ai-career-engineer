"""Pydantic schemas representing a candidate profile."""

from typing import Self

from pydantic import Field, model_validator

from app.schemas.common import DomainModel, NonEmptyStr


class WorkExperience(DomainModel):
    """A single work experience entry from a candidate's CV."""

    role: NonEmptyStr
    company: NonEmptyStr
    start_year: int | None = Field(default=None, ge=1950, le=2100)
    end_year: int | None = Field(default=None, ge=1950, le=2100)
    is_current: bool = False
    description: NonEmptyStr | None = None
    highlights: list[NonEmptyStr] = Field(default_factory=list)
    skills_used: list[NonEmptyStr] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_timeline(self) -> Self:
        """Ensure timeline fields are logically consistent."""
        if self.is_current and self.end_year is not None:
            raise ValueError("end_year must be None when is_current is True.")
        if (
            self.start_year is not None
            and self.end_year is not None
            and self.end_year < self.start_year
        ):
            raise ValueError("end_year must be greater than or equal to start_year.")
        return self


class EducationItem(DomainModel):
    """An educational qualification entry."""

    degree: NonEmptyStr
    institution: NonEmptyStr
    field_of_study: NonEmptyStr | None = None
    graduation_year: int | None = Field(default=None, ge=1950, le=2100)


class ProjectItem(DomainModel):
    """A project entry demonstrating applied skills and outcomes."""

    name: NonEmptyStr
    description: NonEmptyStr | None = None
    technologies: list[NonEmptyStr] = Field(default_factory=list)
    highlights: list[NonEmptyStr] = Field(default_factory=list)


class CertificationItem(DomainModel):
    """A professional certification or credential."""

    name: NonEmptyStr
    issuer: NonEmptyStr | None = None
    year: int | None = Field(default=None, ge=1950, le=2100)


class CandidateProfile(DomainModel):
    """Structured representation of a candidate's CV for matching and recommendations."""

    full_name: NonEmptyStr
    headline: NonEmptyStr | None = None
    summary: NonEmptyStr | None = None
    location: NonEmptyStr | None = None
    years_of_experience: float | None = Field(default=None, ge=0, le=70)
    skills: list[NonEmptyStr] = Field(default_factory=list)
    experience: list[WorkExperience] = Field(default_factory=list)
    education: list[EducationItem] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    certifications: list[CertificationItem] = Field(default_factory=list)
    languages: list[NonEmptyStr] = Field(default_factory=list)
