"""Custom exceptions for document parsing."""


class DocumentParseError(Exception):
    """Base exception raised when a document cannot be parsed."""


class UnsupportedFileTypeError(DocumentParseError):
    """Raised when a file extension is not supported by the parser."""


class EmptyDocumentError(DocumentParseError):
    """Raised when a document contains no extractable text."""
