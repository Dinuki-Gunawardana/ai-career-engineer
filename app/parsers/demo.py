"""Minimal CLI demonstration for the document parser."""

import argparse
from pathlib import Path
import sys

from app.parsers import DocumentParseError, parse_document


def build_parser() -> argparse.ArgumentParser:
    """Create the argument parser for the document parser demo."""
    parser = argparse.ArgumentParser(
        description="Parse a PDF, DOCX, or TXT document and print extracted metadata and text.",
    )
    parser.add_argument(
        "file_path",
        type=Path,
        help="Path to a .pdf, .docx, or .txt document.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the document parser demo CLI."""
    args = build_parser().parse_args(argv)

    try:
        result = parse_document(args.file_path)
    except (FileNotFoundError, DocumentParseError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"File type:  {result.file_type}")
    if result.page_count is not None:
        print(f"Page count: {result.page_count}")
    print(f"Char count: {result.char_count}")
    print("-" * 40)
    print(result.text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
