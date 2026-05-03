# 100T Application Form — Pre-filled Answers

> Open https://100t.xiaomimimo.com/ → click 「立即申请」.
> Below are copy-paste-ready answers for each likely field.

---

## Email
*(must be the email you'll use to register on platform.xiaomimimo.com)*

`<your-email>@gmail.com`

> **Important**: After getting approved, register with this **same email** at
> https://platform.xiaomimimo.com/. The credits will be sent to that account.

---

## Project name

`AlphaScout`

---

## Project description / 项目描述

```
AlphaScout is an autonomous crypto opportunity discovery agent. It watches the
global crypto landscape 24/7 — RSS feeds, web search, project announcements —
and uses Xiaomi MiMo as its reasoning engine to filter the noise into a daily
digest of *actionable* opportunities: airdrops, grants, testnet incentive
programs, points/quest seasons, and early-access opportunities.

The pipeline is built as a two-stage Mimo cascade:
  1. Triage with mimo-v2-flash — every raw candidate gets a yes/no decision.
  2. Deep analysis with mimo-v2.5-pro — survivors get full structured
     extraction (category, chains, deadline, ranked action steps, risk notes).

This staged design is the only way to make a "watch the entire crypto
ecosystem 24/7" workflow economically viable, and it requires both tiers of
MiMo. We chose MiMo over OpenAI/Anthropic specifically because of the
flash + pro price gradient inside one provider, and because Xiaomi MiMo is
already an officially recommended provider in Hermes Agent (Nous Research).

Open-source, self-hostable, MIT-licensed. Repo: https://github.com/bekaamm/alphascout
```

---

## AI tools used / 使用的 AI 工具

```
- Hermes Agent (Nous Research) — orchestration runtime, cron, kanban
- Xiaomi MiMo (mimo-v2-flash for triage, mimo-v2.5-pro for deep analysis)
- Tavily — live web search
- Jina Reader — clean-text page extraction
```

---

## Underlying model / 底层模型

```
Primary:   mimo-v2.5-pro  (deep opportunity analysis)
Secondary: mimo-v2-flash  (cost-efficient triage filter)
```

---

## Use case / 应用场景

```
Daily autonomous discovery of crypto airdrops, grants, testnet incentive
programs, points/quest seasons, and early-access opportunities.

Per discovery sweep (every 6 hours by default):
- Collects 60-80 raw items from RSS feeds + Tavily search queries
- Triages all of them with mimo-v2-flash (cheap)
- Deep-analyzes ~10-15 survivors with mimo-v2.5-pro
- Stores into SQLite, pushes Markdown digest to Telegram + Hermes kanban

Cost estimate per sweep: ~$0.23.
With Token Plan we can scale to hourly sweeps + 4 more search queries
+ Twitter/X stream + onchain alert pipelines + open the agent to a public
Telegram group as a community service.
```

---

## Project links / 项目链接

```
GitHub:        https://github.com/bekaamm/alphascout
README:        https://github.com/bekaamm/alphascout#readme
Architecture:  https://github.com/bekaamm/alphascout/blob/main/docs/architecture.md
Pitch:         https://github.com/bekaamm/alphascout/blob/main/docs/pitch.md
Demo output:   https://github.com/bekaamm/alphascout/blob/main/examples/sources-only-sample.json
```

---

## Proof / Evidence / 证明材料

```
The repo contains a runnable Python package with:
- 10 modules, ~1.2k lines of Python
- 5/5 smoke tests passing (`pytest tests/`)
- A `--sources-only` demo path that runs the full collection pipeline
  without consuming MiMo credits, producing a 64-item JSON sample
  (see examples/sources-only-sample.json)
- Hermes Agent skill installer in scripts/install-as-hermes-skill.sh
- Documented architecture and usage

The MiMo-dependent stages (triage + deep analysis) are fully implemented
and gated behind a doctor health-check that surfaces any missing
configuration. The moment XIAOMI_API_KEY is provided, the full agent runs
end-to-end (verified locally with mocked LLM responses in tests).

I am running Hermes Agent v0.12.0 (the official MiMo partner framework)
on a dedicated VPS for daily personal use as my primary AI assistant
(skills, cron, Telegram bot integration). AlphaScout is the first project
I am open-sourcing on top of that stack with MiMo as the load-bearing
LLM.
```

---

## Token Plan tier requested / 请求档位

`Pro tier` ($50/month, 700M credits, ~1400 tasks)

> *Justification*: At the planned hourly sweep + expanded source list, monthly
> usage projects to ~600M-700M credits. Pro tier matches that profile cleanly.
> Max tier would let us also run the agent as a free public service via
> Telegram, which we'd love to do if approved.

---

## Anything else / 其他

```
We are deeply impressed with the MiMo-V2.5 series open-source release and the
Orbit incentive program. The Hermes Agent integration documentation on
platform.xiaomimimo.com made onboarding genuinely seamless — that is a
remarkable level of polish for a framework partnership rolled out this fast.

If approved, we commit to:
- Keeping the AlphaScout repo open-source under MIT
- Featuring "Powered by Xiaomi MiMo + Hermes Agent" prominently in the README,
  CLI banner, and Telegram digest footer
- Writing a public technical post about the two-stage MiMo cascade as a
  cost-efficient agent pattern, with full token-economics breakdown
- Sharing usage telemetry (anonymized) back to the MiMo team if helpful

Thank you for the opportunity!
```
