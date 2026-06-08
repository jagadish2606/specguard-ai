"""Shared base class for the four SpecGuard reasoning agents.

Every concrete agent is really just a bundle of config: a name, a Foundry IQ
query + knowledge sources to ground itself in, prompt builders, an output
schema, and a fallback for when there's no LLM to talk to. The actual run
loop — go fetch grounding, ask the model, validate what comes back, and fall
back if anything goes sideways — lives here so we only have to get it right
once.
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel

from app.services.azure_openai_service import azure_openai_service
from app.services.foundry_iq_service import foundry_iq_client
from app.utils.exceptions import AgentExecutionError

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Owns the retrieve -> reason -> validate loop; subclasses just fill in the blanks."""

    name: str
    knowledge_sources: list[str]

    def __init__(self) -> None:
        if not getattr(self, "name", None):
            raise NotImplementedError("Concrete agents must define a `name`.")

    # Each concrete agent fills these in — they're the only bits that differ
    # between, say, the security reviewer and the scalability reviewer.
    @abstractmethod
    def grounding_query(self, document_text: str) -> str:
        """The search query we hand to Foundry IQ to fetch relevant grounding passages."""

    @abstractmethod
    def build_system_prompt(self) -> str:
        """The system prompt describing this agent's role and the JSON shape it must return."""

    @abstractmethod
    def build_user_prompt(self, document_text: str, grounded_knowledge: str) -> str:
        """The user prompt — the spec text plus whatever grounding context we found."""

    @abstractmethod
    def output_schema(self) -> type[BaseModel]:
        """Pydantic model the model's JSON reply has to satisfy."""

    @abstractmethod
    def offline_fallback(self, document_text: str) -> dict[str, Any]:
        """Canned response used when there's no LLM to call (keeps the demo runnable)."""

    async def run(self, document_text: str) -> dict[str, Any]:
        """Ground, reason, validate — and fall back gracefully if any step can't complete."""
        grounding_passages = await foundry_iq_client.retrieve(
            query=self.grounding_query(document_text),
            sources=self.knowledge_sources,
        )
        grounded_knowledge = foundry_iq_client.format_for_prompt(grounding_passages)

        if not azure_openai_service.is_configured():
            logger.info("[%s] Azure OpenAI not configured — using offline fallback.", self.name)
            return self._validated(self.offline_fallback(document_text))

        try:
            raw_output = await azure_openai_service.get_structured_completion(
                system_prompt=self.build_system_prompt(),
                user_prompt=self.build_user_prompt(document_text, grounded_knowledge),
            )
            return self._validated(raw_output)
        except AgentExecutionError as exc:
            logger.warning("[%s] LLM reasoning failed (%s) — using offline fallback.", self.name, exc)
            return self._validated(self.offline_fallback(document_text))

    def _validated(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Run `payload` through the schema; if it doesn't fit, fall back rather than blow up."""
        try:
            model = self.output_schema().model_validate(payload)
        except Exception as exc:  # noqa: BLE001 - a malformed LLM reply shouldn't kill the run
            logger.warning("[%s] Output failed schema validation (%s) — using offline fallback.", self.name, exc)
            model = self.output_schema().model_validate(self.offline_fallback(""))
        return model.model_dump()
