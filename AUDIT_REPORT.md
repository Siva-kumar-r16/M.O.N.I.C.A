# Build notes

- AI chat provider is Groq (`AI_PROVIDER=groq`, `GROQ_API_KEY`).
- The database backend is local file storage only. Redis, MongoDB, and SQL database backends/dependencies are removed from this build.
- Ollama is not required.
- Voice streaming depends on Telegram, PyTgCalls, and FFmpeg; this archive has not been live-tested against the user's Telegram account or group call.
- Run `python -m compileall -q pymonica plugins assistant strings vcbot tests` and `python -m unittest discover -s tests -v` to perform local checks. Live Groq, Telegram, third-party plugin, and audio streaming behavior still requires real integration tests.
