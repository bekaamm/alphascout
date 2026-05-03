# AlphaScout

> Autonomous crypto alpha discovery agent — airdrop, grant, and opportunity hunter,
> powered by **Xiaomi MiMo** (reasoning) + **Hermes Agent** (orchestration) +
> **Tavily** (search) + **Jina Reader** (page extraction).

AlphaScout watches the crypto landscape continuously and surfaces the
*actionable* opportunities — airdrops you can still farm, grants accepting
applications, testnet incentive programs, points/quest seasons — while filtering
out the firehose of generic news and recap content.

## Why MiMo?

The reasoning quality determines the signal-to-noise ratio of the digest.
AlphaScout runs a **two-stage pipeline**:

1. **Triage** with `mimo-v2-flash` — cheap, fast, throws away non-opportunities.
2. **Deep analysis** with `mimo-v2.5-pro` — extracts category, chains, deadline,
   action steps, and risk notes for items that survive triage.

This staged design is the only thing that makes a "watch the entire crypto
ecosystem 24/7" workflow economically and qualitatively viable.

## Architecture

```mermaid
flowchart LR
    RSS[RSS feeds]:::src --> SOURCES[Sources<br/>collector + dedup]
    TAVILY[Tavily search]:::src --> SOURCES
    SOURCES --> TRIAGE{{Triage<br/>mimo-v2-flash}}
    TRIAGE -- reject --> NULL[discard]:::drop
    TRIAGE -- keep --> JINA[Jina Reader<br/>full page]
    JINA --> DEEP{{Deep analyze<br/>mimo-v2.5-pro}}
    DEEP --> DB[(SQLite<br/>state)]:::out
    DEEP --> TG[Telegram<br/>digest]:::out
    DEEP --> KAN[Hermes kanban<br/>inbox card]:::out

    classDef src fill:#1e3a8a,stroke:#3b82f6,color:#fff
    classDef drop fill:#7f1d1d,stroke:#ef4444,color:#fff
    classDef out fill:#065f46,stroke:#10b981,color:#fff
```

## Quick start

```bash
git clone https://github.com/<you>/alphascout
cd alphascout
pip install .

cp .env.example .env
# fill in XIAOMI_API_KEY (https://platform.xiaomimimo.com/),
#         TAVILY_API_KEY,
#         JINA_API_KEY,
#         TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID (optional)

alphascout doctor        # check what's configured
alphascout run           # one-shot discovery sweep
alphascout list          # browse opportunities found so far
alphascout watch         # run continuously every 6h
```

## Output sample

```
🪂 AlphaScout Digest

1. [LayerEdge testnet incentive — quest season 3](https://layeredge.io/...)
   _testnet_ · score `0.78` · chains: Ethereum, Bitcoin · deadline: 2026-05-21
   Actions:
   • Connect wallet at the quest dashboard
   • Bridge ≥0.05 ETH from L2 to LayerEdge testnet
   • Complete daily check-in 7 days in a row

2. [Polkadot grants program — wave 24 open](https://github.com/Polkadot-Fast-Grants)
   _grant_ · score `0.71` · chains: Polkadot · deadline: rolling
   ...
```

## Hermes Agent integration

AlphaScout is built to slot cleanly into the [Hermes Agent](https://hermes-agent.nousresearch.com/)
ecosystem:

- The `--dry-run` mode + JSON output (`--out`) makes it composable inside Hermes
  cron jobs and skills.
- Set `HERMES_KANBAN_DB=~/.hermes/kanban.db` and AlphaScout will push each
  digest as a card in the Inbox column.
- Mimo is the recommended provider; the same `XIAOMI_API_KEY` you configured for
  Hermes works here.

## Configuration

See [.env.example](./.env.example) for the full list. Minimum:

| Variable | Required | Notes |
|---|---|---|
| `XIAOMI_API_KEY` | ✅ | Mimo key, [platform.xiaomimimo.com](https://platform.xiaomimimo.com/) |
| `TAVILY_API_KEY` | ⚠ recommended | Without it, only RSS sources are used |
| `JINA_API_KEY` | ⚠ recommended | Public endpoint works at low rate without |
| `TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID` | optional | Push digest |
| `HERMES_KANBAN_DB` | optional | Drop digest as a kanban card |

## Status

Alpha. The opportunity surface is large and noisy by definition; expect to tune
sources and prompts to your taste. PRs welcome.

## License

MIT
