"""Simple health check — also reports whether the AI integrations are wired up."""
from __future__ import annotations

from fastapi import APIRouter

from app.config import settings
from app.services.azure_openai_service import azure_openai_service
from app.services.foundry_iq_service import foundry_iq_client

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict:
    """Are we up, and do we have real Azure OpenAI / Foundry IQ credentials or just demo mode?"""
    return {
        "status": "ok",
        "app_name": settings.app_name,
        "environment": settings.app_env,
        "azure_openai_configured": azure_openai_service.is_configured(),
        "foundry_iq_configured": foundry_iq_client.is_configured(),
    }
