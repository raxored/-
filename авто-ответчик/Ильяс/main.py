from __future__ import annotations

import asyncio
import time
from pathlib import Path
from typing import Dict, Tuple

from dotenv import load_dotenv
from telethon import TelegramClient, events
from telethon.errors import FloodWaitError
from telethon.tl.functions.account import UpdateProfileRequest
from telethon.tl.functions.messages import DeleteHistoryRequest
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

    bio_lock = asyncio.Lock()
    bio_index = 0
    bio_next_allowed_at = 0.0

    async def maybe_update_bio() -> None:
        nonlocal bio_index, bio_next_allowed_at

        if not settings.bio_rotate or not settings.bio_list:
            return

        now = time.time()
        if now < bio_next_allowed_at:
            return

        async with bio_lock:
            now = time.time()
            if now < bio_next_allowed_at:
                return

            about = settings.bio_list[bio_index % len(settings.bio_list)]
            bio_index += 1
            try:
                await client(UpdateProfileRequest(about=about))
                bio_next_allowed_at = now + max(settings.bio_min_interval_seconds, 1)
            except FloodWaitError as e:
                bio_next_allowed_at = now + max(int(getattr(e, "seconds", 1)), 1)
            except Exception:
                bio_next_allowed_at = now + max(settings.bio_min_interval_seconds, 1)

    async def rotate_bio() -> None:
        if not settings.bio_rotate or not settings.bio_list:
            return

        while True:
            await maybe_update_bio()
            await asyncio.sleep(settings.bio_interval_seconds)

    bio_task = asyncio.create_task(rotate_bio())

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
            if event.is_private and settings.secret_word and raw_text.lower() == settings.secret_word:
                if settings.secret_reply and settings.secret_reply.strip():
                    await event.reply(settings.secret_reply)
                return

            if event.is_private:
                filename = media_triggers.get(raw_text.casefold())
                if filename and _is_allowed_incoming_trigger_user(sender):
                    await _reply_media(event, filename)
                    return

            if settings.bio_on_incoming:
                asyncio.create_task(maybe_update_bio())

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

            if settings.clear_chat_cmd and raw_text.lower() == settings.clear_chat_cmd:
                if not event.is_private:
                    return
                try:
                    await client(
                        DeleteHistoryRequest(
                            peer=await event.get_input_chat(),
                            max_id=event.message.id,
                            just_clear=False,
                            revoke=settings.clear_chat_revoke,
                        )
                    )
                except FloodWaitError as e:
                    await asyncio.sleep(int(getattr(e, "seconds", 1)))
                except Exception:
                    pass
        except Exception:
            return

    print("Э хуйня ебанная, бот включен, если хочешь выключить просто нажми Ctrl+C, всо иди нахуй")
    try:
        await client.run_until_disconnected()
    finally:
        bio_task.cancel()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
