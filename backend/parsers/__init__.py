"""Backend parsers package for Academic Studio v6.0."""
from .docx_extractor import (
    ExtractedBlockV6,
    ExtractedDocumentV6,
    ExtractedFigureV6,
    ExtractedTableV6,
    extract_from_docx,
    extract_from_pdf,
    extract_from_plain_text,
    parse_tabular_file,
)

__all__ = [
    "ExtractedBlockV6",
    "ExtractedDocumentV6",
    "ExtractedFigureV6",
    "ExtractedTableV6",
    "extract_from_docx",
    "extract_from_pdf",
    "extract_from_plain_text",
    "parse_tabular_file",
]
