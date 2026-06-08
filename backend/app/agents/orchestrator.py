"""Wires the four agents together into one reviewable analysis run.

The requirement, security, and scalability agents each read the spec
independently and ground themselves via Foundry IQ, so we kick them off
concurrently rather than waiting on one another. Once all three are back,
the judge reads their combined output and writes the final verdict.

This module is also where persistence happens — it stamps the raw agent
output onto the Analysis row and breaks each agent's findings out into their
own Finding rows so the dashboard can filter/sort them independently.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from sqlalchemy.orm import Session

from app.agents.judge_agent import JudgeAgent
from app.agents.requirement_agent import RequirementAgent
from app.agents.scalability_agent import ScalabilityAgent
from app.agents.security_agent import SecurityAgent
from app.models.analysis import Analysis, AnalysisStatus
from app.models.finding import Finding, FindingCategory, FindingSeverity

logger = logging.getLogger(__name__)

# Each specialist returns its findings grouped under different keys
# (e.g. "contradictions", "critical_security_risks") — these maps tell us
# which Finding category/severity each of those buckets should land under.
_REQUIREMENT_FINDING_MAP = {
    "contradictions": (FindingCategory.CONTRADICTION, FindingSeverity.HIGH),
    "missing_requirements": (FindingCategory.MISSING_REQUIREMENT, FindingSeverity.MEDIUM),
    "ambiguities": (FindingCategory.AMBIGUITY, FindingSeverity.LOW),
}
_SECURITY_FINDING_MAP = {
    "critical_security_risks": (FindingCategory.SECURITY, FindingSeverity.CRITICAL),
    "high_risks": (FindingCategory.SECURITY, FindingSeverity.HIGH),
}
_SCALABILITY_FINDING_MAP = {
    "scalability_risks": (FindingCategory.SCALABILITY, FindingSeverity.HIGH),
    "availability_risks": (FindingCategory.AVAILABILITY, FindingSeverity.CRITICAL),
}


class AnalysisOrchestrator:
    """Drives a single analysis run end to end: agents in, findings out."""

    def __init__(self) -> None:
        self._requirement_agent = RequirementAgent()
        self._security_agent = SecurityAgent()
        self._scalability_agent = ScalabilityAgent()
        self._judge_agent = JudgeAgent()

    async def run_analysis(self, db: Session, analysis: Analysis, document_text: str) -> Analysis:
        """Mark the run as started, work through the pipeline, and record however it ends."""
        analysis.status = AnalysisStatus.RUNNING
        db.add(analysis)
        db.commit()

        try:
            # The three specialists don't depend on each other, so let them
            # run side by side instead of one after another.
            requirement_output, security_output, scalability_output = await asyncio.gather(
                self._requirement_agent.run(document_text),
                self._security_agent.run(document_text),
                self._scalability_agent.run(document_text),
            )

            # Now hand all three sets of findings to the judge for the final call.
            judge_output = await self._judge_agent.run(requirement_output, security_output, scalability_output)

            self._persist_results(
                db,
                analysis,
                requirement_output=requirement_output,
                security_output=security_output,
                scalability_output=scalability_output,
                judge_output=judge_output,
            )
            analysis.status = AnalysisStatus.COMPLETED

        except Exception as exc:  # noqa: BLE001 - whatever broke, record it on the analysis instead of 500ing
            logger.exception("Analysis %s failed", analysis.id)
            analysis.status = AnalysisStatus.FAILED
            analysis.error_message = str(exc)

        db.add(analysis)
        db.commit()
        db.refresh(analysis)
        return analysis

    def _persist_results(
        self,
        db: Session,
        analysis: Analysis,
        *,
        requirement_output: dict[str, Any],
        security_output: dict[str, Any],
        scalability_output: dict[str, Any],
        judge_output: dict[str, Any],
    ) -> None:
        analysis.requirement_agent_output = requirement_output
        analysis.security_agent_output = security_output
        analysis.scalability_agent_output = scalability_output
        analysis.judge_agent_output = judge_output

        analysis.overall_risk_score = judge_output.get("overall_risk_score")
        analysis.confidence_score = judge_output.get("confidence_score")
        analysis.executive_summary = judge_output.get("summary")

        findings: list[Finding] = []
        findings += self._build_findings(
            analysis, requirement_output, _REQUIREMENT_FINDING_MAP, self._requirement_agent.name
        )
        findings += self._build_findings(
            analysis, security_output, _SECURITY_FINDING_MAP, self._security_agent.name
        )
        findings += self._build_findings(
            analysis, scalability_output, _SCALABILITY_FINDING_MAP, self._scalability_agent.name
        )
        # We also store the judge's own picks (its critical/high shortlist) as
        # findings in their own right, so the "board verdict" view doesn't have
        # to re-derive anything from the specialists' raw output.
        for block in judge_output.get("critical_findings", []):
            findings.append(self._finding_from_block(analysis, block, FindingCategory.IMPLEMENTATION_RISK,
                                                       FindingSeverity.CRITICAL, self._judge_agent.name))
        for block in judge_output.get("high_findings", []):
            findings.append(self._finding_from_block(analysis, block, FindingCategory.IMPLEMENTATION_RISK,
                                                       FindingSeverity.HIGH, self._judge_agent.name))

        db.add_all(findings)

    def _build_findings(
        self,
        analysis: Analysis,
        agent_output: dict[str, Any],
        mapping: dict[str, tuple[FindingCategory, FindingSeverity]],
        source_agent: str,
    ) -> list[Finding]:
        findings: list[Finding] = []
        for output_key, (category, severity) in mapping.items():
            for block in agent_output.get(output_key, []):
                findings.append(self._finding_from_block(analysis, block, category, severity, source_agent))
        return findings

    @staticmethod
    def _finding_from_block(
        analysis: Analysis,
        block: dict[str, Any],
        category: FindingCategory,
        severity: FindingSeverity,
        source_agent: str,
    ) -> Finding:
        return Finding(
            analysis_id=analysis.id,
            category=category,
            severity=severity,
            source_agent=source_agent,
            title=block.get("finding", "Untitled finding"),
            evidence=block.get("evidence"),
            reasoning=block.get("reasoning"),
            impact=block.get("impact"),
            recommendation=block.get("recommendation"),
            confidence=float(block.get("confidence", 0.5)),
        )


analysis_orchestrator = AnalysisOrchestrator()
