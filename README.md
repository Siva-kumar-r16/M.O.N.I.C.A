# M.O.N.I.C.A. — Groq AI + Local Database Edition

M.O.N.I.C.A. runs on your Windows PC. **Groq is used only for AI chat responses.** Application settings, plugin state, and chat memory are stored in the local file database. No Redis, MongoDB, PostgreSQL, or Ollama is required.

## Setup (Windows)

1. Copy `.env.example` to `.env`.
2. Set `API_ID`, `API_HASH`, and `SESSION` for Telegram.
3. Set `AI_PROVIDER=groq` and add your `GROQ_API_KEY`.
4. Install dependencies: `python -m pip install -r requirements.txt`.
5. Start: `python -X utf8 -m pymonica`.

Telegram and Groq require an internet connection. Other local settings and database storage remain on this computer. Plugins that call external websites or APIs still need internet and may need their own API keys. Keep `.env`, Telegram session strings, logs, and database files private.

## Voice chat

Voice streaming requires Telegram connectivity, a logged-in user session, PyTgCalls, and FFmpeg. In a supported group, use `.startvc`, then reply to an audio/video file with `.vcplay`; `.vcpause`, `.vcresume`, and `.vcstop` control playback.

## Checks

```bat
python -m compileall -q pymonica plugins assistant strings vcbot tests
python -m unittest discover -s tests -v
```

These checks do not replace a real Telegram, Groq API, or group voice-call test.
