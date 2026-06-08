"""Looks at the spec the way a systems architect would on day one: does the stated
(or implied) scale match the architecture described to support it, where would it
fall over first, and what happens to users when that piece goes down.
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from app.agents.base import BaseAgent
from app.agents.prompts import (
    SCALABILITY_AGENT_SYSTEM_PROMPT,
    SCALABILITY_AGENT_USER_PROMPT_TEMPLATE,
)
from app.schemas.agent_outputs import ScalabilityAgentOutput


class ScalabilityAgent(BaseAgent):
    name = "scalability_agent"
    knowledge_sources = ["Scalability Best Practices", "Software Architecture Patterns"]

    def grounding_query(self, document_text: str) -> str:
        return (
            "scalability traffic assumptions database bottlenecks single points of failure "
            "availability and high-throughput architecture best practices"
        )

    def build_system_prompt(self) -> str:
        return SCALABILITY_AGENT_SYSTEM_PROMPT

    def build_user_prompt(self, document_text: str, grounded_knowledge: str) -> str:
        return SCALABILITY_AGENT_USER_PROMPT_TEMPLATE.format(
            grounded_knowledge=grounded_knowledge,
            document_text=document_text,
        )

    def output_schema(self) -> type[BaseModel]:
        return ScalabilityAgentOutput

    def offline_fallback(self, document_text: str) -> dict[str, Any]:
        return {
            "scalability_risks": [
                {
                    "finding": "Stated user-scale target is not matched by the described data architecture.",
                    "evidence": "The specification states the system 'should support 100,000 users' "
                    "while describing a single PostgreSQL instance as the only datastore.",
                    "reasoning": "Expected write throughput and connection volume at this scale is "
                    "likely to exceed the practical capacity of a single relational database instance, "
                    "especially under concurrent writes and peak load.",
                    "impact": "Performance degradation, request queueing, and possible downtime during "
                    "peak usage windows once real users arrive at scale.",
                    "recommendation": "Introduce read replicas, connection pooling, caching for hot "
                    "reads, and consider partitioning or sharding write-heavy tables.",
                    "confidence": 0.7,
                },
                {
                    "finding": "No explicit traffic assumptions (peak QPS, payload size, growth rate) are stated.",
                    "evidence": "The document mentions a target user count but does not translate it into "
                    "concrete request-rate, payload-size, or data-growth assumptions.",
                    "reasoning": "Per scalability best practice, capacity planning must be grounded in "
                    "explicit, testable traffic assumptions; unstated assumptions are a leading cause of "
                    "production incidents because each team fills the gap differently.",
                    "impact": "Infrastructure sized incorrectly relative to actual demand, leading to "
                    "either costly over-provisioning or under-provisioned outages.",
                    "recommendation": "Document explicit peak QPS, average payload size, and expected "
                    "year-over-year growth, and size infrastructure against those numbers.",
                    "confidence": 0.6,
                },
            ],
            "availability_risks": [
                {
                    "finding": "Single point of failure in the core data tier.",
                    "evidence": "Only one database instance is described, with no mention of replicas, "
                    "failover, or backup/restore procedures.",
                    "reasoning": "A design with no redundancy in its data tier means any hardware fault, "
                    "maintenance window, or regional outage takes the entire system offline.",
                    "impact": "Extended outages, potential data loss, and breach of any implied "
                    "availability expectations from users or contracts.",
                    "recommendation": "Add a replicated, multi-zone database topology with automated "
                    "failover and a tested backup/restore runbook.",
                    "confidence": 0.65,
                }
            ],
            "recommendations": [
                "Define explicit SLAs/SLOs (e.g. 99.9% uptime) and design redundancy to meet them.",
                "Use horizontal scaling behind a load balancer for stateless application tiers.",
                "Introduce asynchronous queues to smooth traffic bursts and decouple slow operations.",
            ],
        }
