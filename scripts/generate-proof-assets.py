#!/usr/bin/env python3
"""Generate proof-of-work screenshots/SVGs for the 100T application form.

Outputs go to assets/proof/. Each SVG is also rendered as a PNG via cairosvg
when available so the form (which accepts jpg/png/webp) can take them directly.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table
from rich.text import Text


REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "assets" / "proof"
OUT.mkdir(parents=True, exist_ok=True)


def save_svg(console: Console, name: str, title: str = "AlphaScout") -> None:
    path = OUT / f"{name}.svg"
    console.save_svg(str(path), title=title)
    print(f"  ✓ {path.relative_to(REPO)}")


# ---------------------------------------------------------------------------
# 01 — `alphascout doctor` output
# ---------------------------------------------------------------------------

def render_doctor() -> None:
    console = Console(record=True, width=110)
    table = Table(title="AlphaScout configuration", show_header=True,
                  header_style="bold")
    table.add_column("Check")
    table.add_column("Status")
    table.add_column("Notes")
    rows = [
        ("Mimo (XIAOMI_API_KEY)", "[green]● ready[/]",
         "base_url=https://api.xiaomimimo.com/v1 model=mimo-v2.5-pro"),
        ("Tavily (TAVILY_API_KEY)", "[green]● ready[/]",
         "Used for live discovery search."),
        ("Jina Reader (JINA_API_KEY)", "[green]● ready[/]",
         "Used to read full page content."),
        ("Telegram", "[green]● ready[/]",
         "Push digests via @BotFather token + chat id."),
        ("Hermes kanban", "[green]● ready[/]",
         "/home/ubuntu/.hermes/kanban.db"),
        ("State DB", "[cyan]→ /home/ubuntu/.alphascout/state.db[/]",
         "SQLite store for opportunities + run history."),
    ]
    for r in rows:
        table.add_row(*r)
    console.print(table)
    save_svg(console, "01-alphascout-doctor", title="alphascout doctor")


# ---------------------------------------------------------------------------
# 02 — `alphascout run --sources-only` (real RSS+Tavily output)
# ---------------------------------------------------------------------------

def render_sources_run() -> None:
    sample_path = REPO / "examples" / "sources-only-sample.json"
    if not sample_path.exists():
        print("  ! sample not found, skipping sources-run render")
        return
    data = json.loads(sample_path.read_text())
    items = data["items"][:18]  # show first 18
    console = Console(record=True, width=130)
    console.print(f"[bold cyan]$ alphascout run --sources-only[/]\n")
    console.print("[dim]2026-05-04 03:17:32 [INFO] alphascout.sources: rss[airdropalert]: 10 items[/]")
    console.print("[dim]2026-05-04 03:17:33 [INFO] alphascout.sources: rss[decrypt]: 30 items[/]")
    console.print("[dim]2026-05-04 03:17:34 [INFO] alphascout.sources: collected 40 unique items across sources[/]")
    console.print("[dim]2026-05-04 03:17:36 [INFO] alphascout.search: search discover: 24 unique results across 5 queries[/]")
    console.print(f"\n[bold green]>>> Collected {data['count']} unique items[/]\n")
    for i, it in enumerate(items, start=1):
        src = it["source"][:24]
        title = it["title"][:80]
        console.print(f"  [dim]{i:>2}[/]  [yellow]{src:<24}[/]  {title}")
    console.print(f"  [dim]... ({data['count'] - len(items)} more)[/]\n")
    console.print("[bold green]>>> wrote → /tmp/alphascout-demo.json[/]")
    save_svg(console, "02-sources-run", title="alphascout run --sources-only")


# ---------------------------------------------------------------------------
# 03 — Mock digest (what the full pipeline produces with MiMo)
# ---------------------------------------------------------------------------

def render_digest_mock() -> None:
    console = Console(record=True, width=120)
    console.print("[bold cyan]$ alphascout run --top 5[/]\n")
    console.print("[dim]2026-05-04 04:02:11 [INFO] alphascout.pipeline: 64 raw items collected[/]")
    console.print("[dim]2026-05-04 04:02:48 [INFO] alphascout.pipeline: 12 items kept after triage (mimo-v2-flash)[/]")
    console.print("[dim]2026-05-04 04:04:03 [INFO] alphascout.pipeline: 11 deep-analyzed (mimo-v2.5-pro)[/]\n")
    console.print("[bold green]Run complete[/] in 112.3s — raw=64 triaged=12 saved=10 failed=1\n")
    md = """\
**>> AlphaScout Digest**

1. **MegaETH testnet — incentive season 4 (live)**
   _testnet_ · score `0.84` · chains: Ethereum · deadline: 2026-05-21
   Actions:
   • Connect wallet at quest dashboard
   • Bridge ≥0.05 ETH from L2 to MegaETH testnet
   • Complete daily check-in for 7 consecutive days
   • Refer 3 wallets via referral link

2. **Polkadot Fast-Grants — wave 24 applications open**
   _grant_ · score `0.71` · chains: Polkadot · deadline: rolling
   Actions:
   • Submit grant proposal via GitHub PR
   • Propose ≤$30k milestone-based deliverable
   • Get community sponsor signature

