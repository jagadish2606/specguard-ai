"""Pydantic schemas for Analysis resources."""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.analysis import AnalysisStatus
from app.schemas.finding import FindingRead


class AnalysisRequest(BaseModel):
    """Payload to trigger a new multi-agent analysis run for a document."""

    document_id: uuid.UUID


class AnalysisSummary(BaseModel):
    """Lightweight representation used in list views (analysis history)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    document_id: uuid.UUID
    status: AnalysisStatus
    overall_risk_score: float | None
    confidence_score: float | None
    created_at: datetime


class AnalysisRead(BaseModel):
    """Full representation including the executive summary, raw agent outputs, and findings."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    document_id: uuid.UUID
    status: AnalysisStatus
    overall_risk_score: float | None
    confidence_score: float | None
    executive_summary: str | None
    error_message: str | None

    requirement_agent_output: dict | None
    security_agent_output: dict | None
    scalability_agent_output: dict | None
    judge_agent_output: dict | None

    findings: list[FindingRead] = []

    created_at: datetime
    updated_at: datetime
