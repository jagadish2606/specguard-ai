"""Saves uploaded files to disk under the configured upload directory.

This is the simplest thing that works for a local/demo deployment. If this
ever needs to run on Azure App Service for real, swapping this out for Blob
Storage should only mean touching this one file — the rest of the app just
asks for "save this upload, give me back a path and a size."
"""
from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import UploadFile

from app.config import settings


def save_upload(upload: UploadFile, project_id: uuid.UUID) -> tuple[Path, int]:
    """Stream the upload to disk under uploads/<project_id>/, returning where it landed and how big it was."""
    upload_root = Path(settings.upload_dir) / str(project_id)
    upload_root.mkdir(parents=True, exist_ok=True)

    # Prefix with a random hex so two uploads with the same filename never collide.
    safe_name = f"{uuid.uuid4().hex}_{Path(upload.filename or 'document').name}"
    destination = upload_root / safe_name

    size = 0
    with destination.open("wb") as out_file:
        while chunk := upload.file.read(1024 * 1024):
            size += len(chunk)
            out_file.write(chunk)

    return destination, size
