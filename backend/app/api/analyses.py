"""Endpoints for kicking off and checking on multi-agent analysis runs."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.orchestrator import analysis_orchestrator
from app.api.deps import get_db
from app.models.analysis import Analysis
from app.models.document import Document
from app.schemas.analysis import AnalysisRead, AnalysisRequest, AnalysisSummary

router = APIRouter(tags=["analyses"])


@router.post("/analyze", response_model=AnalysisRead, status_code=status.HTTP_201_CREATED)
async def run_analysis(payload: AnalysisRequest, db: Session = Depends(get_db)) -> Analysis:
    """Kick off a full review of a document and wait for the verdict.

    Yes, this blocks until all four agents have finished — for a demo that's
    actually a feature, since you can watch the whole thing happen in one
    request/response cycle. A real production setup would hand this off to a
    background worker and let the client poll or subscribe for the result.
    """
    document = db.get(Document, payload.document_id)
    if document is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Document not found.")
    if not document.extracted_text:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Document has no extracted text to analyze.",
        )

    analysis = Analysis(project_id=document.project_id, document_id=document.id)
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    analysis = await analysis_orchestrator.run_analysis(db, analysis, document.extracted_text)
    return analysis


@router.get("/analysis/{analysis_id}", response_model=AnalysisRead)
def get_analysis(analysis_id: uuid.UUID, db: Session = Depends(get_db)) -> Analysis:
    """Look up one analysis by id — findings and raw agent output included."""
    analysis = db.get(Analysis, analysis_id)
    if analysis is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
    return analysis


@router.get("/analyses", response_model=list[AnalysisSummary])
def list_analyses(project_id: uuid.UUID | None = None, db: Session = Depends(get_db)) -> list[Analysis]:
    """Newest-first analysis history, optionally narrowed down to one project."""
    stmt = select(Analysis).order_by(Analysis.created_at.desc())
    if project_id is not None:
        stmt = stmt.where(Analysis.project_id == project_id)
    return list(db.scalars(stmt))
