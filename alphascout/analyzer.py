"""LLM-driven analysis using Xiaomi MiMo (OpenAI-compatible API).

Two-stage pipeline:
  1. **Triage** (cheap model, mimo-v2-flash) — discard non-opportunities fast.
  2. **Deep analysis** (mimo-v2.5-pro) — extract structured Opportunity from
     the kept items, including category, chains, deadline, score, action steps.
"""

from __future__ import annotations

import json
import logging
import re
import textwrap
from dataclasses import dataclass
from typing import Any, Optional

from openai import OpenAI

log = logging.getLogger("alphascout.analyzer")


# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------

TRIAGE_SYSTEM = textwrap.dedent("""\
    You are a crypto-opportunity triage filter. Decide whether a candidate item
    is genuinely actionable for a sophisticated crypto user. Bias toward
    NO unless it is clearly an airdrop, grant, testnet incentive, points/quest
    program, retroactive reward, or early-access opportunity that a user can
    do something about.

    Reject: opinion pieces, market commentary, generic news, scams, recaps.

    Output STRICT JSON, nothing else, with the schema:
      {"keep": <bool>, "reason": "<short 1-line reason>",
       "category": "airdrop"|"grant"|"testnet"|"points"|"early-access"|"other"}
""")

DEEP_SYSTEM = textwrap.dedent("""\
    You are AlphaScout, an expert crypto opportunity analyst. Given a single
    candidate (title, source, optional page text), produce a structured
    assessment for an experienced user who wants to participate.

    Be ruthless about quality:
      - score = your estimate of expected value to a sophisticated user, 0..1.
        Most items should land around 0.2-0.4. Reserve >=0.7 for items that are
        explicitly confirmed by the project, time-sensitive, and easily actionable.
      - actions: 2-5 concrete, ordered steps the user must take to participate.
        Skip generic platitudes ("DYOR"). If onchain steps are required, name them.
      - chains: include all relevant chain names from the source (e.g., Ethereum,
        Solana, Base, BNB). Empty list if unclear.
      - deadline: ISO-like string ("2026-05-15") or natural phrase
        ("ends in ~10 days") or null if unknown.

    Output STRICT JSON, nothing else, schema:
      {
        "title": "<crisp 1-line restatement>",
        "summary": "<2-3 sentence neutral summary>",
        "category": "airdrop"|"grant"|"testnet"|"points"|"early-access"|"other",
        "chains": ["..."],
        "deadline": "<string or null>",
        "actions": ["step 1", "step 2", ...],
        "score": <float 0..1>,
        "risks": ["..."]
      }
""")


@dataclass
class TriageResult:
    keep: bool
    reason: str
    category: str


@dataclass
class DeepResult:
    title: str
    summary: str
    category: str
    chains: list[str]
    deadline: Optional[str]
    actions: list[str]
    score: float
    risks: list[str]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_JSON_RE = re.compile(r"\{.*\}", re.DOTALL)


def _extract_json(text: str) -> dict[str, Any]:
    """Try to coerce model output to JSON. Falls back to a minimal stub."""
    text = (text or "").strip()
    # Strip code fences if present
    if text.startswith("```"):
        text = text.strip("`")
        # remove leading "json\n"
        text = re.sub(r"^json\s*", "", text, flags=re.I)
    try:
        return json.loads(text)
    except Exception:
        m = _JSON_RE.search(text)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                pass
    return {}


# ---------------------------------------------------------------------------
# Analyzer
# ---------------------------------------------------------------------------

class Analyzer:
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.xiaomimimo.com/v1",
        triage_model: str = "mimo-v2-flash",
        deep_model: str = "mimo-v2.5-pro",
    ):
        if not api_key:
            raise ValueError("XIAOMI_API_KEY is required for Analyzer")
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.triage_model = triage_model
        self.deep_model = deep_model

    def _chat(self, model: str, system: str, user: str,
              max_tokens: int = 800, temperature: float = 0.2) -> str:
        try:
            resp = self.client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                max_tokens=max_tokens,
                temperature=temperature,
            )
            return resp.choices[0].message.content or ""
        except Exception as e:
            log.warning("LLM call (model=%s) failed: %s", model, e)
            return ""

    def triage(self, title: str, source: str, summary: str = "") -> TriageResult:
        prompt = textwrap.dedent(f"""\
            Title: {title}
            Source: {source}
            Snippet: {summary[:500]}
        """)
        raw = self._chat(self.triage_model, TRIAGE_SYSTEM, prompt, max_tokens=200)
        data = _extract_json(raw)
        return TriageResult(
            keep=bool(data.get("keep", False)),
            reason=str(data.get("reason", "")),
            category=str(data.get("category", "other")),
        )

    def analyze(self, title: str, source_url: str,
                snippet: str = "", page_text: str = "") -> Optional[DeepResult]:
        ctx_parts = [f"Candidate title: {title}", f"Source URL: {source_url}"]
        if snippet:
            ctx_parts.append(f"Snippet:\n{snippet[:1500]}")
        if page_text:
            ctx_parts.append(f"Page content (truncated):\n{page_text[:6000]}")
        user_msg = "\n\n".join(ctx_parts)

        raw = self._chat(self.deep_model, DEEP_SYSTEM, user_msg,
                         max_tokens=900, temperature=0.2)
        data = _extract_json(raw)
        if not data:
            return None
        try:
            return DeepResult(
                title=str(data.get("title", title)),
                summary=str(data.get("summary", "")),
                category=str(data.get("category", "other")),
                chains=[str(x) for x in (data.get("chains") or [])],
                deadline=(data.get("deadline") if data.get("deadline") else None),
                actions=[str(x) for x in (data.get("actions") or [])],
                score=float(data.get("score") or 0.0),
                risks=[str(x) for x in (data.get("risks") or [])],
            )
        except Exception as e:
            log.warning("failed to coerce deep result: %s | data=%s", e, data)
            return None
