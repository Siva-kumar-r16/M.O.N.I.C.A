# Groq provider manager with ordered model fallback and bounded cooldowns.
import asyncio
import re
import time

from . import log

DEFAULT_MODELS = (
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
    "allam-2-7b",
)


def friendly_name(model_id):
    return model_id


class AllModelsFailed(Exception):
    pass


class GroqProviderManager:
    def __init__(self, config):
        self.cfg = config
        self._client = None
        self._semaphore = asyncio.Semaphore(config.max_concurrency)
        self._disabled_until = {}
        self._disabled_models = set()
        self._auth_failed = False

    @property
    def ready(self):
        return bool(self.cfg.api_key)

    def _init(self):
        if not self.ready:
            raise AllModelsFailed("GROQ_API_KEY is not configured")
        if self._client is None:
            from groq import AsyncGroq
            self._client = AsyncGroq(
                api_key=self.cfg.api_key,
                timeout=self.cfg.timeout,
                max_retries=0,
            )
            log("Groq provider initialized.")
        return self._client

    @staticmethod
    def _status(error):
        return getattr(error, "status_code", None) or getattr(
            getattr(error, "response", None), "status_code", None
        )

    def _safe_error(self, error):
        # Never include request headers or the API key in diagnostics.
        message = str(error)
        if self.cfg.api_key:
            message = message.replace(self.cfg.api_key, "***")
        return f"{type(error).__name__}: {message[:220]}"

    @staticmethod
    def _retry_after(error):
        response = getattr(error, "response", None)
        headers = getattr(response, "headers", {}) or {}
        raw = headers.get("retry-after") or headers.get("Retry-After")
        try:
            return max(1.0, float(raw)) if raw else None
        except (TypeError, ValueError):
            return None

    def _handle_failure(self, model, error):
        status = self._status(error)
        message = str(error).lower()
        now = time.monotonic()
        if status in (401, 403):
            self._auth_failed = True
            log("Groq authentication/permission failure; check GROQ_API_KEY and account access.", "error")
            return "auth"
        if status == 404 or "model_not_found" in message or "unsupported model" in message:
            self._disabled_models.add(model)
            log(f"Disabled unsupported model {model} for this runtime.", "warning")
            return "disabled"
        if status == 429:
            retry_after = self._retry_after(error)
            daily = any(term in message for term in (
                "per day", "daily", "requests per day", "tokens per day", "daily limit", "quota exceeded"
            ))
            # Avoid hammering a model after a daily quota error. Use a reported reset
            # when available; otherwise cool it down for one hour before rechecking.
            cooldown = retry_after if retry_after is not None else (3600 if daily else 60)
            self._disabled_until[model] = now + min(max(cooldown, 1), 86400)
            log(f"Groq rate/quota limit for {model}; temporarily skipping it.", "warning")
            return "rate_limit"
        if status is not None and status < 500 and status not in (408, 409, 425):
            self._disabled_models.add(model)
            log(f"Groq rejected request for {model} (HTTP {status}); disabled for this runtime.", "warning")
            return "invalid_request"
        log(f"Groq request failed for {model}: {self._safe_error(error)}", "warning")
        return "retryable"

    async def generate(self, system, turns):
        if not self.ready:
            raise AllModelsFailed("GROQ_API_KEY is not configured")
        if self._auth_failed:
            raise AllModelsFailed("Groq authentication failed; check GROQ_API_KEY")
        client = self._init()
        last_error = "no models available"
        async with self._semaphore:
            for model in self.cfg.models:
                if model in self._disabled_models:
                    continue
                if self._disabled_until.get(model, 0) > time.monotonic():
                    continue
                try:
                    text = await asyncio.wait_for(
                        self._call(client, model, system, turns),
                        timeout=self.cfg.timeout + 2,
                    )
                except asyncio.CancelledError:
                    raise
                except Exception as error:  # bounded: each model is attempted at most once
                    last_error = self._safe_error(error)
                    kind = self._handle_failure(model, error)
                    if kind == "auth":
                        break
                    continue
                if text:
                    return text, model
                last_error = "empty response"
                log(f"Groq model {model} returned no text; trying the next model.", "warning")
        raise AllModelsFailed(last_error)

    async def _call(self, client, model, system, turns):
        messages = [{"role": "system", "content": system}]
        for role, text in turns:
            messages.append({"role": "assistant" if role in ("model", "assistant") else "user", "content": text})
        result = await client.chat.completions.create(
            model=model,
            messages=messages,
            max_completion_tokens=self.cfg.max_output_tokens,
            temperature=self.cfg.temperature,
        )
        return (result.choices[0].message.content or "").strip()

    async def simple(self, prompt, system="You are a helpful assistant."):
        return await self.generate(system, [("user", prompt)])

    async def list_models(self):
        """List models exposed to the configured key for diagnostic use."""
        client = self._init()
        result = await client.models.list()
        return sorted(item.id for item in result.data)


