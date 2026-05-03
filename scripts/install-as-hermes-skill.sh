#!/usr/bin/env bash
# Install AlphaScout as a Hermes Agent skill.
# Hermes will then be able to invoke `alphascout run` from inside conversations
# or cron jobs without spawning a new venv.

set -euo pipefail

HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
SKILL_DIR="$HERMES_HOME/skills/alphascout"

if [[ ! -d "$HERMES_HOME" ]]; then
  echo "Hermes Agent home not found at $HERMES_HOME"
  echo "Install Hermes first: https://hermes-agent.nousresearch.com/"
  exit 1
fi

mkdir -p "$SKILL_DIR"

cat > "$SKILL_DIR/SKILL.md" <<'EOF'
---
name: alphascout
description: |
  Discover crypto airdrops, grants, testnet incentives, and early-access
  opportunities via an autonomous AlphaScout pipeline (Mimo reasoning + Tavily
  + Jina). Returns a ranked digest with concrete action steps.
trigger:
  keywords:
    - airdrop
    - airdrops
    - grant
    - testnet incentive
    - alphascout
---

## Usage

Run a discovery sweep:

```bash
alphascout run --top 10 --out /tmp/digest.json
```

Inspect previously found opportunities:

```bash
alphascout list --min-score 0.5
```

Continuous mode (every 6 hours):

```bash
alphascout watch --interval 21600
```

## Configuration

AlphaScout reads its configuration from the same `~/.hermes/.env` you already
use, plus an optional `~/.alphascout/.env` for overrides. Required keys:

- `XIAOMI_API_KEY`
- `TAVILY_API_KEY` (optional but recommended)
- `JINA_API_KEY` (optional)
- `TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID` (optional, for push)

## Notes

The full project lives at https://github.com/{your-handle}/alphascout — this
skill file just registers AlphaScout with Hermes' skill router.
EOF

echo "✅ Skill installed at $SKILL_DIR"
echo "Restart Hermes (or run 'hermes skills reload') so it picks up the skill."
