# M.O.N.I.C.A. local voice-chat streaming plugin
"""Voice chat streaming commands.

• .startvc: create a Telegram group voice chat (requires group-admin permissions).
• .vcplay (reply to an audio/video file): play it in the current group call.
• .vcpause: pause playback.
• .vcresume: resume playback.
• .vcstop: stop playback and leave the call.
"""

import asyncio
import os
from pathlib import Path

from pymonica import LOGS, monica_cmd, vcClient

_DOWNLOADS = Path("vcbot") / "downloads"
_DOWNLOADS.mkdir(parents=True, exist_ok=True)
_CALLS = None
_CALLS_STARTED = False
_CALLS_LOCK = asyncio.Lock()


async def _get_calls():
    """Create and start one PyTgCalls controller for the selected Telethon client."""
    global _CALLS, _CALLS_STARTED
    if not vcClient or getattr(getattr(vcClient, "me", None), "bot", True):
        raise RuntimeError("A logged-in Telegram user session is required for voice streaming")
    async with _CALLS_LOCK:
        if _CALLS is None:
            from pytgcalls import PyTgCalls

            _CALLS = PyTgCalls(vcClient)
        if not _CALLS_STARTED:
            await _CALLS.start()
            _CALLS_STARTED = True
        return _CALLS


@monica_cmd(pattern="startvc$", groups_only=True)
async def startvc(event):
    """Create a group voice chat using the logged-in user session."""
    if not vcClient or getattr(getattr(vcClient, "me", None), "bot", True):
        return await event.eor(
            "Creating voice chats requires a logged-in Telegram user session. "
            "Set VC_SESSION or run M.O.N.I.C.A. in user-account mode."
        )
    try:
        from random import randint
        from telethon.tl.functions.phone import CreateGroupCallRequest

        peer = await vcClient.get_input_entity(event.chat_id)
        await vcClient(
            CreateGroupCallRequest(peer=peer, random_id=randint(1, 2**31 - 1))
        )
        await event.eor(
            "Group voice chat created. Reply to an audio/video file with `.vcplay` to stream it."
        )
    except Exception as exc:
        LOGS.exception("VCBot group-call creation failed")
        await event.eor(
            "Couldn't create the group voice chat. Make sure this is a supergroup, "
            "the account has permission to manage voice chats, and no call is already active.\n"
            f"`{type(exc).__name__}: {str(exc)[:220]}`"
        )


@monica_cmd(pattern="vcplay$", groups_only=True)
async def vcplay(event):
    if not vcClient or getattr(getattr(vcClient, "me", None), "bot", True):
        return await event.eor(
            "Voice streaming needs a logged-in Telegram user session. Set VC_SESSION "
            "to a separate user session or run M.O.N.I.C.A. in user-account mode."
        )
    reply = await event.get_reply_message()
    if not reply or not reply.media:
        return await event.eor("Reply to an audio or video file with `.vcplay`.")
    status = await event.eor("Downloading media for local playback…")
    try:
        path = await vcClient.download_media(reply, file=str(_DOWNLOADS) + os.sep)
        if not path or not os.path.isfile(path):
            return await status.edit("Couldn't download the replied media file.")
        from pytgcalls.types import MediaStream

        calls = await _get_calls()
        await calls.play(event.chat_id, MediaStream(path))
        await status.edit(f"Now playing `{Path(path).name}` in the group voice chat.")
    except Exception as exc:  # Report useful context without taking down the bot.
        LOGS.exception("VCBot playback failed")
        await status.edit(
            "Voice playback failed. Confirm that a group call is active, PyTgCalls and "
            "FFmpeg are installed, and the media format is supported.\n"
            f"`{type(exc).__name__}: {str(exc)[:250]}`"
        )


@monica_cmd(pattern="vcpause$", groups_only=True)
async def vcpause(event):
    try:
        calls = await _get_calls()
        await calls.pause(event.chat_id)
        await event.eor("Voice playback paused.")
    except Exception as exc:
        await event.eor(f"Couldn't pause playback: `{type(exc).__name__}: {str(exc)[:180]}`")


@monica_cmd(pattern="vcresume$", groups_only=True)
async def vcresume(event):
    try:
        calls = await _get_calls()
        await calls.resume(event.chat_id)
        await event.eor("Voice playback resumed.")
    except Exception as exc:
        await event.eor(f"Couldn't resume playback: `{type(exc).__name__}: {str(exc)[:180]}`")


@monica_cmd(pattern="vcstop$", groups_only=True)
async def vcstop(event):
    try:
        calls = await _get_calls()
        await calls.leave_call(event.chat_id)
        await event.eor("Voice playback stopped and the streaming client left the call.")
    except Exception as exc:
        await event.eor(f"Couldn't stop playback: `{type(exc).__name__}: {str(exc)[:180]}`")
