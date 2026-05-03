"""Output channels: Telegram digest + Hermes kanban + console."""

from __future__ import annotations

import logging
import sqlite3
import textwrap
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import httpx

log = logging.getLogger("alphascout.notifier")


# ---------------------------------------------------------------------------
# Telegram
# ---------------------------------------------------------------------------

class TelegramNotifier:
    def __init__(self, bot_token: str, chat_id: str):
        self.bot_token = bot_token
        self.chat_id = chat_id

    def send(self, text: str, *, disable_preview: bool = True) -> bool:
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": text,
            "parse_mode": "Markdown",
            "disable_web_page_preview": disable_preview,
        }
        try:
            with httpx.Client(timeout=15.0) as c:
                r = c.post(url, json=payload)
                r.raise_for_status()
                return True
        except Exception as e:
            log.warning("telegram send failed: %s", e)
            return False


def format_digest_md(items: Iterable[dict[str, Any]], title: str = "🪂 AlphaScout Digest") -> str:
    """Render top opportunities as a Markdown digest for Telegram."""
    lines = [f"*{title}*", ""]
    for i, op in enumerate(items, start=1):
        score = op.get("score", 0.0)
        cat = op.get("category", "other")
        chains = op.get("chains") or []
        chains_s = ", ".join(chains) if chains else "—"
        deadline = op.get("deadline") or "—"
        title_t = (op.get("title") or "").replace("*", "").replace("_", "")[:120]
        url = op.get("source_url") or ""
        lines.append(f"{i}. [{title_t}]({url})")
        lines.append(f"   _{cat}_ · score `{score:.2f}` · chains: {chains_s} · deadline: {deadline}")
        actions = op.get("actions") or []
        if actions:
            lines.append("   Actions:")
            for a in actions[:4]:
                lines.append(f"   • {a[:200]}")
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Hermes kanban integration
# ---------------------------------------------------------------------------

@dataclass
class KanbanCard:
    title: str
    body: str
    column: str = "Inbox"
    tags: list[str] | None = None


def push_to_kanban(db_path: Path, card: KanbanCard) -> bool:
    """Insert a card into Hermes' kanban DB. Schema introspected at runtime so
    we don't break if Hermes evolves the table layout."""
    if not db_path.exists():
        log.info("kanban db not found at %s — skipping", db_path)
        return False
    try:
        conn = sqlite3.connect(db_path)
        try:
            cur = conn.cursor()
            cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = {row[0] for row in cur.fetchall()}
            # Hermes' default kanban schema uses a 'cards' (or 'tasks') table.
            target = "cards" if "cards" in tables else (
                "tasks" if "tasks" in tables else None
            )
            if not target:
                log.info("no cards/tasks table in kanban db — skipping")
                return False
            # Introspect columns
            cur.execute(f"PRAGMA table_info({target})")
            cols = {row[1] for row in cur.fetchall()}
            now = int(time.time())
            if "title" in cols and "body" in cols:
                fields = ["title", "body"]
                values: list[Any] = [card.title[:200], card.body]
                if "column" in cols:
                    fields.append("column")
                    values.append(card.column)
                if "created_at" in cols:
                    fields.append("created_at")
                    values.append(now)
                if "tags" in cols and card.tags:
                    fields.append("tags")
                    values.append(",".join(card.tags))
                placeholders = ",".join("?" * len(values))
                cur.execute(
                    f"INSERT INTO {target} ({','.join(fields)}) VALUES ({placeholders})",
                    values,
                )
                conn.commit()
                return True
            log.info("kanban table %s has no title/body columns — skipping", target)
            return False
        finally:
            conn.close()
    except Exception as e:
        log.warning("kanban push failed: %s", e)
        return False


def opportunities_to_card(items: list[dict[str, Any]]) -> KanbanCard:
    """Bundle a digest into a single kanban card."""
    title = f"AlphaScout digest — {time.strftime('%Y-%m-%d')} ({len(items)} ops)"
    body_md = format_digest_md(items, title="AlphaScout Digest")
    return KanbanCard(title=title, body=body_md, column="Inbox", tags=["alphascout", "alpha"])
