"""SQLite storage for AlphaScout opportunities + run history."""

from __future__ import annotations

import json
import sqlite3
import time
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterator, Optional


SCHEMA = """
CREATE TABLE IF NOT EXISTS opportunity (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    discovered_at   INTEGER NOT NULL,
    source          TEXT NOT NULL,
    source_url      TEXT NOT NULL UNIQUE,
    title           TEXT NOT NULL,
    summary         TEXT,
    category        TEXT,                -- airdrop | grant | testnet | early-access | other
    chains          TEXT,                -- json list
    deadline        TEXT,
    actions         TEXT,                -- json list of action steps
    score           REAL,                -- 0..1 estimated alpha
    raw             TEXT                 -- json blob with full payload
);

CREATE TABLE IF NOT EXISTS run (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at      INTEGER NOT NULL,
    finished_at     INTEGER,
    sources_used    TEXT,                -- json list
    found           INTEGER DEFAULT 0,
    saved           INTEGER DEFAULT 0,
    notes           TEXT
);

CREATE INDEX IF NOT EXISTS idx_opportunity_score ON opportunity(score DESC);
CREATE INDEX IF NOT EXISTS idx_opportunity_disc ON opportunity(discovered_at DESC);
"""


@dataclass
class Opportunity:
    title: str
    source: str
    source_url: str
    summary: str = ""
    category: str = "other"
    chains: list[str] = field(default_factory=list)
    deadline: Optional[str] = None
    actions: list[str] = field(default_factory=list)
    score: float = 0.0
    raw: dict[str, Any] = field(default_factory=dict)
    discovered_at: int = field(default_factory=lambda: int(time.time()))


class Database:
    def __init__(self, path: Path):
        self.path = path
        self._connect_and_init()

    def _connect_and_init(self) -> None:
        with self._cursor() as cur:
            cur.executescript(SCHEMA)

    @contextmanager
    def _cursor(self) -> Iterator[sqlite3.Cursor]:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            cur = conn.cursor()
            yield cur
            conn.commit()
        finally:
            conn.close()

    def upsert_opportunity(self, op: Opportunity) -> bool:
        """Insert opportunity. Returns True if newly inserted, False if dup."""
        with self._cursor() as cur:
            try:
                cur.execute(
                    """
                    INSERT INTO opportunity (
                        discovered_at, source, source_url, title, summary,
                        category, chains, deadline, actions, score, raw
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        op.discovered_at,
                        op.source,
                        op.source_url,
                        op.title,
                        op.summary,
                        op.category,
                        json.dumps(op.chains),
                        op.deadline,
                        json.dumps(op.actions),
                        op.score,
                        json.dumps(op.raw),
                    ),
                )
                return True
            except sqlite3.IntegrityError:
                return False

    def list_recent(self, limit: int = 25, min_score: float = 0.0) -> list[dict[str, Any]]:
        with self._cursor() as cur:
            cur.execute(
                """
                SELECT * FROM opportunity
                WHERE score >= ?
                ORDER BY discovered_at DESC LIMIT ?
                """,
                (min_score, limit),
            )
            rows = [dict(r) for r in cur.fetchall()]
        for r in rows:
            r["chains"] = json.loads(r.get("chains") or "[]")
            r["actions"] = json.loads(r.get("actions") or "[]")
            try:
                r["raw"] = json.loads(r.get("raw") or "{}")
            except Exception:
                r["raw"] = {}
        return rows

    def start_run(self, sources_used: list[str]) -> int:
        with self._cursor() as cur:
            cur.execute(
                "INSERT INTO run (started_at, sources_used) VALUES (?, ?)",
                (int(time.time()), json.dumps(sources_used)),
            )
            return int(cur.lastrowid)

    def finish_run(self, run_id: int, found: int, saved: int, notes: str = "") -> None:
        with self._cursor() as cur:
            cur.execute(
                """UPDATE run SET finished_at = ?, found = ?, saved = ?, notes = ?
                   WHERE id = ?""",
                (int(time.time()), found, saved, notes, run_id),
            )
