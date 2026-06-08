"""Plays the role of an app-sec reviewer doing a pre-build threat pass: where's
auth, who's allowed to do what, how is sensitive data handled, and what does the
spec quietly assume will "just be secure" without saying how.
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from app.agents.base import BaseAgent
from app.agents.prompts import SECURITY_AGENT_SYSTEM_PROMPT, SECURITY_AGENT_USER_PROMPT_TEMPLATE
from app.schemas.agent_outputs import SecurityAgentOutput


class SecurityAgent(BaseAgent):
    name = "security_agent"
    knowledge_sources = ["OWASP Top 10", "Security Design Principles"]

    def grounding_query(self, document_text: str) -> str:
        return (
            "authentication authorization sensitive data protection security best practices "
            "OWASP risks for web application specifications"
        )

    def build_system_prompt(self) -> str:
        return SECURITY_AGENT_SYSTEM_PROMPT

    def build_user_prompt(self, document_text: str, grounded_knowledge: str) -> str:
        return SECURITY_AGENT_USER_PROMPT_TEMPLATE.format(
            grounded_knowledge=grounded_knowledge,
            document_text=document_text,
        )

    def output_schema(self) -> type[BaseModel]:
        return SecurityAgentOutput

    def offline_fallback(self, document_text: str) -> dict[str, Any]:
        return {
            "critical_security_risks": [
                {
                    "finding": "No authentication mechanism is specified for sensitive operations.",
                    "evidence": "The specification describes account and payment-related features but "
                    "never states how a user's identity is verified before granting access to them.",
                    "reasoning": "Per OWASP A07 (Identification and Authentication Failures), systems "
                    "that do not explicitly define authentication tend to default to weak or absent "
                    "verification, which attackers exploit via credential stuffing or session hijacking.",
                    "impact": "Unauthorized account access, data breach, and potential financial loss "
                    "for users and the organization.",
                    "recommendation": "Specify a concrete authentication scheme (e.g. OAuth2/OIDC with "
                    "MFA for sensitive actions) and require it explicitly for every protected endpoint.",
                    "confidence": 0.75,
                }
            ],
            "high_risks": [
                {
                    "finding": "Sensitive data handling is unspecified.",
                    "evidence": "The document references storing user information but does not state "
                    "whether it is encrypted at rest, in transit, or who is authorized to access it.",
                    "reasoning": "Per OWASP A02 (Cryptographic Failures) and the principle of defense in "
                    "depth, unspecified data handling tends to be implemented inconsistently and insecurely.",
                    "impact": "Exposure of personally identifiable information in the event of a breach, "
                    "and potential regulatory penalties.",
                    "recommendation": "Classify data by sensitivity and mandate encryption at rest and in "
                    "transit (TLS 1.2+, AES-256) for any PII or credential data.",
                    "confidence": 0.65,
                },
                {
                    "finding": "Authorization model (who can do what) is not defined.",
                    "evidence": "Multiple user-facing actions are described without specifying which "
                    "roles or permissions are required to perform them.",
                    "reasoning": "Per OWASP A01 (Broken Access Control), absent authorization "
                    "specifications routinely lead to implementations that check authentication but "
                    "skip per-resource authorization checks.",
                    "impact": "Privilege escalation and unauthorized access to other users' data or "
                    "administrative functionality.",
                    "recommendation": "Define an explicit role/permission matrix and require server-side "
                    "authorization checks on every state-changing endpoint.",
                    "confidence": 0.65,
                },
            ],
            "recommendations": [
                "Adopt the principle of least privilege for every service account and user role.",
                "Add structured security logging for authentication and authorization failures (OWASP A09).",
                "Run threat modeling before implementation begins, not after a security incident.",
            ],
        }