class OllamaProviderManager:
    """Local-only Ollama chat provider; requests stay on localhost by default."""

    def __init__(self, config):
        self.cfg = config
        self._semaphore = asyncio.Semaphore(config.max_concurrency)

    @property
    def ready(self):
        return bool(self.cfg.ollama_model and self.cfg.ollama_base_url)

    def _init(self):
        # No client/network connection is created here. Ollama is contacted only per request.
        if not self.ready:
            raise AllModelsFailed("OLLAMA_MODEL or OLLAMA_BASE_URL is not configured")
        return True

    async def generate(self, system, turns):
        if not self.ready:
            raise AllModelsFailed("Ollama is not configured")
        try:
            import aiohttp
        except ImportError as er:
            raise AllModelsFailed("aiohttp is required for the local Ollama provider") from er

        messages = [{"role": "system", "content": system}]
        for role, content in turns:
            messages.append({"role": "assistant" if role in ("model", "assistant") else "user", "content": content})
        payload = {
            "model": self.cfg.ollama_model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": self.cfg.temperature,
                "num_predict": self.cfg.max_output_tokens,
            },
        }
        timeout = aiohttp.ClientTimeout(total=self.cfg.timeout)
        async with self._semaphore:
            try:
                async with aiohttp.ClientSession(timeout=timeout) as session:
                    async with session.post(
                        f"{self.cfg.ollama_base_url}/api/chat", json=payload
                    ) as response:
                        if response.status != 200:
                            detail = (await response.text())[:200]
                            raise AllModelsFailed(
                                f"Ollama returned HTTP {response.status}: {detail}"
                            )
                        data = await response.json()
            except asyncio.CancelledError:
                raise
            except AllModelsFailed:
                raise
            except Exception as er:
                raise AllModelsFailed(
                    f"Cannot reach local Ollama at {self.cfg.ollama_base_url}. "
                    f"Start Ollama and pull {self.cfg.ollama_model}. ({type(er).__name__})"
                ) from er
        answer = ((data.get("message") or {}).get("content") or "").strip()
        if not answer:
            raise AllModelsFailed("Ollama returned an empty response")
        return answer, self.cfg.ollama_model

    async def simple(self, prompt, system="You are a helpful assistant."):
        return await self.generate(system, [("user", prompt)])

    async def list_models(self):
        try:
            import aiohttp
        except ImportError as er:
            raise AllModelsFailed("aiohttp is required for the local Ollama provider") from er
        timeout = aiohttp.ClientTimeout(total=self.cfg.timeout)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(f"{self.cfg.ollama_base_url}/api/tags") as response:
                response.raise_for_status()
                data = await response.json()
        return sorted(item.get("name", "") for item in data.get("models", []))


def create_provider(config):
    """Select the configured provider. Groq API is the default."""
    if getattr(config, "provider", "groq") == "groq":
        return GroqProviderManager(config)
    return OllamaProviderManager(config)
