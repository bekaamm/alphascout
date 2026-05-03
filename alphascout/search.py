"""Tavily search wrapper — used for live discovery of breaking opportunities."""

from __future__ import annotations

import logging
from typing import Any, Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

log = logging.getLogger("alphascout.search")

TAVILY_BASE = "https://api.tavily.com"


class TavilyClient:
    def __init__(self, api_key: str, timeout: float = 20.0):
        if not api_key:
            raise ValueError("Tavily API key is required")
        self.api_key = api_key
        self.timeout = timeout

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=8), reraise=True)
    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        body = {"api_key": self.api_key, **payload}
        with httpx.Client(timeout=self.timeout) as c:
            r = c.post(f"{TAVILY_BASE}{path}", json=body)
            r.raise_for_status()
            return r.json()

    def search(
        self,
        query: str,
        max_results: int = 10,
        topic: str = "general",
        search_depth: str = "basic",
        days: Optional[int] = None,
    ) -> list[dict[str, Any]]:
        """Return list of {title, url, content, score} dicts."""
        payload: dict[str, Any] = {
            "query": query,
            "max_results": max_results,
            "topic": topic,
            "search_depth": search_depth,
        }
        if days is not None:
            payload["days"] = days
        try:
            data = self._post("/search", payload)
        except Exception as e:
            log.warning("tavily search failed: %s", e)
            return []
        return data.get("results", []) or []


# Common queries used by AlphaScout's discovery loop
DEFAULT_QUERIES = [
    "new crypto airdrop announcement this week",
    "testnet incentive program launch this week",
    "ecosystem grant program crypto applications open",
    "early access points farming rewards crypto",
    "retroactive airdrop eligibility checker new protocol",
]


def discover(client: TavilyClient, queries: list[str] | None = None,
             max_per_query: int = 5, days: int = 7) -> list[dict[str, Any]]:
    """Run a sweep of search queries; return aggregated results (deduped by url)."""
    queries = queries or DEFAULT_QUERIES
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for q in queries:
        for r in client.search(q, max_results=max_per_query, days=days,
                               search_depth="basic"):
            url = (r.get("url") or "").strip()
            if not url or url in seen:
                continue
            seen.add(url)
            r["_query"] = q
            out.append(r)
    log.info("search discover: %d unique results across %d queries", len(out), len(queries))
    return out
