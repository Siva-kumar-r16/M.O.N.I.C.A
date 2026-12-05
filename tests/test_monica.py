"""Network-free smoke tests for local configuration and provider selection."""
import asyncio
import importlib
import logging
import tempfile
import os
import pathlib
import sys
import types
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
_pkg = types.ModuleType("pymonica")
_pkg.__path__ = [str(ROOT / "pymonica")]
_pkg.LOGS = logging.getLogger("voice-test")
_pkg.vcClient = types.SimpleNamespace(me=types.SimpleNamespace(bot=False))
def _identity_decorator(*args, **kwargs):
    return lambda function: function
_pkg.monica_cmd = _identity_decorator
sys.modules.setdefault("pymonica", _pkg)
sys.modules["pymonica"].LOGS = logging.getLogger("voice-test")
sys.modules["pymonica"].vcClient = types.SimpleNamespace(me=types.SimpleNamespace(bot=False))
sys.modules["pymonica"].monica_cmd = _identity_decorator

from pymonica.monica.config import load_config  # noqa: E402
from pymonica.monica.providers import OllamaProviderManager, create_provider  # noqa: E402


class LocalConfigTests(unittest.TestCase):
    def test_groq_is_default_provider(self):
        with patch.dict(os.environ, {}, clear=True):
            cfg = load_config()
        self.assertEqual(cfg.provider, "groq")

    def test_unknown_provider_falls_back_to_groq(self):
        with patch.dict(os.environ, {"AI_PROVIDER": "unknown"}, clear=True):
            cfg = load_config()
        self.assertEqual(cfg.provider, "groq")

    def test_provider_factory_selects_local_provider(self):
        with patch.dict(os.environ, {"AI_PROVIDER": "ollama"}, clear=True):
            cfg = load_config()
        self.assertIsInstance(create_provider(cfg), OllamaProviderManager)


class _FakeResponse:
    status = 200

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def json(self):
        return {"message": {"content": "Local reply"}}

    async def text(self):
        return ""


class _FakeSession:
    def __init__(self, *args, **kwargs):
        self.request = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    def post(self, url, json):
        self.request = (url, json)
        return _FakeResponse()


class OllamaProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_generate_posts_to_local_api_and_returns_text(self):
        fake_aiohttp = types.SimpleNamespace(
            ClientSession=_FakeSession,
            ClientTimeout=lambda total: total,
        )
        with patch.dict(sys.modules, {"aiohttp": fake_aiohttp}):
            with patch.dict(os.environ, {"AI_PROVIDER": "ollama"}, clear=True):
                cfg = load_config()
            provider = OllamaProviderManager(cfg)
            answer, model = await provider.generate("system", [("user", "hello")])
        self.assertEqual(answer, "Local reply")
        self.assertEqual(model, "qwen2.5-coder:7b")

    async def test_unavailable_provider_fails_with_actionable_message(self):
        cfg = types.SimpleNamespace(
            ollama_model="qwen2.5-coder:7b",
            ollama_base_url="http://127.0.0.1:11434",
            max_concurrency=1,
            timeout=1,
            temperature=0.5,
            max_output_tokens=64,
        )
        provider = OllamaProviderManager(cfg)
        fake_aiohttp = types.SimpleNamespace(
            ClientSession=lambda **kwargs: (_ for _ in ()).throw(ConnectionError("offline")),
            ClientTimeout=lambda total: total,
        )
        with patch.dict(sys.modules, {"aiohttp": fake_aiohttp}):
            with self.assertRaises(Exception) as ctx:
                await provider.generate("system", [("user", "hello")])
        self.assertIn("Start Ollama", str(ctx.exception))


class LocalOnlyPackagingTests(unittest.TestCase):
    def test_cloud_deployment_manifests_are_absent(self):
        for name in ("render.yaml", "heroku.yml", "app.json", "Dockerfile", "docker-compose.yml"):
            self.assertFalse((ROOT / name).exists(), name)

    def test_voice_chat_source_exists(self):
        self.assertTrue((ROOT / "vcbot" / "streaming.py").is_file())

    def test_addon_loader_does_not_clone_or_install_dependencies(self):
        source = (ROOT / "pymonica" / "startup" / "loader.py").read_text(encoding="utf-8")
        self.assertNotIn("subprocess.run", source)
        self.assertNotIn("pip install", source)
        self.assertNotIn("ADDONS_URL", source)

    def test_hosting_manifests_and_heroku_dependency_are_absent(self):
        for name in ("render.yaml", "heroku.yml", "app.json", "Dockerfile", "docker-compose.yml", "health.py"):
            self.assertFalse((ROOT / name).exists(), name)
        self.assertFalse((ROOT / "pymonica" / "monica" / "health.py").exists())
        optional = (ROOT / "resources" / "startup" / "optional-requirements.txt").read_text(encoding="utf-8").lower()
        self.assertNotIn("heroku3", optional)

    def test_all_original_builtin_plugin_modules_are_present(self):
        modules = list((ROOT / "plugins").glob("*.py"))
        self.assertGreaterEqual(len(modules), 80)

    def test_twitter_search_guards_unexpected_response_shapes(self):
        source = (ROOT / "assistant" / "inlinestuff.py").read_text(encoding="utf-8")
        self.assertIn("if not isinstance(res, list):", source)
        self.assertIn("isinstance(item, dict)", source)
        self.assertIn("image_url = user.get(\"profile_image_url_https\")", source)


