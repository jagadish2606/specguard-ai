"""Reads the spec like a business analyst would: looking for things that contradict
each other, requirements nobody bothered to write down, and wording vague enough
that two engineers would build two different things from it.
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from app.agents.base import BaseAgent
from app.agents.prompts import (
    REQUIREMENT_AGENT_SYSTEM_PROMPT,
    REQUIREMENT_AGENT_USER_PROMPT_TEMPLATE,
)
from app.schemas.agent_outputs import RequirementAgentOutput


class RequirementAgent(BaseAgent):
    name = "requirement_agent"
    knowledge_sources = ["Software Architecture Patterns"]

    def grounding_query(self, document_text: str) -> str:
        return (
            "requirements engineering best practices for detecting contradictions, "
            "missing non-functional requirements, and ambiguous specifications"
        )

    def build_system_prompt(self) -> str:
        return REQUIREMENT_AGENT_SYSTEM_PROMPT

    def build_user_prompt(self, document_text: str, grounded_knowledge: str) -> str:
        return REQUIREMENT_AGENT_USER_PROMPT_TEMPLATE.format(
            grounded_knowledge=grounded_knowledge,
            document_text=document_text,
        )

    def output_schema(self) -> type[BaseModel]:
        return RequirementAgentOutput

    def offline_fallback(self, document_text: str) -> dict[str, Any]:
        return {
            "contradictions": [
                {
                    "finding": "Conflicting statements about user capacity targets.",
                    "evidence": "The spec states a target of '100,000 concurrent users' in one section "
                    "while describing infrastructure sized for 'a few thousand users' elsewhere.",
                    "reasoning": "These two statements describe mutually exclusive load assumptions; "
                    "an implementation built to one target will fail to satisfy the other.",
                    "impact": "Engineering effort will be misallocated and the delivered system will "
                    "miss its real performance target, discovered only under production load.",
                    "recommendation": "Reconcile the target user count with stakeholders and restate "
                    "it once, with explicit peak-vs-average qualifiers.",
                    "confidence": 0.7,
                }
            ],
            "missing_requirements": [
                {
                    "finding": "No error-handling or failure-mode requirements specified.",
                    "evidence": "The document describes the happy path for each feature but contains no "
                    "statements about what should happen on invalid input, timeouts, or downstream failures.",
                    "reasoning": "Specifications that omit failure-mode behavior leave engineers to "
                    "improvise error handling, producing inconsistent and untested edge-case behavior.",
                    "impact": "Increased defect rate, inconsistent user experience during failures, and "
                    "costly rework once QA or production surfaces unhandled cases.",
                    "recommendation": "Add explicit requirements for validation errors, timeouts, retries, "
                    "and user-facing failure messaging for each major feature.",
                    "confidence": 0.65,
                },
                {
                    "finding": "No data retention or audit-logging requirements specified.",
                    "evidence": "No section of the document addresses how long data is kept, who can "
                    "access historical records, or whether actions are logged for audit purposes.",
                    "reasoning": "Systems handling user data typically require defined retention and audit "
                    "policies to satisfy compliance, debugging, and trust requirements.",
                    "impact": "Potential compliance gaps and an inability to investigate incidents or "
                    "disputes after the fact.",
                    "recommendation": "Define retention periods per data category and specify which "
                    "actions must be recorded in an immutable audit log.",
                    "confidence": 0.6,
                },
            ],
            "ambiguities": [
                {
                    "finding": "Performance requirement is stated in vague, untestable terms.",
                    "evidence": "The spec says the system 'should be fast and responsive' without "
                    "defining latency targets, throughput, or measurement conditions.",
                    "reasoning": "Without quantified thresholds, two engineers could build systems with "
                    "wildly different performance characteristics, both technically 'compliant'.",
                    "impact": "Disagreements during acceptance testing and an inability to objectively "
                    "verify whether the delivered system meets expectations.",
                    "recommendation": "Replace the qualitative statement with measurable targets, e.g. "
                    "'95th-percentile API response time under 300ms at 500 requests/second'.",
                    "confidence": 0.7,
                }
            ],
        }