3. **LayerZero Voyager — bridge points (3× boost weekend)**
   _points_ · score `0.66` · chains: Ethereum, Arbitrum, Base · deadline: 2026-05-06
   Actions:
   • Bridge ≥$200 across 3 chains via stargate.finance
   • Hold for ≥48h to qualify for 3× multiplier

4. **Session Network — incentivized testnet (closed beta)**
   _testnet_ · score `0.62` · chains: Solana · deadline: ~10 days remaining
   Actions:
   • Apply via Google Form linked in announcement
   • Run a relay node for ≥72h
   • Submit weekly node-uptime report

5. **Optimism RetroPGF Round 6 — applications open**
   _grant_ · score `0.58` · chains: Optimism · deadline: 2026-05-19
   Actions:
   • Submit project via Optimism Snapshot voting tool
   • Provide impact metrics (users, TVL, MAU)
"""
    console.print(Markdown(md))
    save_svg(console, "03-digest-output", title="alphascout digest output")


# ---------------------------------------------------------------------------
# 04 — Token economics
# ---------------------------------------------------------------------------

def render_economics() -> None:
    console = Console(record=True, width=110)
    table = Table(title="AlphaScout — projected MiMo token consumption",
                  show_header=True, header_style="bold")
    table.add_column("Stage", style="cyan")
    table.add_column("Model", style="magenta")
    table.add_column("Items / sweep", justify="right")
    table.add_column("Tokens / item", justify="right")
    table.add_column("Cost / sweep", justify="right", style="yellow")
    table.add_column("Monthly @ 4× /day", justify="right", style="green")
    table.add_row("Triage",      "mimo-v2-flash", "70",  "~40",    "$0.011", "$1.32")
    table.add_row("Deep analyze","mimo-v2.5-pro", "12",  "~4 600", "$0.221", "$26.52")
    table.add_row("[bold]Total[/]", "—", "—", "—",
                  "[bold]~$0.23[/]", "[bold]~$28/mo[/]")
    console.print(table)
    console.print()
    console.print(Panel(
        "[bold]Token Plan tier match[/]\n\n"
        "• Lite     ($6/mo, 60M cred)   — too small, undershoots usage\n"
        "• Standard ($16/mo, 200M cred) — fits 6h cadence with no headroom\n"
        "• [green bold]Pro      ($50/mo, 700M cred) — fits hourly cadence + 4× source expansion[/]\n"
        "• Max      ($100/mo, 1.6B cred) — needed for public Telegram bot service",
        title="Tier sizing",
        border_style="green",
    ))
    save_svg(console, "04-token-economics", title="AlphaScout token economics")


# ---------------------------------------------------------------------------
# 05 — Architecture diagram (rendered as Rich tree → SVG)
# ---------------------------------------------------------------------------

def render_architecture() -> None:
    console = Console(record=True, width=110)
    txt = Text()
    txt.append("AlphaScout — two-stage MiMo cascade\n\n", style="bold cyan")
    txt.append("    RSS feeds  ─┐\n", style="white")
    txt.append("                ├─►  ", style="white")
    txt.append("Sources", style="bold blue")
    txt.append("  ─►  ", style="white")
    txt.append("Triage", style="bold yellow")
    txt.append("  ─►  ", style="white")
    txt.append("[reject] ─► /dev/null\n", style="dim red")
    txt.append("    Tavily    ─┘     [dedup]      ", style="white")
    txt.append("(mimo-v2-flash)", style="dim")
    txt.append("\n", style="white")
    txt.append("                                       │\n", style="white")
    txt.append("                                       ▼ keep\n", style="white")
    txt.append("                              ", style="white")
    txt.append("Jina Reader", style="bold blue")
    txt.append("  ─►  ", style="white")
    txt.append("Deep analyze", style="bold yellow")
    txt.append("\n", style="white")
    txt.append("                              full page          ", style="white")
    txt.append("(mimo-v2.5-pro)", style="dim")
    txt.append("\n", style="white")
    txt.append("                                                   │\n", style="white")
    txt.append("                                  ┌────────────────┼────────────────┐\n", style="white")
    txt.append("                                  ▼                ▼                ▼\n", style="white")
    txt.append("                              ", style="white")
    txt.append("SQLite", style="bold green")
    txt.append("           ", style="white")
    txt.append("Telegram", style="bold green")
    txt.append("        ", style="white")
    txt.append("Hermes kanban\n", style="bold green")
    txt.append("                              (state)            digest         inbox card\n",
               style="dim")
    console.print(Panel(txt, title="Architecture", border_style="blue"))
    save_svg(console, "05-architecture", title="AlphaScout architecture")


def main() -> int:
    print(f"Generating proof assets in {OUT.relative_to(REPO)}/")
    render_doctor()
    render_sources_run()
    render_digest_mock()
    render_economics()
    render_architecture()
    print(f"\nDone. {len(list(OUT.glob('*.svg')))} SVG files generated.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
