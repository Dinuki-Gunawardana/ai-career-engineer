"""Reusable document parsing utilities for PDF, DOCX, and plain text."""

from pathlib import Path
import re

from docx import Document as DocxDocument
import pymupdf

from app.parsers.exceptions import (
    DocumentParseError,
    EmptyDocumentError,
    UnsupportedFileTypeError,
)
from app.parsers.models import DocumentType, ParsedDocument

SUPPORTED_EXTENSIONS: dict[str, DocumentType] = {
    ".pdf": "pdf",
    ".docx": "docx",
    ".txt": "txt",
}

_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")


def normalize_text(raw_text: str) -> str:
    """Normalize line endings, trailing line spaces, and excessive blank lines."""
    normalized = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in normalized.split("\n")]
    collapsed = _MULTI_NEWLINE_RE.sub("\n\n", "\n".join(lines))
    return collapsed.strip()


def _extract_pdf(path: Path) -> tuple[str, int]:
    try:
        with pymupdf.open(path) as doc:
            page_count = len(doc)
            pages = [page.get_text("text") for page in doc]
    except Exception as exc:
        raise DocumentParseError(f"Failed to parse PDF file '{path}': {exc}") from exc

    return "\n\n".join(part for part in pages if part.strip()), page_count


def _extract_docx(path: Path) -> str:
    try:
        doc = DocxDocument(str(path))
    except Exception as exc:
        raise DocumentParseError(f"Failed to parse DOCX file '{path}': {exc}") from exc

    parts: list[str] = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_cells:
                parts.append(" | ".join(row_cells))

    return "\n\n".join(parts)


def _extract_txt(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise DocumentParseError(
            f"Failed to decode text file '{path}' as UTF-8: {exc}"
        ) from exc
    except OSError as exc:
        raise DocumentParseError(f"Failed to read text file '{path}': {exc}") from exc


def parse_text(raw_text: str, *, allow_empty: bool = False) -> ParsedDocument:
    """Normalize and wrap raw plain-text input into a ParsedDocument."""
    text = normalize_text(raw_text)
    if not text and not allow_empty:
        raise EmptyDocumentError("Input text contains no extractable content.")

    return ParsedDocument(text=text, file_type="txt")


def parse_document(
    file_path: str | Path,
    *,
    allow_empty: bool = False,
) -> ParsedDocument:
    """Extract normalized text from a PDF, DOCX, or plain-text file."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Document not found: '{path}'")
    if not path.is_file():
        raise DocumentParseError(f"Path is not a file: '{path}'")

    ext = path.suffix.lower()
    file_type = SUPPORTED_EXTENSIONS.get(ext)
    if file_type is None:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise UnsupportedFileTypeError(
            f"Unsupported file type '{ext or '<none>'}'. Supported types: {supported}."
        )

    page_count: int | None = None
    if file_type == "pdf":
        raw_text, page_count = _extract_pdf(path)
    elif file_type == "docx":
        raw_text = _extract_docx(path)
    else:
        raw_text = _extract_txt(path)

    text = normalize_text(raw_text)
    if not text and not allow_empty:
        raise EmptyDocumentError(
            f"Document '{path}' contains no extractable text."
        )

    return ParsedDocument(
        text=text,
        file_type=file_type,
        source_path=path,
        page_count=page_count,
    )
