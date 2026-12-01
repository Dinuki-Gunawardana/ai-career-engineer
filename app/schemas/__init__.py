"""Domain schemas for AI Career Engineer."""

from app.schemas.candidate import (
    CandidateProfile,
    CertificationItem,
    EducationItem,
    ProjectItem,
    WorkExperience,
)
from app.schemas.job import (
    EducationRequirement,
    ExperienceRequirement,
    JobRequirements,
    SeniorityLevel,
)

__all__ = [
    "CandidateProfile",
    "CertificationItem",
    "EducationItem",
    "EducationRequirement",
    "ExperienceRequirement",
    "JobRequirements",
    "ProjectItem",
    "SeniorityLevel",
    "WorkExperience",
]
