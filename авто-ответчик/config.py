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
    secret_word: str | None
    secret_reply: str | None
    praise_cmd: str | None
    praise_reply: str | None
    reply_private: bool
    reply_groups: bool
    ignore_bots: bool
    cooldown_seconds: int
    bio_rotate: bool
    bio_interval_seconds: int
    bio_min_interval_seconds: int
    bio_on_incoming: bool
    bio_list: list[str]
    clear_chat_cmd: str | None
    clear_chat_revoke: bool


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

    secret_word = os.getenv("TG_SECRET_WORD", "").strip()
    if not secret_word:
        secret_word = None
    else:
        secret_word = secret_word.lower()

    secret_reply = os.getenv("TG_SECRET_REPLY", "").strip()
    if not secret_reply:
        secret_reply = None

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

    bio_rotate = _get_bool("TG_BIO_ROTATE", False)
    bio_interval_seconds = _get_int("TG_BIO_INTERVAL_SECONDS", 1)
    if bio_interval_seconds <= 0:
        raise SystemExit("TG_BIO_INTERVAL_SECONDS must be > 0.")

    bio_min_interval_seconds = _get_int("TG_BIO_MIN_INTERVAL_SECONDS", 60)
    if bio_min_interval_seconds < 0:
        raise SystemExit("TG_BIO_MIN_INTERVAL_SECONDS must be >= 0.")

    bio_on_incoming = _get_bool("TG_BIO_ON_INCOMING", False)

    bio_list_raw = os.getenv("TG_BIO_LIST", "").strip()
    bio_list = [p.strip() for p in bio_list_raw.split("|") if p.strip()] if bio_list_raw else []

    clear_chat_cmd = os.getenv("TG_CLEAR_CHAT_CMD", "").strip()
    if not clear_chat_cmd:
        clear_chat_cmd = None
    else:
        clear_chat_cmd = clear_chat_cmd.lower()

    clear_chat_revoke = _get_bool("TG_CLEAR_CHAT_REVOKE", True)

    return Settings(
        api_id=api_id,
        api_hash=api_hash,
        phone=phone,
        auto_reply=auto_reply,
        secret_word=secret_word,
        secret_reply=secret_reply,
        praise_cmd=praise_cmd,
        praise_reply=praise_reply,
        reply_private=reply_private,
        reply_groups=reply_groups,
        ignore_bots=ignore_bots,
        cooldown_seconds=cooldown_seconds,
        bio_rotate=bio_rotate,
        bio_interval_seconds=bio_interval_seconds,
        bio_min_interval_seconds=bio_min_interval_seconds,
        bio_on_incoming=bio_on_incoming,
        bio_list=bio_list,
        clear_chat_cmd=clear_chat_cmd,
        clear_chat_revoke=clear_chat_revoke,
    )
