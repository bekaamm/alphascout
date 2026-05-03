"""AlphaScout command-line interface."""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path

import click
from rich.console import Console
from rich.markdown import Markdown
from rich.table import Table

from .config import load_config
from .db import Database
from .notifier import format_digest_md
from .pipeline import run_pipeline

log = logging.getLogger("alphascout.cli")
console = Console()


@click.group()
@click.version_option(package_name="alphascout")
def cli() -> None:
    """AlphaScout — autonomous crypto alpha discovery agent."""
    pass


@cli.command()
def doctor() -> None:
    """Check configuration and report what is/isn't ready."""
    cfg = load_config()
    table = Table(title="AlphaScout configuration", show_header=True, header_style="bold")
    table.add_column("Check")
    table.add_column("Status")
    table.add_column("Notes")
    rows = [
        ("Mimo (XIAOMI_API_KEY)",
         "✅ ready" if cfg.has_llm else "❌ missing",
         f"base_url={cfg.xiaomi_base_url} model={cfg.xiaomi_default_model}"),
        ("Tavily (TAVILY_API_KEY)",
         "✅ ready" if cfg.has_search else "⚠️ missing",
         "Used for live discovery search."),
        ("Jina Reader (JINA_API_KEY)",
         "✅ ready" if cfg.has_reader else "⚠️ missing",
         "Used to read full page content; agent works without it."),
        ("Telegram",
         "✅ ready" if cfg.has_telegram else "⚠️ missing",
         "Push digests via @BotFather token + chat id."),
        ("Hermes kanban",
         "✅ ready" if cfg.hermes_kanban_db else "⚠️ skipped",
         f"Set HERMES_KANBAN_DB to enable. Currently: {cfg.hermes_kanban_db or 'not set'}"),
        ("State DB",
         f"📁 {cfg.db_path}",
         "SQLite store for opportunities + run history."),
    ]
    for r in rows:
        table.add_row(*r)
    console.print(table)


@cli.command()
@click.option("--no-search", is_flag=True, help="Skip Tavily search; use RSS only.")
@click.option("--no-rss", is_flag=True, help="Skip RSS feeds; use search only.")
@click.option("--no-pages", is_flag=True, help="Skip Jina page-fetch (faster, cheaper).")
@click.option("--max", "max_to_analyze", default=12, show_default=True,
              help="Max items to deep-analyze (cost cap).")
@click.option("--top", "digest_top_k", default=8, show_default=True,
              help="Top K to include in the digest output.")
@click.option("--min-score", "min_score_save", default=0.0, show_default=True,
              help="Minimum score to save into the DB.")
@click.option("--dry-run", is_flag=True, help="Run pipeline without saving or notifying.")
@click.option("--sources-only", is_flag=True,
              help="Just collect from sources and dump as JSON. No LLM calls. "
                   "Useful for previewing the corpus before paying for analysis.")
@click.option("--out", "out_path", type=click.Path(), default=None,
              help="Write digest (or sources-only dump) as JSON to this path.")
