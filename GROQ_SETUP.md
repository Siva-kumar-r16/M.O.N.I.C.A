# Groq-only AI setup

1. Copy `.env.example` to `.env`.
2. Fill in Telegram `API_ID`, `API_HASH`, and `SESSION`.
3. Set `AI_PROVIDER=groq` and `GROQ_API_KEY`.
4. Start with `python -X utf8 -m pymonica`.

Only AI chat responses use the Groq API. Database and app state use the local file database. Redis, MongoDB, PostgreSQL, and Ollama are not required. Telegram and Groq need internet access. Never share `.env` or Telegram session credentials.
