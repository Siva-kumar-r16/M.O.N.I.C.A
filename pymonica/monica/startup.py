# M.O.N.I.C.A. - Personal AI Telegram Userbot

from . import BRAND, log
from .config import get_config
from .owner import load_owner


def init_monica(loop, udB):
    cfg = get_config()
    log("Configuration loaded.")

    if cfg.provider == "ollama":
        log(f"Local AI provider selected: Ollama at {cfg.ollama_base_url} (model: {cfg.ollama_model}).")
    elif not cfg.api_key:
        log("AI_PROVIDER=groq but GROQ_API_KEY is not set - AI replies are disabled.", "warning")
    if not cfg.enabled:
        log("CHATBOT_ENABLED is false - automatic replies are off (commands still work).")

    data, _ = load_owner()
    log(f"Owner profile loaded ({data.get('name') or 'unnamed'}).")

    try:
        from .engine import get_engine

        engine = get_engine()
        if engine.provider.ready:
            engine.provider._init()  # builds the client; makes no network call
    except Exception as er:  # noqa: BLE001 - AI setup must never block the userbot
        log(f"AI provider setup problem: {type(er).__name__}: {er}", "error")

    log(f"{BRAND} is ready.")