def run(no_search: bool, no_rss: bool, no_pages: bool, max_to_analyze: int,
        digest_top_k: int, min_score_save: float, dry_run: bool,
        sources_only: bool, out_path: str | None) -> None:
    """Run a one-shot discovery sweep."""
    cfg = load_config()
    if sources_only:
        from .sources import collect
        from .search import TavilyClient, discover

        items: list[dict] = []
        if not no_rss:
            for it in collect(only=["rss"]):
                items.append({"title": it.title, "url": it.url, "source": it.source,
                              "summary": it.summary[:300]})
        if not no_search and cfg.has_search:
            client = TavilyClient(cfg.tavily_api_key or "")
            for r in discover(client):
                items.append({
                    "title": r.get("title", "")[:300],
                    "url": r.get("url", ""),
                    "source": f"tavily:{r.get('_query','')}",
                    "summary": (r.get("content") or "")[:300],
                })
        # Dedup by url
        seen, deduped = set(), []
        for it in items:
            if it["url"] and it["url"] not in seen:
                seen.add(it["url"])
                deduped.append(it)
        console.print(f"[bold]Collected {len(deduped)} unique items[/]")
        for i, it in enumerate(deduped[:30], 1):
            console.print(f"  [{i:2d}] {it['source'][:24]:<24} | {it['title'][:90]}")
        if len(deduped) > 30:
            console.print(f"  ... ({len(deduped) - 30} more)")
        if out_path:
            Path(out_path).write_text(json.dumps({
                "collected_at": int(time.time()),
                "count": len(deduped),
                "items": deduped,
            }, indent=2))
            console.print(f"\n📁 wrote → {out_path}")
        return
    started = time.time()
    try:
        stats, digest = run_pipeline(
            cfg,
            use_search=not no_search,
            use_rss=not no_rss,
            max_to_analyze=max_to_analyze,
            fetch_pages=not no_pages,
            min_score_save=min_score_save,
            digest_top_k=digest_top_k,
            dry_run=dry_run,
        )
    except RuntimeError as e:
        console.print(f"[bold red]Error:[/] {e}")
        raise SystemExit(2)

    duration = time.time() - started
    console.print(
        f"\n[bold]Run complete[/] in {duration:.1f}s — "
        f"raw={stats.raw_count} triaged={stats.triage_kept} "
        f"saved={stats.saved} failed={stats.failed_analyze}\n"
    )
    if digest:
        console.print(Markdown(format_digest_md(digest)))
    else:
        console.print("[yellow]No high-quality opportunities found this run.[/]")

    if out_path:
        Path(out_path).write_text(json.dumps({
            "started_at": int(started),
            "duration_seconds": duration,
            "stats": {
                "raw_count": stats.raw_count,
                "triage_kept": stats.triage_kept,
                "saved": stats.saved,
                "failed_analyze": stats.failed_analyze,
                "sources_used": stats.sources_used,
            },
            "digest": digest,
        }, indent=2, default=str))
        console.print(f"\n📁 wrote digest → {out_path}")


@cli.command(name="list")
@click.option("--limit", default=20, show_default=True)
@click.option("--min-score", default=0.0, show_default=True)
def list_cmd(limit: int, min_score: float) -> None:
    """List recently discovered opportunities."""
    cfg = load_config()
    db = Database(cfg.db_path)
    rows = db.list_recent(limit=limit, min_score=min_score)
    if not rows:
        console.print("[yellow]No opportunities yet — run `alphascout run` first.[/]")
        return
    table = Table(show_header=True, header_style="bold")
    table.add_column("Score", justify="right")
    table.add_column("Cat")
    table.add_column("Title", overflow="fold")
    table.add_column("Deadline")
    table.add_column("Source")
    for r in rows:
        table.add_row(
            f"{r.get('score',0):.2f}",
            (r.get("category") or "")[:12],
            (r.get("title") or "")[:80],
            (r.get("deadline") or "—")[:24],
            (r.get("source") or "")[:24],
        )
    console.print(table)


@cli.command()
@click.option("--interval", default=21600, show_default=True,
              help="Seconds between runs (default 6 hours).")
@click.option("--max", "max_to_analyze", default=12, show_default=True)
def watch(interval: int, max_to_analyze: int) -> None:
    """Continuous mode — run pipeline every INTERVAL seconds."""
    cfg = load_config()
    console.print(f"[bold]watch mode[/] every {interval}s — Ctrl+C to stop")
    while True:
        try:
            stats, digest = run_pipeline(
                cfg, max_to_analyze=max_to_analyze,
                digest_top_k=8, fetch_pages=True,
            )
            console.print(
                f"[green]ok[/] raw={stats.raw_count} "
                f"saved={stats.saved} digest={len(digest)}"
            )
        except Exception as e:
            console.print(f"[red]run failed:[/] {e}")
        time.sleep(interval)


if __name__ == "__main__":
    cli()
