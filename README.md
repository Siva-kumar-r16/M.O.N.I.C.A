# M.O.N.I.C.A.

**Multimodal Operational Neural Intelligence & Conversational Assistant**

M.O.N.I.C.A. is a personal AI assistant that runs on **your own Telegram account**. It is built on a plugin-based [Telethon](https://github.com/LonamiWebs/Telethon) userbot. It replies to chats on your behalf in a friendly, human tone, using the AI models from [Groq](https://groq.com). It also ships with many utility plugins (media tools, downloads, search, voice chat streaming and more).

- **AI replies:** powered by the Groq API, with automatic fallback between models.
- **Local storage:** settings, plugin state and chat memory are kept in a local file database. No Redis, MongoDB, PostgreSQL or Ollama is needed.
- **Your identity, your data:** what the assistant knows about you comes from one editable file, `pymonica/monica/owner_profile.json`.
- **80+ plugins:** admin tools, downloader, converters, PDF/image/video tools, weather, search, voice chat and more.

> ⚠️ This is a **userbot**: it logs in as your personal Telegram account. Use it responsibly and follow Telegram's Terms of Service. Never share your session string, API keys or `.env` file with anyone.

---

## Requirements

- Python 3.10 or newer
- A Telegram account
- Telegram `API_ID` and `API_HASH`, from <https://my.telegram.org> → *API development tools*
- A Groq API key, from <https://console.groq.com/keys>
- FFmpeg (only for voice chat streaming and media tools)
- An internet connection (Telegram and Groq)

---

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/Siva-kumar-r16/M.O.N.I.C.A.git
cd M.O.N.I.C.A
```

### 2. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 3. Generate a Telegram session string

The session string lets M.O.N.I.C.A. log in to your account.

```bash
python3 resources/session/ssgen.py
```

Follow the prompts (API ID, API hash, phone number, login code). Copy the session string it prints.

### 4. Create your `.env` file

Copy the example file and fill in your own values:

```bash
cp .env.example .env        # Windows: copy .env.example .env
```

| Variable | Required | Description |
|---|---|---|
| `API_ID` | ✅ | Telegram API ID |
| `API_HASH` | ✅ | Telegram API hash |
| `SESSION` | ✅ | Telegram session string from step 3 |
| `AI_PROVIDER` | ✅ | Keep as `groq` |
| `GROQ_API_KEY` | ✅ | Your Groq API key |
| `MONICA_MODEL_ORDER` | | Comma-separated Groq models, tried in order |
| `MONICA_PRIMARY_MODEL` / `MONICA_FALLBACK_MODEL` / `MONICA_THIRD_MODEL` | | Individual model choices |
| `CHATBOT_ENABLED` | | `true` or `false`, turns AI replies on or off |
| `MONICA_REPLY_SCOPE` | | `private` replies only in private chats |
| `MONICA_HISTORY_LIMIT` | | How many past messages are remembered per chat |
| `MONICA_CONTEXT_MESSAGES` / `MONICA_CONTEXT_CHARS` | | How much recent context is sent to the AI |
| `MONICA_TIMEOUT` | | AI request timeout in seconds |
| `MONICA_MAX_OUTPUT_TOKENS` | | Maximum reply length |
| `MONICA_MAX_CONCURRENCY` | | Parallel AI requests |
| `VC_SESSION`, `VCBOT` | | Voice chat streaming (optional) |
| `ADDONS` | | Enable optional add-ons |

#### Optional API keys (only if you use these features)

Add these to `.env` if you want the matching plugins to work:

```
GOOGLE_API_KEY=       # Google Images search (Custom Search API key)
GOOGLE_CX=            # Google Custom Search engine ID
GDRIVE_CLIENT_ID=     # Google Drive plugin
GDRIVE_CLIENT_SECRET= # Google Drive plugin
```

These are intentionally **not** included in the code. Create your own in the [Google Cloud Console](https://console.cloud.google.com).

### 5. Set up your owner profile

Edit `pymonica/monica/owner_profile.json` with your own details (name, role, education, company, skills, projects, links). M.O.N.I.C.A. only uses this file to talk about you, and says it doesn't know anything that isn't in it.

The tone and behaviour of the assistant can be tuned in `pymonica/monica/persona.py`.

### 6. Run

```bash
python -X utf8 -m pymonica
```

**Windows shortcuts**

- `run_monica.bat` starts the bot.
- `Start_MONICA_Watchdog.bat` starts the bot and restarts it automatically if it stops or the internet drops. Edit the `cd /d "D:\MONICA"` line to match your folder.

**Linux, hosting or containers:** `bash startup` (loads `.env` and runs the bot).

---

## Usage

The default command prefix is `.` (change it with the `HNDLR` setting). Send commands from your own account in any Telegram chat.

| Command | What it does |
|---|---|
| `.help` / `.cmds` | Show all available commands |
| `.monica` | Check M.O.N.I.C.A. status |
| `.addai` | Enable AI replies for the current person or chat |
| `.listai` | List the chats with AI replies enabled |
| `.startvc` | Start a voice chat in a group |
| `.vcplay` | Reply to an audio/video file to play it in the voice chat |
| `.vcpause` / `.vcresume` / `.vcstop` | Control voice chat playback |

Use `.help` for the complete list of plugin commands.

---

## Project structure

```
M.O.N.I.C.A/
├── pymonica/        Core: client, database, loader, AI engine (pymonica/monica/)
├── plugins/         Command plugins (admin, media, search, chatbot, vctools, ...)
├── assistant/       Assistant bot (inline mode, callbacks, games, manager)
├── vcbot/           Voice chat streaming
├── strings/         Language strings
├── addons/          Optional add-ons (addons.txt)
├── resources/       Fonts, images, session generator, startup scripts
├── tests/           Unit tests
├── .env.example     Template for your configuration
└── requirements.txt
```

---

## Tests

```bash
python -m compileall -q pymonica plugins assistant strings vcbot tests
python -m unittest discover -s tests -v
```

These checks do not replace a live test with a real Telegram account, Groq API key or group voice call.

---

## Security notes

- Never commit `.env`, `*.session`, `monica.json`, logs or downloaded media. They are already listed in `.gitignore`.
- If a token, API key or session string is ever exposed, revoke it immediately: regenerate the bot token in @BotFather, rotate the Groq key, and terminate the session in Telegram under *Settings → Devices*.
- Keep your personal details in `owner_profile.json` out of public forks, or use placeholder values.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| Bot does not start | Check that `API_ID`, `API_HASH` and `SESSION` are set in `.env` |
| No AI replies | Check `GROQ_API_KEY`, that `CHATBOT_ENABLED=true`, and that you ran `.addai` in the chat |
| Unicode errors on Windows | Start with `python -X utf8 -m pymonica` |
| Google Images or Drive plugin fails | Add your own Google keys to `.env` (see above) |
| Voice chat does not work | Install FFmpeg and `py-tgcalls`, and use a group where you can start voice chats |

---

## License

Released under the **GNU Affero General Public License v3.0**. See [LICENSE](LICENSE).

This project is built on top of open-source userbot code and libraries. Credit goes to their original authors.
