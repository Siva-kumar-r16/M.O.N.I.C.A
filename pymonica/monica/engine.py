# M.O.N.I.C.A. Chat Engine
#
#   message -> persona + owner profile + summary + recent history -> configured provider -> reply
#
# The engine is Telegram-agnostic. It never stores or asks for hidden reasoning:
# only the final reply text, the model id and timestamps are saved.

import asyncio
import re
from datetime import datetime
from collections import OrderedDict

from . import BRAND, log
from .config import get_config
from .memory import ChatMemory, scope_key
from .owner import load_owner, portfolio_url
from .persona import PERSONA, SUMMARY_INSTRUCTION
from .providers import AllModelsFailed, create_provider

FRIENDLY_ERROR = (
    f"{BRAND} is temporarily unable to reach its AI providers. "
    "Please try again shortly."
)
NOT_CONFIGURED = f"{BRAND} is not configured yet. Configure the selected AI provider and its credentials."
_MAX_INPUT = 3000
_TG_LIMIT = 4000
_PORTFOLIO_ASK = re.compile(r"\b(portfolio|website|personal site|work samples?)\b", re.I)


class ChatEngine:
    def __init__(self, db, config=None):
        self.cfg = config or get_config()
        self.provider = create_provider(self.cfg)
        self.memory = ChatMemory(db, self.cfg)
        self._locks = OrderedDict()  # one lock per conversation -> no duplicate/overlapping requests
        self._tasks = set()

    # -- helpers ------------------------------------------------------------
    def _lock(self, scope):
        lock = self._locks.get(scope)
        if lock is None:
            lock = self._locks[scope] = asyncio.Lock()
            while len(self._locks) > 256:  # bound memory on a small instance
                key, old = next(iter(self._locks.items()))
                if old.locked():
                    break
                self._locks.pop(key)
        else:
            self._locks.move_to_end(scope)
        return lock

    def _system_prompt(self, summary, sender_name):
        _, owner_text = load_owner()
        parts = [PERSONA]
        parts.append(
            "OWNER PROFILE (the only source of facts about the owner):\n"
            + (owner_text or "- (no owner information has been configured)")
        )
        if summary:
            parts.append("WHAT YOU KNOW ABOUT THIS CONVERSATION SO FAR:\n" + summary)
        if sender_name:
            parts.append(f"You are currently talking with: {sender_name}")
        now = datetime.now().astimezone()
        parts.append(
            f"CURRENT DATE/TIME: {now.strftime('%A, %d %B %Y, %I:%M %p')} "
            f"(UTC{now.strftime('%z')[:3]}:{now.strftime('%z')[3:]})."
        )
        if self.cfg.web_search:
            parts.append(
                "LIVE DATA: you can search the internet. For anything current or that "
                "changes (news, scores, prices, weather, releases, who holds a role, "
                "dates), search first instead of guessing, and give the answer in your own "
                "words. Don't search for casual chat or things you already know."
            )
        return "\n\n".join(parts)

    def _with_portfolio_link(self, user_text, reply):
        """Links come from application code, never from the model."""
        url = portfolio_url()
        if url and _PORTFOLIO_ASK.search(user_text) and url not in reply:
            reply = f"{reply}\n\nPortfolio: {url}"
        return reply

    # -- main entry ---------------------------------------------------------
    async def reply(self, chat_id, user_id, text, sender_name=None, private=True):
        """Return the reply text for one incoming message. Never raises."""
        text = (text or "").strip()[:_MAX_INPUT]
        if not text:
            return None
        if not self.provider.ready:
            log("Selected AI provider is not configured; cannot reply.", "error")
            return NOT_CONFIGURED
        scope = scope_key(chat_id, user_id, private)
        async with self._lock(scope):
            try:
                # DB access stays on the event loop: the project's backends (notably the
                # local-file one) are not thread-safe, and calls are small and quick.
                recent, summary = self.memory.recent(scope), self.memory.summary(scope)
                turns = [("user" if m["r"] == "u" else "model", m["t"]) for m in recent]
                turns.append(("user", text))
                answer, model = await self.provider.generate(
                    self._system_prompt(summary, sender_name), turns
                )
            except AllModelsFailed as er:
                log(f"All models failed: {er}", "error")
                return FRIENDLY_ERROR
            except Exception as er:  # noqa: BLE001 - never crash the userbot
                log(f"Chat engine error: {type(er).__name__}: {er}", "error")
                return FRIENDLY_ERROR
            answer = self._with_portfolio_link(text, answer)[:_TG_LIMIT]
            try:
                overflow = self.memory.append(scope, user_id, text, answer, model)
                if overflow:
                    self._spawn(self._summarise(scope, overflow))
            except Exception as er:  # noqa: BLE001
                log(f"Could not save history: {er}", "warning")
            return answer

    async def one_shot(self, prompt):
        """Stateless persona reply (used by the .repai command)."""
        try:
            answer, _ = await self.provider.generate(
                self._system_prompt("", None), [("user", prompt[:_MAX_INPUT])]
            )
            return answer[:_TG_LIMIT]
        except Exception as er:  # noqa: BLE001
            log(f"One-shot failed: {type(er).__name__}: {er}", "error")
            return FRIENDLY_ERROR

    # -- long-term memory ---------------------------------------------------
    def _spawn(self, coro):
        task = asyncio.get_running_loop().create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _summarise(self, scope, old_messages):
        """Fold messages that fell out of the history window into a short summary."""
        try:
            current = self.memory.summary(scope)
            transcript = "\n".join(
                ("Person: " if m["r"] == "u" else f"{BRAND}: ") + m["t"][:400]
                for m in old_messages
            )
            prompt = (
                f"CURRENT SUMMARY:\n{current or '(none)'}\n\nOLDER MESSAGES:\n{transcript}"
            )
            system = SUMMARY_INSTRUCTION.format(limit=self.cfg.summary_chars)
            text, _ = await self.provider.generate(system, [("user", prompt)])
            self.memory.set_summary(scope, text)
        except Exception as er:  # noqa: BLE001 - summary is best-effort
            log(f"Summary skipped: {type(er).__name__}", "warning")

    async def clear(self, chat_id, user_id=None, private=True):
        self.memory.clear(scope_key(chat_id, user_id, private))


_engine = None


def get_engine():
    """Process-wide engine bound to the project's existing udB."""
    global _engine
    if _engine is None:
        from pymonica import udB

        _engine = ChatEngine(udB)
        log("Chat engine ready.")
    return _engine
