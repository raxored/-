from __future__ import annotations

import os
from dataclasses import dataclass


def _get_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    raw = raw.strip().lower()
    if raw in {"1", "true", "yes", "y", "on"}:
        return True
    if raw in {"0", "false", "no", "n", "off"}:
        return False
    raise ValueError(f"Invalid boolean for {name}: {raw!r}")


def _get_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except ValueError as e:
        raise ValueError(f"Invalid integer for {name}: {raw!r}") from e


@dataclass(frozen=True)
class Settings:
    api_id: int
    api_hash: str
    phone: str | None
    auto_reply: str
    praise_cmd: str | None
    praise_reply: str | None
    reply_private: bool
    reply_groups: bool
    ignore_bots: bool
    cooldown_seconds: int


def load_settings() -> Settings:
    api_id_raw = os.getenv("TG_API_ID", "").strip()
    api_hash = os.getenv("TG_API_HASH", "").strip()
    if not api_id_raw or not api_hash:
        raise SystemExit(
            "Set TG_API_ID and TG_API_HASH in .env (copy from .env.example)."
        )

    try:
        api_id = int(api_id_raw)
    except ValueError as e:
        raise SystemExit("TG_API_ID must be an integer.") from e

    phone = os.getenv("TG_PHONE")
    phone = phone.strip() if phone else None

    auto_reply = os.getenv("TG_AUTO_REPLY", "").strip()
    if not auto_reply:
        auto_reply = "Привет! Сейчас не могу ответить. Напишу позже."

    praise_cmd = os.getenv("TG_PRAISE_CMD", "").strip()
    if not praise_cmd:
        praise_cmd = None
    else:
        praise_cmd = praise_cmd.lower()

    praise_reply = os.getenv("TG_PRAISE_REPLY", "").strip()
    if not praise_reply:
        praise_reply = None

    reply_private = _get_bool("TG_REPLY_PRIVATE", True)
    reply_groups = _get_bool("TG_REPLY_GROUPS", False)
    ignore_bots = _get_bool("TG_IGNORE_BOTS", True)
    cooldown_seconds = _get_int("TG_COOLDOWN_SECONDS", 1)
    if cooldown_seconds < 0:
        raise SystemExit("TG_COOLDOWN_SECONDS must be >= 0.")

    return Settings(
        api_id=api_id,
        api_hash=api_hash,
        phone=phone,
        auto_reply=auto_reply,
        praise_cmd=praise_cmd,
        praise_reply=praise_reply,
        reply_private=reply_private,
        reply_groups=reply_groups,
        ignore_bots=ignore_bots,
        cooldown_seconds=cooldown_seconds,
    )
