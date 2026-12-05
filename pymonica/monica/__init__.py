# M.O.N.I.C.A. - Multimodal Operational Neural Intelligence & Conversational Assistant
#
# Chat Engine -> Persona + Owner Profile + Memory -> Groq API by default (Ollama optional).
# The Telegram side (plugins/chatbot.py) only forwards messages to ``get_engine()``.

from logging import getLogger

BRAND = "M.O.N.I.C.A."
FULL_NAME = "Multimodal Operational Neural Intelligence & Conversational Assistant"

LOGS = getLogger("MONICA")


def log(message, level="info"):
    """Log with the standard [M.O.N.I.C.A.] prefix."""
    getattr(LOGS, level)(f"[{BRAND}] {message}")


from .config import MonicaConfig, get_config  # noqa: E402
from .engine import ChatEngine, get_engine  # noqa: E402

__all__ = [
    "BRAND",
    "FULL_NAME",
    "LOGS",
    "log",
    "MonicaConfig",
    "get_config",
    "ChatEngine",
    "get_engine",
]
