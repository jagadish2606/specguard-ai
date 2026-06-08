"""The JSON shapes each agent has to produce, doing double duty as contract and validator.

We tell the model "your reply must look like this" in the prompt, and then
use these exact same Pydantic models to check that what comes back actually
does. If it doesn't — malformed JSON, missing field, whatever — validation
fails and the caller falls back to a canned response instead of shipping
garbage to the frontend.
"""
from __future__ import annotations

from pydantic import BaseModel, Field


class ReasoningBlock(BaseModel):
    """The atomic explainable-reasoning unit: finding, evidence, reasoning, impact, recommendation."""

    finding: str = Field(..., description="A short, specific statement of the issue.")
    evidence: str = Field(..., description="The exact requirement/spec text (or absence of it) that supports this finding.")
    reasoning: str = Field(..., description="Why this is a problem — the chain of logic connecting evidence to risk.")
    impact: str = Field(..., description="The concrete consequence if this is left unaddressed.")
    recommendation: str = Field(..., description="A specific, actionable fix or mitigation.")
    confidence: float = Field(..., ge=0, le=1, description="Agent's confidence in this finding, 0.0-1.0.")


# ---------------------------------------------------------------------------
# 1. Requirement Agent
# ---------------------------------------------------------------------------
class RequirementAgentOutput(BaseModel):
    contradictions: list[ReasoningBlock] = Field(default_factory=list)
    missing_requirements: list[ReasoningBlock] = Field(default_factory=list)
    ambiguities: list[ReasoningBlock] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# 2. Security Agent
# ---------------------------------------------------------------------------
class SecurityAgentOutput(BaseModel):
    critical_security_risks: list[ReasoningBlock] = Field(default_factory=list)
    high_risks: list[ReasoningBlock] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# 3. Scalability Agent
# ---------------------------------------------------------------------------
class ScalabilityAgentOutput(BaseModel):
    scalability_risks: list[ReasoningBlock] = Field(default_factory=list)
    availability_risks: list[ReasoningBlock] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# 4. Judge Agent
# ---------------------------------------------------------------------------
class JudgeAgentOutput(BaseModel):
    overall_risk_score: float = Field(..., ge=0, le=100, description="Aggregate risk score, 0 (safe) - 100 (severe).")
    confidence_score: float = Field(..., ge=0, le=1, description="Judge's confidence in the overall assessment.")
    critical_findings: list[ReasoningBlock] = Field(default_factory=list)
    high_findings: list[ReasoningBlock] = Field(default_factory=list)
    summary: str = Field(..., description="Executive summary of the design review, written for stakeholders.")
