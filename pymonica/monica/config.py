# M.O.N.I.C.A. configuration - everything comes from environment variables / .env

import os
from dataclasses import dataclass

_TRUE = {"1", "true", "yes", "on", "y"}


def _env(name, default=None):
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return default
    return value.strip()


def _bool(name, default):
    value = _env(name)
    return default if value is None else value.lower() in _TRUE


def _int(name, default, minimum=0):
    try:
        return max(minimum, int(_env(name, default)))
    except (TypeError, ValueError):
        return default


def _float(name, default, minimum=1.0):
    try:
        return max(minimum, float(_env(name, default)))
    except (TypeError, ValueError):
        return default


def _model_id(value):
    return value.strip() if value else value


def _models(value):
    defaults = (
        "openai/gpt-oss-120b",
        "openai/gpt-oss-20b",
        "qwen/qwen3.8-27b",
        "allam-2-7b",
    )
    values = tuple(part.strip() for part in (value or "").split(",") if part.strip())
    return values or defaults


@dataclass(frozen=True)
class MonicaConfig:
    provider: str
    api_key: str
    ollama_base_url: str
    ollama_model: str
    primary_model: str
    fallback_model: str
    final_model: str
    enabled: bool
    reply_scope: str  # "private" (every 1-to-1 chat, default) | "listed" (.addai users only)
    history_limit: int
    context_messages: int
    context_chars: int
    summary_chars: int
    timeout: float
    max_concurrency: int
    max_output_tokens: int
    temperature: float
    web_search: bool

    model_order: tuple = ()

    @property
    def models(self):
        """Fallback chain, in order, without blanks/duplicates."""
        chain = []
        order = self.model_order or (
            self.primary_model, self.fallback_model, self.final_model, "allam-2-7b"
        )
        for model in order:
            if model and model not in chain:
                chain.append(model)
        return chain


def load_config():
    scope = (_env("MONICA_REPLY_SCOPE", "private") or "private").lower()
    if scope not in ("listed", "private"):
        scope = "private"
    provider = (_env("AI_PROVIDER", "groq") or "groq").lower()
    if provider not in ("ollama", "groq"):
        provider = "groq"
    return MonicaConfig(
        provider=provider,
        api_key=_env("GROQ_API_KEY", "") or "",
        ollama_base_url=(_env("OLLAMA_BASE_URL", "http://127.0.0.1:11434") or "http://127.0.0.1:11434").rstrip("/"),
        ollama_model=_env("OLLAMA_MODEL", "qwen2.5-coder:7b") or "qwen2.5-coder:7b",
        primary_model=_model_id(_env("MONICA_PRIMARY_MODEL", "openai/gpt-oss-120b")),
        fallback_model=_model_id(_env("MONICA_FALLBACK_MODEL", "openai/gpt-oss-20b")),
        final_model=_model_id(_env("MONICA_THIRD_MODEL", "qwen/qwen3.8-27b")),
        enabled=_bool("CHATBOT_ENABLED", True),
        reply_scope=scope,
        history_limit=_int("MONICA_HISTORY_LIMIT", 40, 2),
        context_messages=_int("MONICA_CONTEXT_MESSAGES", 12, 1),
        context_chars=_int("MONICA_CONTEXT_CHARS", 6000, 500),
        summary_chars=_int("MONICA_SUMMARY_CHARS", 1200, 200),
        timeout=_float("MONICA_TIMEOUT", 30.0, 5.0),
        max_concurrency=_int("MONICA_MAX_CONCURRENCY", 3, 1),
        max_output_tokens=_int("MONICA_MAX_OUTPUT_TOKENS", 512, 64),
        temperature=_float("MONICA_TEMPERATURE", 0.8, 0.0),
        web_search=False,
        model_order=_models(_env("MONICA_MODEL_ORDER", "openai/gpt-oss-120b,openai/gpt-oss-20b,qwen/qwen3.8-27b,allam-2-7b")),
    )


_config = None


def get_config(reload=False):
    global _config
    if _config is None or reload:
        _config = load_config()
    return _config
