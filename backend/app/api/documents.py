"""Handles spec uploads — save the file, pull out its text, record both."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models.document import Document
from app.models.project import Project
from app.schemas.document import DocumentRead
from app.services import extraction_service, storage_service
from app.utils.exceptions import TextExtractionError, UnsupportedFileTypeError

router = APIRouter(tags=["documents"])


@router.post("/upload-document", response_model=DocumentRead, status_code=status.HTTP_201_CREATED)
async def upload_document(
    project_id: uuid.UUID,
    file: UploadFile,
    db: Session = Depends(get_db),
) -> Document:
    """Take a PDF/DOCX/TXT spec, store it, extract its text, and save the record."""
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Project not found.")

    if not file.filename:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Uploaded file is missing a filename.")

    try:
        document_type = extraction_service.detect_document_type(file.filename)
    except UnsupportedFileTypeError as exc:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=str(exc)) from exc

    destination, size = storage_service.save_upload(file, project_id)

    try:
        extracted_text = extraction_service.extract_text(destination, document_type)
    except TextExtractionError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    document = Document(
        project_id=project_id,
        filename=file.filename,
        file_path=str(destination),
        file_type=document_type,
        file_size_bytes=size,
        extracted_text=extracted_text,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document
