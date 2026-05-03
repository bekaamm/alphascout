"""High-level pipeline: collect → triage → analyze → store → notify."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .analyzer import Analyzer, DeepResult, TriageResult
from .config import Config
from .db import Database, Opportunity
from .notifier import (
    TelegramNotifier,
    format_digest_md,
    KanbanCard,
    opportunities_to_card,
    push_to_kanban,
)
from .reader import JinaReader
from .search import TavilyClient, discover
from .sources import RawItem, collect

log = logging.getLogger("alphascout.pipeline")


@dataclass
class RunStats:
    sources_used: list[str]
    raw_count: int = 0
    triage_kept: int = 0
    saved: int = 0
    failed_analyze: int = 0


def _to_raw_items_from_search(results: list[dict[str, Any]]) -> list[RawItem]:
    out: list[RawItem] = []
    for r in results:
        out.append(RawItem(
            title=r.get("title", "")[:300],
            url=r.get("url", ""),
            source=f"tavily:{r.get('_query','')}",
            summary=(r.get("content") or "")[:1000],
        ))
    return out


def run_pipeline(
    cfg: Config,
    *,
    use_search: bool = True,
    use_rss: bool = True,
    max_to_analyze: int = 12,
    fetch_pages: bool = True,
    min_score_save: float = 0.0,
    digest_top_k: int = 8,
    dry_run: bool = False,
) -> tuple[RunStats, list[dict[str, Any]]]:
    """Run a full discovery sweep. Returns stats + the digest items.

    `dry_run=True` prevents notifications + DB writes (still does LLM calls).
    """
    if not cfg.has_llm:
        raise RuntimeError(
            "XIAOMI_API_KEY is not set. AlphaScout needs Mimo to reason. "
            "Sign up at https://platform.xiaomimimo.com/ and set XIAOMI_API_KEY."
        )

    sources_used: list[str] = []
    raw_items: list[RawItem] = []

    if use_rss:
        sources_used.append("rss")
        raw_items.extend(collect(only=["rss"]))

    if use_search and cfg.has_search:
        sources_used.append("tavily")
        client = TavilyClient(cfg.tavily_api_key or "")
        results = discover(client)
        raw_items.extend(_to_raw_items_from_search(results))

    # Dedup
    by_url: dict[str, RawItem] = {}
    for it in raw_items:
        if it.url and it.url not in by_url:
            by_url[it.url] = it
    raw_items = list(by_url.values())
    stats = RunStats(sources_used=sources_used, raw_count=len(raw_items))
    log.info("pipeline: %d raw items collected", stats.raw_count)

    db = Database(cfg.db_path)
    run_id = db.start_run(sources_used) if not dry_run else -1

    analyzer = Analyzer(
        api_key=cfg.xiaomi_api_key or "",
        base_url=cfg.xiaomi_base_url,
        triage_model=cfg.xiaomi_triage_model,
        deep_model=cfg.xiaomi_default_model,
    )
    reader = JinaReader(api_key=cfg.jina_api_key) if cfg.has_reader else None

    # Triage
    triaged: list[tuple[RawItem, TriageResult]] = []
    for it in raw_items:
        if not it.title:
            continue
        tri = analyzer.triage(it.title, it.source, it.summary)
        if tri.keep:
            triaged.append((it, tri))
        if len(triaged) >= max_to_analyze:
            break  # cap to keep cost predictable
    stats.triage_kept = len(triaged)
    log.info("pipeline: %d items kept after triage", stats.triage_kept)

    # Deep analyze
    digest: list[dict[str, Any]] = []
    for it, tri in triaged:
        page_text = ""
        if fetch_pages and reader:
            page_text = reader.safe_read(it.url, max_chars=6000)
        deep: DeepResult | None = analyzer.analyze(
            title=it.title,
            source_url=it.url,
            snippet=it.summary,
            page_text=page_text,
        )
        if not deep:
            stats.failed_analyze += 1
            continue
        op = Opportunity(
            title=deep.title or it.title,
            source=it.source,
            source_url=it.url,
            summary=deep.summary,
            category=deep.category or tri.category,
            chains=deep.chains,
            deadline=deep.deadline,
            actions=deep.actions,
            score=deep.score,
            raw={"triage_reason": tri.reason, "risks": deep.risks},
        )
        if not dry_run and op.score >= min_score_save:
            if db.upsert_opportunity(op):
                stats.saved += 1
        digest.append({
            "title": op.title,
            "source_url": op.source_url,
            "category": op.category,
            "chains": op.chains,
            "deadline": op.deadline,
            "actions": op.actions,
            "score": op.score,
        })

    # Sort + truncate digest
    digest.sort(key=lambda d: d.get("score", 0), reverse=True)
    digest = digest[:digest_top_k]

    if not dry_run:
        db.finish_run(run_id, found=len(triaged), saved=stats.saved,
                       notes=f"raw={stats.raw_count} kept={stats.triage_kept}")

    # Notify
    if not dry_run and digest and cfg.has_telegram:
        msg = format_digest_md(digest)
        TelegramNotifier(cfg.telegram_bot_token or "",
                         cfg.telegram_chat_id or "").send(msg)
    if not dry_run and digest and cfg.hermes_kanban_db:
        kbpath = Path(cfg.hermes_kanban_db).expanduser()
        push_to_kanban(kbpath, opportunities_to_card(digest))

    return stats, digest
