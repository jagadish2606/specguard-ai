"""The judge — reads what the three specialists found and renders a verdict.

It doesn't touch the spec or Foundry IQ directly; by the time it runs, the
requirement/security/scalability agents have already done the legwork. Its
only job is to weigh their combined findings, rank what matters most, and put
a single risk score and summary in front of the user — basically the
chairperson role on the review board.
"""
from __future__ import annotations

import json
import logging
from typing import Any

from pydantic import BaseModel

from app.agents.prompts import JUDGE_AGENT_SYSTEM_PROMPT, JUDGE_AGENT_USER_PROMPT_TEMPLATE
from app.schemas.agent_outputs import JudgeAgentOutput
from app.services.azure_openai_service import azure_openai_service
from app.utils.exceptions import AgentExecutionError

logger = logging.getLogger(__name__)

# Roughly how much each severity level should move the needle when we're
# computing a risk score by hand (offline mode, no LLM to ask).
_SEVERITY_WEIGHTS = {"critical": 12.0, "high": 6.0}


class JudgeAgent:
    name = "judge_agent"

    async def run(
        self,
        requirement_output: dict[str, Any],
        security_output: dict[str, Any],
        scalability_output: dict[str, Any],
    ) -> dict[str, Any]:
        """Combine the specialist outputs into one risk score, summary, and shortlist."""
        if not azure_openai_service.is_configured():
            logger.info("[%s] Azure OpenAI not configured — using offline synthesis fallback.", self.name)
            return self._validated(
                self._offline_fallback(requirement_output, security_output, scalability_output)
            )

        try:
            raw_output = await azure_openai_service.get_structured_completion(
                system_prompt=JUDGE_AGENT_SYSTEM_PROMPT,
                user_prompt=JUDGE_AGENT_USER_PROMPT_TEMPLATE.format(
                    requirement_output=json.dumps(requirement_output, indent=2),
                    security_output=json.dumps(security_output, indent=2),
                    scalability_output=json.dumps(scalability_output, indent=2),
                ),
            )
            return self._validated(raw_output)
        except AgentExecutionError as exc:
            logger.warning("[%s] LLM synthesis failed (%s) — using offline fallback.", self.name, exc)
            return self._validated(
                self._offline_fallback(requirement_output, security_output, scalability_output)
            )

    def _validated(self, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            model = JudgeAgentOutput.model_validate(payload)
        except Exception as exc:  # noqa: BLE001 - bad LLM output shouldn't crash the run, just degrade
            logger.warning("[%s] Output failed schema validation (%s) — using minimal fallback.", self.name, exc)
            model = JudgeAgentOutput.model_validate(
                {
                    "overall_risk_score": 50.0,
                    "confidence_score": 0.3,
                    "critical_findings": [],
                    "high_findings": [],
                    "summary": "The Judge Agent could not produce a validated synthesis; manual review is recommended.",
                }
            )
        return model.model_dump()

    def _offline_fallback(
        self,
        requirement_output: dict[str, Any],
        security_output: dict[str, Any],
        scalability_output: dict[str, Any],
    ) -> dict[str, Any]:
        """No LLM available, so just bucket and weigh what the specialists already found."""
        critical: list[dict[str, Any]] = []
        high: list[dict[str, Any]] = []

        # Security agent already splits its findings into critical/high — keep that.
        critical.extend(security_output.get("critical_security_risks", []))
        high.extend(security_output.get("high_risks", []))

        # An outage tends to hurt more than a slowdown, so availability risks
        # get bumped to critical while general scalability risks stay high.
        critical.extend(scalability_output.get("availability_risks", []))
        high.extend(scalability_output.get("scalability_risks", []))

        # Contradictions block a coherent build, so they count as high on their
        # own; missing requirements and ambiguities only make the cut if the
        # requirement agent was reasonably confident about them.
        for block in requirement_output.get("contradictions", []):
            high.append(block)
        for block in requirement_output.get("missing_requirements", []) + requirement_output.get("ambiguities", []):
            if block.get("confidence", 0) >= 0.65:
                high.append(block)

        overall_risk_score = self._score(critical, high)
        confidence_score = self._confidence(critical + high)

        return {
            "overall_risk_score": overall_risk_score,
            "confidence_score": confidence_score,
            "critical_findings": critical[:8],
            "high_findings": high[:10],
            "summary": self._summary(overall_risk_score, len(critical), len(high)),
        }

    @staticmethod
    def _score(critical: list[dict[str, Any]], high: list[dict[str, Any]]) -> float:
        raw = (
            len(critical) * _SEVERITY_WEIGHTS["critical"]
            + len(high) * _SEVERITY_WEIGHTS["high"]
        )
        return round(min(raw, 100.0), 1)

    @staticmethod
    def _confidence(findings: list[dict[str, Any]]) -> float:
        if not findings:
            return 0.4
        scores = [float(f.get("confidence", 0.5)) for f in findings]
        return round(sum(scores) / len(scores), 2)

    @staticmethod
    def _summary(overall_risk_score: float, critical_count: int, high_count: int) -> str:
        if overall_risk_score >= 70:
            verdict = "This specification carries severe risk and should not move into development without revision."
        elif overall_risk_score >= 40:
            verdict = "This specification carries meaningful risk; targeted revisions are recommended before development begins."
        else:
            verdict = "This specification is broadly sound, with a small number of issues worth addressing."

        return (
            f"{verdict} The Design Review Board identified {critical_count} critical and {high_count} "
            f"high-severity finding(s) spanning requirements, security, and scalability. Addressing the "
            f"critical findings first will materially reduce the cost and risk of the implementation phase."
        )
