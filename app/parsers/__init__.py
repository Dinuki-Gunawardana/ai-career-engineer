"""Document parsing layer for extracting raw text from supported file types."""

from app.parsers.document_parser import (
    SUPPORTED_EXTENSIONS,
    normalize_text,
    parse_document,
    parse_text,
)
from app.parsers.exceptions import (
    DocumentParseError,
    EmptyDocumentError,
    UnsupportedFileTypeError,
)
from app.parsers.models import DocumentType, ParsedDocument

__all__ = [
    "DocumentParseError",
    "DocumentType",
    "EmptyDocumentError",
    "ParsedDocument",
    "SUPPORTED_EXTENSIONS",
    "UnsupportedFileTypeError",
    "normalize_text",
    "parse_document",
    "parse_text",
]