class _VoiceStatus:
    def __init__(self):
        self.text = ""

    async def edit(self, text):
        self.text = text
        return self


class _FakeVoiceCalls:
    def __init__(self):
        self.started = 0
        self.played = []
        self.paused = []
        self.resumed = []
        self.left = []

    async def start(self):
        self.started += 1

    async def play(self, chat_id, media):
        self.played.append((chat_id, media))

    async def pause(self, chat_id):
        self.paused.append(chat_id)

    async def resume(self, chat_id):
        self.resumed.append(chat_id)

    async def leave_call(self, chat_id):
        self.left.append(chat_id)


class VoicePluginTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.voice = importlib.import_module("vcbot.streaming")

    async def test_controller_starts_only_once(self):
        voice = self.voice
        calls = _FakeVoiceCalls()
        fake_pytgcalls = types.SimpleNamespace(PyTgCalls=lambda client: calls)
        voice._CALLS = None
        voice._CALLS_STARTED = False
        with patch.dict(sys.modules, {"pytgcalls": fake_pytgcalls}):
            self.assertIs(await voice._get_calls(), calls)
            self.assertIs(await voice._get_calls(), calls)
        self.assertEqual(calls.started, 1)

    async def test_startvc_creates_group_call_with_user_session(self):
        voice = self.voice
        calls = []
        class Client:
            me = types.SimpleNamespace(bot=False)
            async def get_input_entity(self, chat_id):
                return ("peer", chat_id)
            async def __call__(self, request):
                calls.append(request)
        voice.vcClient = Client()
        fake_phone = types.ModuleType("telethon.tl.functions.phone")
        class CreateGroupCallRequest:
            def __init__(self, **kwargs):
                self.kwargs = kwargs
        fake_phone.CreateGroupCallRequest = CreateGroupCallRequest
        class Event:
            chat_id = -100123
            async def eor(self, text):
                self.message = text
                return self
        event = Event()
        with patch.dict(sys.modules, {"telethon.tl.functions.phone": fake_phone}):
            await voice.startvc(event)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].kwargs["peer"], ("peer", -100123))
        self.assertIn("voice chat created", event.message.lower())

    async def test_pause_resume_stop_commands(self):
        voice = self.voice
        calls = _FakeVoiceCalls()
        voice._get_calls = lambda: asyncio.sleep(0, result=calls)
        class Event:
            chat_id = -100123
            async def eor(self, text):
                self.status = _VoiceStatus()
                self.status.text = text
                return self.status
        event = Event()
        await voice.vcpause(event)
        await voice.vcresume(event)
        await voice.vcstop(event)
        self.assertEqual(calls.paused, [-100123])
        self.assertEqual(calls.resumed, [-100123])
        self.assertEqual(calls.left, [-100123])

    async def test_play_command_downloads_and_sends_local_media_to_controller(self):
        voice = self.voice
        calls = _FakeVoiceCalls()
        voice._get_calls = lambda: asyncio.sleep(0, result=calls)
        with tempfile.NamedTemporaryFile(suffix=".mp3") as media_file:
            class Client:
                me = types.SimpleNamespace(bot=False)
                async def download_media(self, reply, file):
                    return media_file.name
            voice.vcClient = Client()
            fake_types = types.ModuleType("pytgcalls.types")
            fake_types.MediaStream = lambda path: ("media", path)
            fake_pkg = types.ModuleType("pytgcalls")
            fake_pkg.__path__ = []
            class Reply:
                media = True
            class Event:
                chat_id = -100456
                async def get_reply_message(self):
                    return Reply()
                async def eor(self, text):
                    return _VoiceStatus()
            with patch.dict(sys.modules, {"pytgcalls": fake_pkg, "pytgcalls.types": fake_types}):
                await voice.vcplay(Event())
            self.assertEqual(calls.played, [(-100456, ("media", media_file.name))])



if __name__ == "__main__":
    unittest.main()
