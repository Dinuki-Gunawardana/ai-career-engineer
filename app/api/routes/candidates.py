"""Candidate CV upload, text extraction, and retrieval endpoints."""

import logging
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.api.config import DEFAULT_MAX_UPLOAD_BYTES
from app.api.dependencies import get_db, get_llm_client
from app.api.schemas import CandidateResponse, CandidateTextRequest
from app.db import get_candidate, list_candidates, save_candidate
from app.extractors import (
    extract_candidate_profile,
    extract_candidate_profile_from_file,
)
from app.llm import LLMClient
from app.parsers import SUPPORTED_EXTENSIONS, UnsupportedFileTypeError
from app.schemas import CandidateProfile

router = APIRouter(prefix="/api/candidates", tags=["Candidates"])
logger = logging.getLogger(__name__)


def _to_candidate_response(record: object) -> CandidateResponse:
    return CandidateResponse(
        id=record.id,  # type: ignore[attr-defined]
        created_at=record.created_at,  # type: ignore[attr-defined]
        source_filename=record.source_filename,  # type: ignore[attr-defined]
        profile=CandidateProfile.model_validate(record.profile_json),  # type: ignore[attr-defined]
    )


@router.post(
    "/upload",
    response_model=CandidateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_candidate_cv(
    file: Annotated[UploadFile, File(...)],
    db: Annotated[Session, Depends(get_db)],
    llm_client: Annotated[LLMClient, Depends(get_llm_client)],
) -> CandidateResponse:
    """Upload a PDF, DOCX, or TXT CV (max 5 MB), extract CandidateProfile, and save it."""
    safe_name = Path(file.filename or "uploaded_cv").name
    ext = Path(safe_name).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise UnsupportedFileTypeError(
            f"Unsupported file type '{ext or '<none>'}'. Supported types: {supported}."
        )

    content = await file.read(DEFAULT_MAX_UPLOAD_BYTES + 1)
    if len(content) > DEFAULT_MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Uploaded file exceeds the 5 MB size limit.",
        )

    logger.info("Received CV file upload (filename=%s, bytes=%d)", safe_name, len(content))

    temp_path: Path | None = None
    try:
        with NamedTemporaryFile(delete=False, suffix=ext) as tmp:
            tmp.write(content)
            temp_path = Path(tmp.name)

        profile = extract_candidate_profile_from_file(temp_path, llm_client)
    finally:
        await file.close()
        if temp_path is not None and temp_path.exists():
            temp_path.unlink(missing_ok=True)

    record = save_candidate(db, profile, source_filename=safe_name)
    return _to_candidate_response(record)


@router.post(
    "/text",
    response_model=CandidateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_candidate_from_text(
    body: CandidateTextRequest,
    db: Annotated[Session, Depends(get_db)],
    llm_client: Annotated[LLMClient, Depends(get_llm_client)],
) -> CandidateResponse:
    """Extract a CandidateProfile from pasted CV text and save it."""
    logger.info("Received CV text submission (chars=%d)", len(body.cv_text))
    profile = extract_candidate_profile(body.cv_text, llm_client)
    safe_source = Path(body.source_filename).name if body.source_filename else None
    record = save_candidate(db, profile, source_filename=safe_source)
    return _to_candidate_response(record)


@router.get("", response_model=list[CandidateResponse])
def get_candidates(
    db: Annotated[Session, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[CandidateResponse]:
    """List persisted candidate profiles ordered newest first."""
    return [_to_candidate_response(item) for item in list_candidates(db, limit=limit)]


@router.get("/{candidate_id}", response_model=CandidateResponse)
def get_candidate_by_id(
    candidate_id: str,
    db: Annotated[Session, Depends(get_db)],
) -> CandidateResponse:
    """Retrieve a single candidate profile by ID."""
    return _to_candidate_response(get_candidate(db, candidate_id))
