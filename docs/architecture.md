# Architecture

## Goals

AlphaScout is built around three principles:

1. **Cost-disciplined.** Every token spent on the LLM must improve the digest's
   signal-to-noise. Triage with `mimo-v2-flash` is the gate that makes the
   "watch the entire crypto ecosystem 24/7" idea economically viable.
2. **Composable, not monolithic.** Each module (sources, search, reader,
   analyzer, notifier) is independently testable and swappable.
3. **Hermes-native.** The agent doubles as a self-contained CLI *and* slots
   into Hermes Agent's cron + skills + kanban infrastructure with zero glue
   code.

## Module layout

```
alphascout/
├── config.py        # .env loading, central Config dataclass, doctor view
├── sources.py       # RSS feed collectors (extensible registry)
├── search.py        # Tavily client + curated DEFAULT_QUERIES
├── reader.py        # Jina Reader client (clean-text page extraction)
├── analyzer.py      # Two-stage MiMo cascade (triage → deep analysis)
├── pipeline.py      # Orchestrator that wires everything together
├── notifier.py      # Telegram digest + Hermes kanban push
├── db.py            # SQLite (Opportunity + Run history with idempotent upsert)
└── cli.py           # `alphascout run | watch | list | doctor`
```

## Pipeline

```
                ┌──────────────┐    ┌──────────────┐
   RSS feeds ──▶│              │    │              │
                │   Sources    │───▶│   Triage     │── reject ──▶ /dev/null
   Tavily   ───▶│  (deduped)   │    │ (mimo-flash) │
                └──────────────┘    └──────┬───────┘
                                           │ keep
                                           ▼
                                    ┌──────────────┐    ┌──────────────┐
                                    │  Jina read   │───▶│  Deep analyze│
                                    │  full page   │    │ (mimo-v2.5-  │
                                    └──────────────┘    │   pro)       │
                                                        └──────┬───────┘
                                                               │
                              ┌────────────┬───────────────────┤
                              ▼            ▼                   ▼
                       ┌─────────┐ ┌──────────────┐  ┌────────────────┐
                       │ SQLite  │ │   Telegram   │  │ Hermes kanban  │
                       │ (state) │ │   digest     │  │   inbox card   │
                       └─────────┘ └──────────────┘  └────────────────┘
```

### Stage 1: Sources

`sources.py` defines a tiny registry. Each registered callable returns a
`list[RawItem]`. Default registrations:

- **RSS.** Curated set of 6+ feeds covering airdrop trackers (AirdropAlert,
  Airdrops.io), broad crypto news (Decrypt, CoinTelegraph), and grant
  programs (Gitcoin). Failed feeds are logged and ignored — no run hard-fails.
- **Tavily.** A small set of high-recall, low-precision queries
  (e.g. *"new crypto airdrop announcement this week"*) that probe the live web
  for items the RSS feeds missed.

Output is deduplicated by URL.

### Stage 2: Triage (mimo-v2-flash)

For every raw item we call MiMo with a strict-JSON prompt:

```
Decide whether a candidate item is genuinely actionable for a
sophisticated crypto user. Bias toward NO unless it is clearly an
airdrop, grant, testnet incentive, ...

Output: {"keep": <bool>, "reason": "...", "category": "..."}
```

This costs ~$0.0002 per item at flash pricing, allowing us to triage 100+
items per sweep.

### Stage 3: Deep analysis (mimo-v2.5-pro)

For surviving items we optionally fetch the full page via Jina Reader (truncated
at 6 KB), then ask MiMo Pro for a structured assessment:

```json
{
  "title": "<crisp 1-line restatement>",
  "summary": "<2-3 sentence neutral summary>",
  "category": "airdrop | grant | testnet | points | early-access | other",
  "chains": ["..."],
  "deadline": "<string or null>",
  "actions": ["step 1", "step 2", ...],
  "score": <0..1>,
  "risks": ["..."]
}
```

The score is the agent's expected-value estimate; the digest sorts by it
descending and truncates to top-K.

### Stage 4: Persistence

Every accepted opportunity is upserted into a SQLite `opportunity` table keyed
by `source_url`, so re-running the agent never produces duplicate
notifications. Each run is logged with stats.

### Stage 5: Notification

Top-K opportunities are formatted as Markdown and pushed:

- **Telegram** — sent to a configured chat as a digest post.
- **Hermes kanban** — written as a card to Hermes' kanban DB (`HERMES_KANBAN_DB`),
  schema-introspected so it survives Hermes upgrades.

## Why MiMo + Hermes specifically

- **Hermes Agent** is the user's local agent runtime. Hermes already
  ships with Xiaomi MiMo as a recommended provider (see the official
  [Hermes Agent integration doc](https://platform.xiaomimimo.com/static/docs/integration/hermes-agent.md)
  on the MiMo platform).
- **MiMo's flash + pro pair** is uniquely suited to a triage-then-analyze
  cascade. Few competing providers offer the same price gradient inside one
  account.
- **Reusable credentials**: the `XIAOMI_API_KEY` configured for Hermes is the
  same one AlphaScout reads from `.env`.

## Extending

- New source: write a function returning `list[RawItem]` and register it in
  `sources.py:all_default_sources()`.
- New output channel: add a function in `notifier.py` and call it from
  `pipeline.run_pipeline`.
- New scoring model: swap `analyzer.py:DEEP_SYSTEM` and rerun.

The minimal interfaces (`RawItem`, `Opportunity`, `DeepResult`) are
intentionally simple dataclasses to keep the agent extensible without a
plugin framework.
