"""Structured extraction of CandidateProfile from CV text or files."""

from pathlib import Path

from app.extractors.exceptions import ExtractionError
from app.extractors.prompts import CV_SYSTEM_INSTRUCTION, build_cv_extraction_prompt
from app.llm import LLMClient, LLMError
from app.parsers import DocumentParseError, parse_document, parse_text
from app.schemas import CandidateProfile


def extract_candidate_profile(cv_text: str, llm_client: LLMClient) -> CandidateProfile:
    """Extract and validate a CandidateProfile from raw CV text."""
    try:
        parsed = parse_text(cv_text)
        return llm_client.generate_structured(
            build_cv_extraction_prompt(parsed.text),
            CandidateProfile,
            system_instruction=CV_SYSTEM_INSTRUCTION,
        )
    except (DocumentParseError, LLMError, ValueError) as exc:
        raise ExtractionError(f"Failed to extract candidate profile: {exc}") from exc


def extract_candidate_profile_from_file(
    file_path: str | Path,
    llm_client: LLMClient,
) -> CandidateProfile:
    """Parse a CV file (PDF, DOCX, TXT) and extract a validated CandidateProfile."""
    try:
        parsed = parse_document(file_path)
        return llm_client.generate_structured(
            build_cv_extraction_prompt(parsed.text),
            CandidateProfile,
            system_instruction=CV_SYSTEM_INSTRUCTION,
        )
    except (FileNotFoundError, DocumentParseError, LLMError, ValueError) as exc:
        raise ExtractionError(
            f"Failed to extract candidate profile from '{file_path}': {exc}"
        ) from exc
