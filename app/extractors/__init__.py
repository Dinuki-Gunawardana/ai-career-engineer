"""Structured extraction layer for converting parsed documents into domain schemas."""

from app.extractors.cv_extractor import (
    extract_candidate_profile,
    extract_candidate_profile_from_file,
)
from app.extractors.exceptions import ExtractionError
from app.extractors.job_extractor import (
    extract_job_requirements,
    extract_job_requirements_from_file,
)

__all__ = [
    "ExtractionError",
    "extract_candidate_profile",
    "extract_candidate_profile_from_file",
    "extract_job_requirements",
    "extract_job_requirements_from_file",
]
