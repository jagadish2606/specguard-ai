"""Turns an uploaded spec file into plain text the agents can actually read.

PDFs go through PyMuPDF, Word docs through python-docx, and .txt files just
get read off disk. Whatever format it arrives in, by the time this is done
we've got one string of text ready to hand to the reasoning pipeline.
"""
from __future__ import annotations

from pathlib import Path

import fitz  # PyMuPDF
from docx import Document as DocxDocument

from app.models.document import DocumentType
from app.utils.exceptions import TextExtractionError, UnsupportedFileTypeError

_EXTENSION_TO_TYPE = {
    ".pdf": DocumentType.PDF,
    ".docx": DocumentType.DOCX,
    ".txt": DocumentType.TXT,
}


def detect_document_type(filename: str) -> DocumentType:
    """Look at the file extension and tell us what we're dealing with — or complain if we can't."""
    suffix = Path(filename).suffix.lower()
    try:
        return _EXTENSION_TO_TYPE[suffix]
    except KeyError as exc:
        raise UnsupportedFileTypeError(
            f"Unsupported file extension '{suffix}'. Supported types: PDF, DOCX, TXT."
        ) from exc


def extract_text(file_path: str | Path, document_type: DocumentType) -> str:
    """Pull the text out of whatever's at `file_path`, dispatching on its type."""
    path = Path(file_path)
    try:
        if document_type == DocumentType.PDF:
            return _extract_pdf(path)
        if document_type == DocumentType.DOCX:
            return _extract_docx(path)
        return _extract_txt(path)
    except UnsupportedFileTypeError:
        raise
    except Exception as exc:  # noqa: BLE001 - whatever PyMuPDF/python-docx threw, surface it as our own error
        raise TextExtractionError(f"Failed to extract text from '{path.name}': {exc}") from exc


def _extract_pdf(path: Path) -> str:
    text_chunks: list[str] = []
    with fitz.open(path) as pdf:
        for page in pdf:
            text_chunks.append(page.get_text())
    return "\n".join(text_chunks).strip()


def _extract_docx(path: Path) -> str:
    document = DocxDocument(str(path))
    paragraphs = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
    # Specs often stash their actual requirements in tables (a "requirement matrix"),
    # so don't skip those — flatten each row into a pipe-separated line of text.
    for table in document.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                paragraphs.append(row_text)
    return "\n".join(paragraphs).strip()


def _extract_txt(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace").strip()
