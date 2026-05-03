"""Configuration loader. Reads `.env` (in CWD or AlphaScout home) + env vars."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

# Load .env from common locations. Last call wins so user-local overrides project default.
for env_path in (Path.cwd() / ".env", Path.home() / ".alphascout" / ".env"):
    if env_path.exists():
        load_dotenv(env_path, override=True)


def _env(name: str, default: Optional[str] = None) -> Optional[str]:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value


@dataclass(frozen=True)
class Config:
    # LLM
    xiaomi_api_key: Optional[str]
    xiaomi_base_url: str
    xiaomi_default_model: str
    xiaomi_triage_model: str

    # Web tools
    tavily_api_key: Optional[str]
    jina_api_key: Optional[str]

    # Output
    telegram_bot_token: Optional[str]
    telegram_chat_id: Optional[str]
    hermes_kanban_db: Optional[str]

    # Runtime
    db_path: Path
    log_level: str

    @property
    def has_llm(self) -> bool:
        return bool(self.xiaomi_api_key)

    @property
    def has_search(self) -> bool:
        return bool(self.tavily_api_key)

    @property
    def has_reader(self) -> bool:
        return bool(self.jina_api_key)

    @property
    def has_telegram(self) -> bool:
        return bool(self.telegram_bot_token and self.telegram_chat_id)


def load_config() -> Config:
    db = _env("ALPHASCOUT_DB") or str(Path.home() / ".alphascout" / "state.db")
    db_path = Path(db).expanduser()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    cfg = Config(
        xiaomi_api_key=_env("XIAOMI_API_KEY"),
        xiaomi_base_url=_env("XIAOMI_BASE_URL", "https://api.xiaomimimo.com/v1") or "",
        xiaomi_default_model=_env("XIAOMI_DEFAULT_MODEL", "mimo-v2.5-pro") or "mimo-v2.5-pro",
        xiaomi_triage_model=_env("XIAOMI_TRIAGE_MODEL", "mimo-v2-flash") or "mimo-v2-flash",
        tavily_api_key=_env("TAVILY_API_KEY"),
        jina_api_key=_env("JINA_API_KEY"),
        telegram_bot_token=_env("TELEGRAM_BOT_TOKEN"),
        telegram_chat_id=_env("TELEGRAM_CHAT_ID"),
        hermes_kanban_db=_env("HERMES_KANBAN_DB"),
        db_path=db_path,
        log_level=_env("ALPHASCOUT_LOG_LEVEL", "INFO") or "INFO",
    )
    logging.basicConfig(
        level=getattr(logging, cfg.log_level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    return cfg
