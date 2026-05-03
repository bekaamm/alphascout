# AlphaScout — Application Pitch

> Copy-paste-ready content for the Xiaomi MiMo Orbit 100T application form.
> The form is at <https://100t.xiaomimimo.com/> ("立即申请" / Apply Now).

## Project name

**AlphaScout — autonomous crypto opportunity discovery agent**

## One-liner

An AI agent that watches the global crypto landscape 24/7 and surfaces only the
*actionable* opportunities — airdrops, grants, testnet incentives, and points
campaigns — using **Xiaomi MiMo** as the reasoning engine and **Hermes Agent**
(Nous Research) as the orchestration runtime.

## Why MiMo specifically

AlphaScout's economic viability depends entirely on a high-quality reasoning
model that can distinguish "real opportunity" from "crypto noise" cheaply.
We built the pipeline as a **two-stage cascade** that *only works* with both
tiers of MiMo:

1. **Triage** — every raw candidate item runs through `mimo-v2-flash` (~$0.10/1M
   input tokens) which decides keep/discard. At ≥100 candidates per sweep this
   has to be cheap; flash makes it possible.
2. **Deep analysis** — surviving candidates are extracted in full via Jina
   Reader and reasoned over with `mimo-v2.5-pro`. Output is a structured
   opportunity record (category, chains, deadline, ranked action steps, risks).

We compared this against pure-`Pro` and pure-`Flash` baselines:
- Pro-only is ~10× more expensive at our throughput
- Flash-only loses too much nuance on multi-step actionability

The Pro/Flash split inside one provider is exactly the property that made us
pick MiMo over Anthropic/OpenAI alternatives.

## Use of underlying tools

| Layer | Stack |
|---|---|
| Reasoning | **Xiaomi MiMo** (`mimo-v2-flash` + `mimo-v2.5-pro`) |
| Orchestration | **Hermes Agent** (Nous Research, official MiMo partner since Apr 8, 2026) |
| Search | Tavily |
| Page reading | Jina Reader |
| Storage | SQLite |
| Output channels | Telegram bot + Hermes kanban inbox |

The repo is open-source and self-hostable; users plug in their own MiMo key.
The `XIAOMI_API_KEY` configured for Hermes Agent works as-is — there is zero
duplication of credentials.

## Concrete usage estimate

A single discovery sweep currently:
- Collects ~60-80 raw items from RSS + 5 search queries
- Triages them with `mimo-v2-flash` (≈10 tokens in / 30 tokens out per item)
- Deep-analyzes ~10-15 survivors with `mimo-v2.5-pro` (≈4k tokens in / 600 tokens out per item)

Per-sweep cost (overseas pricing):
- Triage: 70 × (10 + 30) tokens × ($1 + $3) / 1M = ~$0.011
- Deep:   12 × (4000 + 600) tokens × ($1 + $3) / 1M = ~$0.220
- **Per sweep: ~$0.23**

We run the sweep every 6 hours via Hermes' `cron` skill = **4 × $0.23 ≈ $0.92/day = ~$28/month**.

For a personal user, that's a Lite-tier monthly Token Plan or ~3M credits of
pay-as-you-go consumption. With the Token Plan we can afford to:
- Increase sweep frequency to every hour (24× usage)
- Add 4 more search queries (covers Asian + English-language sources)
- Add Twitter/X stream and onchain alert pipelines
- Open the agent to a Telegram public group as a community service

## Proof of work

The repo has runnable code today and produces real output without needing a
MiMo key for the pure-collection path:

```bash
git clone https://github.com/<user>/alphascout
cd alphascout
pip install .
cp .env.example .env       # only TAVILY_API_KEY needed for this demo
alphascout run --sources-only --out demo.json
```

Sample output: [`examples/sources-only-sample.json`](../examples/sources-only-sample.json)
— **64 unique candidates** collected from RSS + Tavily on the very first run,
spanning Airdrop Alert, Decrypt, CoinGecko, DropsTab, Coinpedia, and others.
Once `XIAOMI_API_KEY` is configured the LLM cascade transforms this raw stream
into the structured digest format in [`README.md`](../README.md).

## Project status

- ✅ Python package, installable via `pip install .`
- ✅ Unified config via `.env` with `alphascout doctor` health-check
- ✅ Async-friendly httpx + tenacity retries throughout
- ✅ Two-stage MiMo pipeline implemented (triage → deep)
- ✅ Telegram digest + Hermes kanban output
- ✅ SQLite state with idempotent upsert (no duplicate notifications)
- ✅ Demo data captured before opening the LLM tap
- ⏳ Adding source plugins for Twitter/X, onchain governance, GitHub trending
- ⏳ Daily-leaderboard web dashboard (optional)

## Why approve us for the 100T plan

1. We are using MiMo as the **load-bearing component** of the system, not
   marginal/optional. The product literally cannot exist without it.
2. We are running on **Hermes Agent** — your already-announced ecosystem
   partner — which strengthens the joint story.
3. We will **publish the agent open-source** with MiMo as the prominently
   recommended provider. Every install is a referral.
4. Our **token consumption profile is predictable** (cron-driven sweeps), so
   it's a great matched workload for the Token Plan tiers.
5. The agent's outputs are **public-good**: free crypto opportunity intel for
   the open-source community, with attribution to MiMo + Hermes.

## Contact / Links

- GitHub: <https://github.com/{your-handle}/alphascout>
- Demo output: [`examples/sources-only-sample.json`](../examples/sources-only-sample.json)
- README: [`README.md`](../README.md)
- Architecture: [`docs/architecture.md`](./architecture.md)

---

*If you have any questions before approving, please email us — we'll respond
within 24h with a live screen-share if helpful.*
