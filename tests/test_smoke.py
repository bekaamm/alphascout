"""Basic smoke tests — verify modules import and construct without errors."""

from __future__ import annotations

from pathlib import Path

import pytest


def test_imports() -> None:
    """All public modules must import cleanly."""
    import alphascout  # noqa: F401
    from alphascout import config, db, sources, search, reader, analyzer, notifier, pipeline, cli  # noqa: F401


def test_config_loads(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """load_config() should produce a Config with DB under the expected path."""
    from alphascout.config import load_config

    monkeypatch.setenv("ALPHASCOUT_DB", str(tmp_path / "test.db"))
    monkeypatch.setenv("XIAOMI_API_KEY", "sk-test-xxx")
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-test-xxx")
    cfg = load_config()
    assert cfg.has_llm is True
    assert cfg.has_search is True
    assert str(cfg.db_path) == str(tmp_path / "test.db")


def test_db_schema(tmp_path: Path) -> None:
    """Database schema should initialize and support upsert + dedupe."""
    from alphascout.db import Database, Opportunity

    db = Database(tmp_path / "state.db")
    op = Opportunity(
        title="Example airdrop",
        source="rss:test",
        source_url="https://example.com/ep1",
        summary="Just an example",
        category="airdrop",
        chains=["Ethereum"],
        deadline="2026-06-01",
        actions=["Connect wallet", "Bridge 0.01 ETH"],
        score=0.42,
    )
    assert db.upsert_opportunity(op) is True
    # Duplicate URL should return False (no re-insert)
    assert db.upsert_opportunity(op) is False
    rows = db.list_recent(limit=10)
    assert len(rows) == 1
    assert rows[0]["title"] == "Example airdrop"
    assert rows[0]["chains"] == ["Ethereum"]


def test_digest_format() -> None:
    """Telegram digest format renders top items in Markdown."""
    from alphascout.notifier import format_digest_md

    md = format_digest_md([{
        "title": "LayerEdge testnet season 3",
        "source_url": "https://example.com/x",
        "category": "testnet",
        "chains": ["Ethereum"],
        "deadline": "2026-05-21",
        "actions": ["Connect wallet", "Bridge 0.05 ETH"],
        "score": 0.78,
    }])
    assert "AlphaScout" in md
    assert "LayerEdge" in md
    assert "score `0.78`" in md
    assert "Connect wallet" in md


def test_triage_json_extractor() -> None:
    """_extract_json should parse strict and code-fenced JSON outputs."""
    from alphascout.analyzer import _extract_json

    assert _extract_json('{"keep": true, "category": "airdrop", "reason": "ok"}')["keep"] is True
    assert _extract_json('```json\n{"keep": false, "category": "other"}\n```')["keep"] is False
    assert _extract_json('garbage') == {}
