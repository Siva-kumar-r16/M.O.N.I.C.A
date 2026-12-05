# Thin Telegram glue: decides WHETHER to reply, then hands off to the Chat Engine.
# Uses the existing Telethon client/event system - no second client, no Bot API.

import asyncio
import time

from telethon.utils import get_display_name

from . import log
from .config import get_config
from .engine import get_engine

_seen = {}  # (chat_id, msg_id) -> ts ; drops duplicate deliveries of one message
_SEEN_TTL = 120


def _duplicate(chat_id, msg_id):
    now = time.time()
    if len(_seen) > 500:
        for key in [k for k, ts in _seen.items() if now - ts > _SEEN_TTL]:
            _seen.pop(key, None)
    key = (chat_id, msg_id)
    if key in _seen:
        return True
    _seen[key] = now
    return False


def _looks_like_command(text):
    from pymonica import DUAL_HNDLR, HNDLR, SUDO_HNDLR

    for prefix in {HNDLR, SUDO_HNDLR, DUAL_HNDLR}:
        if prefix and text.startswith(prefix) and len(text) > len(prefix):
            if text[len(prefix)].isalpha():
                return True
    return False


def is_enabled_for(event, sender, udB):
    """Pure decision logic (also unit-tested)."""
    cfg = get_config()
    if not cfg.enabled or getattr(event, "out", False) or not event.text:
        return False
    if getattr(sender, "bot", False) or getattr(event, "via_bot_id", None):
        return False
    if _looks_like_command(event.text):
        return False  # the normal command system owns these
    if cfg.reply_scope == "private":
        return bool(event.is_private)
    listed = udB.get_key("CHATBOT_USERS") or {}
    return sender.id in listed.get(event.chat_id, [])


async def handle_incoming(event, sender):
    """Called from the existing NewMessage(incoming=True) handler."""
    from pymonica import udB, monica_bot

    if sender.id == monica_bot.uid:  # never answer ourselves
        return
    if not is_enabled_for(event, sender, udB):
        return
    if _duplicate(event.chat_id, event.id):
        return
    try:
        async with event.client.action(event.chat_id, "typing"):
            reply = await get_engine().reply(
                event.chat_id,
                sender.id,
                event.text,
                sender_name=get_display_name(sender),
                private=event.is_private,
            )
            if not reply:
                return
            await asyncio.sleep(udB.get_key("CHATBOT_SLEEP") or 0.5)
        await event.reply(reply, link_preview=False)
    except Exception as er:  # noqa: BLE001 - AI problems must never kill the userbot
        log(f"Reply failed: {type(er).__name__}: {er}", "error")
