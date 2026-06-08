"""Fetches grounding passages so agents reason from real practice, not vibes.

Before an agent writes up a finding, it asks Foundry IQ for a handful of
relevant passages from curated sources (OWASP, architecture patterns, etc.)
and cites them — that's what turns "this seems risky" into "this is risky,
and here's the established guidance it violates."

Foundry IQ needs a configured index to actually query, which won't always be
available (local dev, a fresh demo environment, a flaky network). Rather than
let that take down the whole pipeline, this module keeps a small curated
knowledge base on hand and quietly switches to it when the remote call isn't
an option — same four sources, just stored locally instead of indexed.
"""
from __future__ import annotations

import logging

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

# These line up with whatever sources are actually loaded into the Foundry IQ
# index — keep this list and the index contents in sync.
KNOWLEDGE_SOURCES = [
    "OWASP Top 10",
    "Software Architecture Patterns",
    "Scalability Best Practices",
    "Security Design Principles",
]

# Hand-picked passages covering the same ground as the real index, just small
# enough to ship inline. Good enough to keep the agents grounded when there's
# no live Foundry IQ to call.
_LOCAL_KNOWLEDGE_BASE: dict[str, list[str]] = {
    "OWASP Top 10": [
        "A01 Broken Access Control: enforce server-side authorization checks on every request; never trust client-supplied roles or IDs.",
        "A02 Cryptographic Failures: encrypt sensitive data at rest and in transit; avoid weak or legacy algorithms (MD5, SHA1, DES).",
        "A03 Injection: use parameterized queries / ORMs; validate and sanitize all untrusted input before it reaches an interpreter.",
        "A04 Insecure Design: threat-model early; missing rate limiting, missing MFA, and unclear trust boundaries are design-level defects, not bugs.",
        "A07 Identification and Authentication Failures: require strong password policies, MFA for sensitive operations, and protection against credential stuffing.",
        "A09 Security Logging and Monitoring Failures: log authentication, access-control, and input-validation failures with enough context to support incident response.",
    ],
    "Software Architecture Patterns": [
        "Layered architecture separates presentation, business logic, and data access to localize change and improve testability.",
        "Event-driven architecture decouples producers and consumers via message brokers, improving resilience to load spikes.",
        "CQRS separates read and write models, allowing each to scale and evolve independently under different load profiles.",
        "Circuit breaker and bulkhead patterns isolate failures so that one degraded dependency does not cascade through the system.",
        "API gateway pattern centralizes cross-cutting concerns (auth, rate limiting, routing) for distributed services.",
    ],
    "Scalability Best Practices": [
        "Horizontal scaling (stateless services behind a load balancer) generally scales further and more cheaply than vertical scaling.",
        "Read replicas and caching layers (e.g. Redis) offload read-heavy workloads from a primary database.",
        "Database partitioning/sharding distributes write load and storage across nodes once a single instance becomes a bottleneck.",
        "Asynchronous processing via queues smooths traffic bursts and decouples slow operations from request/response cycles.",
        "Capacity planning should be grounded in explicit traffic assumptions (peak QPS, payload sizes, growth rate) — unstated assumptions are a leading cause of production incidents.",
    ],
    "Security Design Principles": [
        "Principle of least privilege: every component should operate with the minimum permissions required to do its job.",
        "Defense in depth: layer independent controls (network, application, data) so that a single failure does not lead to compromise.",
        "Secure defaults: systems should be secure out of the box, requiring explicit action to reduce security rather than to enable it.",
        "Separation of duties: no single actor or component should be able to both initiate and approve a sensitive operation unchecked.",
        "Fail securely: error and exception paths must not leak sensitive information or default to an open/permissive state.",
    ],
}


class FoundryIQClient:
    """Looks up grounding passages — tries the real index first, local KB if that's not an option."""

    def __init__(self) -> None:
        self._endpoint = settings.foundry_iq_endpoint.rstrip("/")
        self._api_key = settings.foundry_iq_api_key
        self._index_name = settings.foundry_iq_index_name
        self._configured = bool(self._endpoint and self._api_key)

    def is_configured(self) -> bool:
        return self._configured

    async def retrieve(self, query: str, sources: list[str] | None = None, top_k: int = 5) -> list[dict]:
        """Get back up to `top_k` passages shaped like {"source", "passage", "score"}.

        Goes to the real Foundry IQ index when we have credentials for it; if
        that's missing or the call itself fails, quietly falls back to the
        local knowledge base so the agent still has something to ground on.
        """
        sources = sources or KNOWLEDGE_SOURCES

        if self._configured:
            try:
                return await self._retrieve_remote(query, sources, top_k)
            except Exception as exc:  # noqa: BLE001 - a flaky index shouldn't stall the whole analysis
                logger.warning("Foundry IQ retrieval failed, falling back to local knowledge base: %s", exc)

        return self._retrieve_local(query, sources, top_k)

    async def _retrieve_remote(self, query: str, sources: list[str], top_k: int) -> list[dict]:
        """Hit the Foundry IQ retrieval endpoint and normalize its response shape."""
        url = f"{self._endpoint}/knowledge/retrieve"
        payload = {
            "index": self._index_name,
            "query": query,
            "sources": sources,
            "top_k": top_k,
        }
        headers = {"Authorization": f"Bearer {self._api_key}", "Content-Type": "application/json"}

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()

        return [
            {
                "source": item.get("source", "Foundry IQ"),
                "passage": item.get("content") or item.get("passage", ""),
                "score": float(item.get("score", 0.0)),
            }
            for item in data.get("results", [])
        ]

    def _retrieve_local(self, query: str, sources: list[str], top_k: int) -> list[dict]:
        """Rank local passages by how many query words they share — crude, but good enough for grounding."""
        query_terms = {term.lower() for term in query.split() if len(term) > 3}
        scored: list[dict] = []

        for source in sources:
            for passage in _LOCAL_KNOWLEDGE_BASE.get(source, []):
                passage_terms = {term.strip(".,()").lower() for term in passage.split()}
                overlap = len(query_terms & passage_terms)
                score = overlap / max(len(query_terms), 1)
                scored.append({"source": source, "passage": passage, "score": round(score, 3)})

        scored.sort(key=lambda item: item["score"], reverse=True)
        top = [item for item in scored if item["score"] > 0][:top_k]

        # Worst case, nothing in the KB overlapped with the query terms — rather
        # than send the agent off with zero context, give it one passage per
        # source so it's still grounded in *something*.
        if not top:
            top = [
                {"source": source, "passage": _LOCAL_KNOWLEDGE_BASE[source][0], "score": 0.0}
                for source in sources
                if source in _LOCAL_KNOWLEDGE_BASE
            ][:top_k]

        return top

    @staticmethod
    def format_for_prompt(passages: list[dict]) -> str:
        """Turn retrieved passages into a numbered, source-tagged block the agent can cite from."""
        if not passages:
            return "No grounded knowledge retrieved."
        lines = []
        for idx, item in enumerate(passages, start=1):
            lines.append(f"[{idx}] ({item['source']}) {item['passage']}")
        return "\n".join(lines)


foundry_iq_client = FoundryIQClient()
