# Conversation history + rolling long-term summary.
#
# Stored through the project's existing key-value database (udB), so it persists in
# whichever backend is configured (Redis / Mongo / Postgres / local file) and survives
# process restarts. Nothing is kept only in RAM.
#
#   MONICA_H_<scope>  -> list of recent messages (bounded)
#   MONICA_S_<scope>  -> short rolling summary of older messages (long-term memory)
#
# <scope> is the chat id for private chats and "<chat>_<user>" in groups, so
# different people never share a conversation.

import re
import time

_MSG_CAP = 2000  # max stored characters per message
_TRIM_BATCH = 10  # trim in batches so summarising happens rarely


def scope_key(chat_id, user_id=None, private=True):
    raw = str(chat_id) if private or user_id is None else f"{chat_id}_{user_id}"
    return re.sub(r"[^0-9A-Za-z_]", "", raw.replace("-", "m"))


class ChatMemory:
    def __init__(self, db, config):
        self.db = db
        self.cfg = config

    # -- keys ---------------------------------------------------------------
    @staticmethod
    def _h(scope):
        return f"MONICA_H_{scope}"

    @staticmethod
    def _s(scope):
        return f"MONICA_S_{scope}"

    # -- recent history -----------------------------------------------------
    def history(self, scope):
        data = self.db.get_key(self._h(scope))
        return data if isinstance(data, list) else []

    def recent(self, scope):
        """Newest messages that fit MONICA_CONTEXT_MESSAGES / MONICA_CONTEXT_CHARS."""
        picked, used = [], 0
        for item in reversed(self.history(scope)):
            if len(picked) >= self.cfg.context_messages:
                break
            size = len(item.get("t", ""))
            if picked and used + size > self.cfg.context_chars:
                break
            picked.append(item)
            used += size
        picked.reverse()
        while picked and picked[0].get("r") != "u":  # must start with the user
            picked.pop(0)
        return picked

    def append(self, scope, user_id, user_text, reply_text, model):
        """Store one exchange. Returns messages trimmed off (to be summarised)."""
        now = int(time.time())
        items = self.history(scope) + [
            {"r": "u", "t": user_text[:_MSG_CAP], "ts": now, "uid": user_id},
            {"r": "m", "t": reply_text[:_MSG_CAP], "ts": now, "md": model},
        ]
        overflow = []
        if len(items) > self.cfg.history_limit + _TRIM_BATCH:
            cut = len(items) - self.cfg.history_limit
            while cut < len(items) and items[cut].get("r") != "u":
                cut += 1
            overflow, items = items[:cut], items[cut:]
        self.db.set_key(self._h(scope), items)
        return overflow

    # -- long-term summary --------------------------------------------------
    def summary(self, scope):
        value = self.db.get_key(self._s(scope))
        return value if isinstance(value, str) else ""

    def set_summary(self, scope, text):
        self.db.set_key(self._s(scope), text[: self.cfg.summary_chars])

    def clear(self, scope):
        for key in (self._h(scope), self._s(scope)):
            if self.db.get_key(key) is not None:
                self.db.del_key(key)
