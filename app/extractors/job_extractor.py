"""Structured extraction of JobRequirements from job-description text or files."""

from pathlib import Path

from app.extractors.exceptions import ExtractionError
from app.extractors.prompts import JOB_SYSTEM_INSTRUCTION, build_job_extraction_prompt
from app.llm import LLMClient, LLMError
from app.parsers import DocumentParseError, parse_document, parse_text
from app.schemas import JobRequirements


def extract_job_requirements(job_text: str, llm_client: LLMClient) -> JobRequirements:
    """Extract and validate JobRequirements from raw job-description text."""
    try:
        parsed = parse_text(job_text)
        return llm_client.generate_structured(
            build_job_extraction_prompt(parsed.text),
            JobRequirements,
            system_instruction=JOB_SYSTEM_INSTRUCTION,
        )
    except (DocumentParseError, LLMError, ValueError) as exc:
        raise ExtractionError(f"Failed to extract job requirements: {exc}") from exc


def extract_job_requirements_from_file(
    file_path: str | Path,
    llm_client: LLMClient,
) -> JobRequirements:
    """Parse a job description file (PDF, DOCX, TXT) and extract validated JobRequirements."""
    try:
        parsed = parse_document(file_path)
        return llm_client.generate_structured(
            build_job_extraction_prompt(parsed.text),
            JobRequirements,
            system_instruction=JOB_SYSTEM_INSTRUCTION,
        )
    except (FileNotFoundError, DocumentParseError, LLMError, ValueError) as exc:
        raise ExtractionError(
            f"Failed to extract job requirements from '{file_path}': {exc}"
        ) from exc
