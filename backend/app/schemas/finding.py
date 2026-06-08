"""Pydantic schemas for Finding resources — the explainable reasoning unit."""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.finding import FindingCategory, FindingSeverity


class FindingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    category: FindingCategory
    severity: FindingSeverity
    source_agent: str
    title: str
    evidence: str | None
    reasoning: str | None
    impact: str | None
    recommendation: str | None
    confidence: float
    created_at: datetime
