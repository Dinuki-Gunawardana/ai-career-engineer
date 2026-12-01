"""Unit tests for the document parsing layer."""

from pathlib import Path

from docx import Document as DocxDocument
import pymupdf
import pytest

from app.parsers import (
    DocumentParseError,
    EmptyDocumentError,
    UnsupportedFileTypeError,
    normalize_text,
    parse_document,
    parse_text,
)


def _create_pdf(path: Path, pages: list[str]) -> None:
    doc = pymupdf.open()
    for content in pages:
        page = doc.new_page()
        if content:
            page.insert_text((72, 72), content)
    doc.save(path)
    doc.close()


def _create_docx(path: Path, paragraphs: list[str], table_rows: list[list[str]] | None = None) -> None:
    doc = DocxDocument()
    for text in paragraphs:
        doc.add_paragraph(text)
    if table_rows:
        table = doc.add_table(rows=len(table_rows), cols=len(table_rows[0]))
        for r_idx, row in enumerate(table_rows):
            for c_idx, cell_text in enumerate(row):
                table.cell(r_idx, c_idx).text = cell_text
    doc.save(str(path))


def test_normalize_text() -> None:
    """Normalize CRLF line endings, trailing spaces, and excessive blank lines."""
    raw = "Line 1   \r\n\r\n\r\nLine 2\t \rLine 3  \n\n"
    assert normalize_text(raw) == "Line 1\n\nLine 2\nLine 3"


def test_parse_text_valid() -> None:
    """Parse and normalize raw plain-text input."""
    result = parse_text("  Senior Python Developer\r\n\r\n\r\nSkills: Python, SQL  ")

    assert result.file_type == "txt"
    assert result.source_path is None
    assert result.page_count is None
    assert result.text == "Senior Python Developer\n\nSkills: Python, SQL"
    assert result.char_count == len(result.text)


def test_parse_txt_file(tmp_path: Path) -> None:
    """Extract normalized text from a .txt file."""
    txt_file = tmp_path / "sample.txt"
    txt_file.write_bytes(b"Jane Doe\r\nPython Engineer\n\n\nExperience: 5 years")

    result = parse_document(txt_file)

    assert result.file_type == "txt"
    assert result.source_path == txt_file
    assert result.page_count is None
    assert result.text == "Jane Doe\nPython Engineer\n\nExperience: 5 years"


def test_parse_pdf_file(tmp_path: Path) -> None:
    """Extract text and page count from a multi-page PDF file."""
    pdf_file = tmp_path / "resume.pdf"
    _create_pdf(pdf_file, ["Page 1: Ada Lovelace", "Page 2: Analytical Engine"])

    result = parse_document(pdf_file)

    assert result.file_type == "pdf"
    assert result.source_path == pdf_file
    assert result.page_count == 2
    assert "Ada Lovelace" in result.text
    assert "Analytical Engine" in result.text


def test_parse_docx_file_with_paragraphs_and_table(tmp_path: Path) -> None:
    """Extract text from paragraphs and tables in a DOCX file."""
    docx_file = tmp_path / "resume.docx"
    _create_docx(
        docx_file,
        paragraphs=["John Smith", "Backend Engineer"],
        table_rows=[["Skill", "Level"], ["Python", "Expert"]],
    )

    result = parse_document(docx_file)

    assert result.file_type == "docx"
    assert result.source_path == docx_file
    assert result.page_count is None
    assert "John Smith" in result.text
    assert "Backend Engineer" in result.text
    assert "Python | Expert" in result.text


def test_parse_document_missing_file(tmp_path: Path) -> None:
    """Raise FileNotFoundError when the target file does not exist."""
    missing = tmp_path / "does_not_exist.pdf"
    with pytest.raises(FileNotFoundError, match="Document not found"):
        parse_document(missing)


def test_parse_document_directory_path(tmp_path: Path) -> None:
    """Raise DocumentParseError when given a directory instead of a file."""
    with pytest.raises(DocumentParseError, match="Path is not a file"):
        parse_document(tmp_path)


def test_parse_document_unsupported_extension(tmp_path: Path) -> None:
    """Raise UnsupportedFileTypeError for unsupported file formats."""
    csv_file = tmp_path / "data.csv"
    csv_file.write_text("col1,col2\n1,2\n", encoding="utf-8")

    with pytest.raises(UnsupportedFileTypeError, match="Unsupported file type '.csv'"):
        parse_document(csv_file)


def test_parse_empty_txt_raises_by_default(tmp_path: Path) -> None:
    """Raise EmptyDocumentError for whitespace-only or empty files by default."""
    empty_txt = tmp_path / "empty.txt"
    empty_txt.write_text("   \n\n  ", encoding="utf-8")

    with pytest.raises(EmptyDocumentError, match="contains no extractable text"):
        parse_document(empty_txt)


def test_parse_empty_txt_allowed(tmp_path: Path) -> None:
    """Return empty text when allow_empty=True."""
    empty_txt = tmp_path / "empty.txt"
    empty_txt.write_text("   \n", encoding="utf-8")

    result = parse_document(empty_txt, allow_empty=True)
    assert result.text == ""
    assert result.char_count == 0


def test_parse_empty_pdf_raises(tmp_path: Path) -> None:
    """Raise EmptyDocumentError when a PDF has no extractable text."""
    empty_pdf = tmp_path / "blank.pdf"
    _create_pdf(empty_pdf, [""])

    with pytest.raises(EmptyDocumentError):
        parse_document(empty_pdf)


def test_parse_empty_docx_raises(tmp_path: Path) -> None:
    """Raise EmptyDocumentError when a DOCX has no extractable text."""
    empty_docx = tmp_path / "blank.docx"
    _create_docx(empty_docx, paragraphs=["   "])

    with pytest.raises(EmptyDocumentError):
        parse_document(empty_docx)


def test_parse_empty_raw_text_raises() -> None:
    """Raise EmptyDocumentError for blank raw text by default."""
    with pytest.raises(EmptyDocumentError):
        parse_text("   \r\n  ")


def test_parse_corrupted_pdf_raises_document_parse_error(tmp_path: Path) -> None:
    """Raise DocumentParseError when a PDF file is corrupted."""
    bad_pdf = tmp_path / "corrupt.pdf"
    bad_pdf.write_bytes(b"not a valid pdf")

    with pytest.raises(DocumentParseError, match="Failed to parse PDF"):
        parse_document(bad_pdf)


def test_parse_corrupted_docx_raises_document_parse_error(tmp_path: Path) -> None:
    """Raise DocumentParseError when a DOCX file is corrupted."""
    bad_docx = tmp_path / "corrupt.docx"
    bad_docx.write_bytes(b"not a valid docx")

    with pytest.raises(DocumentParseError, match="Failed to parse DOCX"):
        parse_document(bad_docx)
