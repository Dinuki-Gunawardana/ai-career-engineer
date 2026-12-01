"""Data models for parsed document output."""

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

DocumentType = Literal["pdf", "docx", "txt"]


class ParsedDocument(BaseModel):
    """Normalized text output produced by a document parser."""

    model_config = ConfigDict(frozen=True)

    text: str
    file_type: DocumentType
    source_path: Path | None = None
    page_count: int | None = None

    @property
    def char_count(self) -> int:
        """Return the number of characters in the extracted text."""
        return len(self.text)
