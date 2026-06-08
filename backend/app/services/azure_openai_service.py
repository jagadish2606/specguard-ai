"""Thin wrapper around the Azure OpenAI client that all four agents call through.

Microsoft Foundry's chat models speak the Azure OpenAI protocol, so the
official `openai` SDK's Azure client is all we need here — no separate Foundry
SDK required. Putting the wrapper in one spot means retries, JSON-mode
enforcement, and "are credentials even configured" checks only have to be
written once instead of copy-pasted into every agent.
"""
from __future__ import annotations

import json
import logging
from typing import Any

from openai import AsyncAzureOpenAI
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.config import settings
from app.utils.exceptions import AgentExecutionError

logger = logging.getLogger(__name__)


class AzureOpenAIService:
    """Calls the chat-completions endpoint in JSON mode and hands back a parsed dict."""

    def __init__(self) -> None:
        self._configured = bool(settings.azure_openai_endpoint and settings.azure_openai_api_key)
        if self._configured:
            self._client = AsyncAzureOpenAI(
                azure_endpoint=settings.azure_openai_endpoint,
                api_key=settings.azure_openai_api_key,
                api_version=settings.azure_openai_api_version,
            )
        else:
            self._client = None
            logger.warning(
                "Azure OpenAI credentials are not configured — agents will run in offline/demo mode "
                "using deterministic stub responses."
            )

    def is_configured(self) -> bool:
        return self._configured

    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((TimeoutError, ConnectionError)),
    )
    async def get_structured_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float = 0.2,
        max_tokens: int = 4096,
    ) -> dict[str, Any]:
        """Send a system/user prompt pair, get JSON back.

        Raises AgentExecutionError on anything that goes wrong — unreachable
        endpoint, bad credentials, or a reply that isn't valid JSON. Callers
        are expected to catch this and fall back rather than propagate it.
        """
        if not self._configured:
            raise AgentExecutionError(
                "Azure OpenAI is not configured. Set AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_API_KEY."
            )

        try:
            response = await self._client.chat.completions.create(
                model=settings.azure_openai_deployment_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
                response_format={"type": "json_object"},
            )
        except Exception as exc:  # noqa: BLE001 - wrap whatever the SDK throws into our own error type
            raise AgentExecutionError(f"Azure OpenAI request failed: {exc}") from exc

        content = response.choices[0].message.content or "{}"
        try:
            return json.loads(content)
        except json.JSONDecodeError as exc:
            raise AgentExecutionError(f"Azure OpenAI returned non-JSON content: {exc}") from exc


azure_openai_service = AzureOpenAIService()
