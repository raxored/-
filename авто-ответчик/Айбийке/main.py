from __future__ import annotations

import asyncio
import time
from pathlib import Path
from typing import Dict, Tuple

from dotenv import load_dotenv
from telethon import TelegramClient, events
from telethon.tl.types import User

from config import load_settings


def _render_template(template: str, sender: User) -> str:
    return template.format(
        first_name=(sender.first_name or ""),
        last_name=(sender.last_name or ""),
        username=(sender.username or ""),
    )


async def main() -> None:
    load_dotenv()
    settings = load_settings()

    client = TelegramClient("user_autoreply", settings.api_id, settings.api_hash)
    await client.start(phone=settings.phone)

    media_triggers = {
        "ильяс": "Ильяс.png",
        "айбийке": "Айбийке.png",
        "котик": "Котик.jpg",
        "бе": "Бе.jpg",
        "светоша": "Светоша.jpg",
        "всё": "Всё.jpg",
        "хэ хэ": "Хэ хэ.jpg",
    }

    allowed_incoming_trigger_usernames = {"aixx_xxx"}

    def _is_allowed_incoming_trigger_user(sender: User) -> bool:
        username = (sender.username or "").strip().casefold()
        return bool(username) and username in allowed_incoming_trigger_usernames

    async def _reply_media(event: events.NewMessage.Event, filename: str) -> None:
        img_path = Path(__file__).resolve().parent / "images" / filename
        if img_path.exists():
            await event.reply(file=str(img_path))

    # (chat_id, sender_id) -> last_reply_epoch
    last_replied: Dict[Tuple[int, int], float] = {}

    @client.on(events.NewMessage(incoming=True))
    async def handler(event: events.NewMessage.Event) -> None:
        try:
            if event.message is None:
                return

            if event.is_private:
                if not settings.reply_private:
                    return
            else:
                if not settings.reply_groups:
                    return

            sender = await event.get_sender()
            if not isinstance(sender, User):
                return

            if settings.ignore_bots and bool(sender.bot):
                return

            raw_text = (event.raw_text or "").strip()

            if event.is_private:
                filename = media_triggers.get(raw_text.casefold())
                if filename and _is_allowed_incoming_trigger_user(sender):
                    await _reply_media(event, filename)
                    return

            chat = await event.get_chat()
            chat_id = getattr(chat, "id", None)
            if chat_id is None:
                return

            sender_id = sender.id
            key = (int(chat_id), int(sender_id))

            now = time.time()
            cooldown = settings.cooldown_seconds
            if cooldown > 0:
                last = last_replied.get(key, 0.0)
                if now - last < cooldown:
                    return

            text = _render_template(settings.auto_reply, sender)
            if not text.strip():
                return

            await event.reply(text)
            last_replied[key] = now
        except Exception:
            # Keep the responder alive even if a single chat errors out.
            return

    @client.on(events.NewMessage(outgoing=True))
    async def self_commands(event: events.NewMessage.Event) -> None:
        try:
            if event.message is None:
                return

            raw_text = (event.raw_text or "").strip()
            if not raw_text:
                return

            if event.is_private:
                filename = media_triggers.get(raw_text.casefold())
                if filename:
                    await _reply_media(event, filename)
                    return

            if settings.praise_cmd and raw_text.lower() == settings.praise_cmd:
                if settings.praise_reply and settings.praise_reply.strip():
                    await event.respond(settings.praise_reply)
                return
        except Exception:
            return

    print("Э хуйня ебанная, бот включен, если хочешь выключить просто нажми Ctrl+C, всо иди нахуй")
    try:
        await client.run_until_disconnected()
    finally:
        pass


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
