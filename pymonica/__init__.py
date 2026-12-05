# M.O.N.I.C.A. - Personal AI Telegram Userbot

import os
import sys
import logging

# Telethon emits a routine "Got difference for channel" INFO line every minute.
# Keep warnings and errors visible, but suppress that noisy logger at INFO level.
logging.getLogger("Telethon.client.updates").setLevel(logging.WARNING)
from ._compat import apply_telethon_patch_compat

apply_telethon_patch_compat()

import contextlib  # noqa: E402
import io  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):  # silence the library's own banner
    import telethonpatch  # noqa: E402,F401
from .version import __version__

run_as_module = __package__ in sys.argv or sys.argv[0] == "-m"


class ULTConfig:
    lang = "en"
    thumb = "resources/extras/monica.jpg"  # internal asset path


if run_as_module:
    import time

    from .configs import Var
    from .startup import *
    from .startup._database import MonicaDB
    from .startup.BaseClient import MonicaClient
    from .startup.connections import validate_session, vc_connection
    from .startup.funcs import _version_changes, autobot, enable_inline, update_envs
    from .version import monica_version

    if not os.path.exists("./plugins"):
        LOGS.error(
            "'plugins' folder not found!\nMake sure that, you are on correct path."
        )
        exit()

    start_time = time.time()
    _ult_cache = {}
    _ignore_eval = []

    udB = MonicaDB()
    update_envs()

    LOGS.info(f"Connecting to {udB.name}...")
    if udB.ping():
        LOGS.info(f"Connected to {udB.name} Successfully!")

    BOT_MODE = udB.get_key("BOTMODE")
    DUAL_MODE = udB.get_key("DUAL_MODE")

    # M.O.N.I.C.A. runs through the owner's own Telegram user account. A separate
    # assistant bot is only used when BOT_TOKEN is provided (or USER_MODE=false).
    _um_env = (os.environ.get("USER_MODE") or "").strip().lower()
    if _um_env:
        USER_MODE = _um_env in ("1", "true", "yes", "on")
    else:
        USER_MODE = udB.get_key("USER_MODE")
        if USER_MODE is None and not BOT_MODE and not udB.get_key("BOT_TOKEN"):
            USER_MODE = True
    if USER_MODE:
        DUAL_MODE = False

    if BOT_MODE:
        if DUAL_MODE:
            udB.del_key("DUAL_MODE")
            DUAL_MODE = False
        monica_bot = None

        if not udB.get_key("BOT_TOKEN"):
            LOGS.critical(
                '"BOT_TOKEN" not Found! Please add it, in order to use "BOTMODE"'
            )

            sys.exit()
    else:
        monica_bot = MonicaClient(
            validate_session(Var.SESSION, LOGS),
            udB=udB,
            app_version=monica_version,
            device_model="M.O.N.I.C.A.",
        )
        if not USER_MODE:
            monica_bot.run_in_loop(autobot())

    if USER_MODE:
        asst = monica_bot
    else:
        asst = MonicaClient("asst", bot_token=udB.get_key("BOT_TOKEN"), udB=udB)

    if BOT_MODE:
        monica_bot = asst
        if udB.get_key("OWNER_ID"):
            try:
                monica_bot.me = monica_bot.run_in_loop(
                    monica_bot.get_entity(udB.get_key("OWNER_ID"))
                )
            except Exception as er:
                LOGS.exception(er)
    elif not asst.me.bot_inline_placeholder and asst._bot:
        monica_bot.run_in_loop(enable_inline(monica_bot, asst.me.username))

    vcClient = vc_connection(udB, monica_bot)

    _version_changes(udB)

    HNDLR = udB.get_key("HNDLR") or "."
    DUAL_HNDLR = udB.get_key("DUAL_HNDLR") or "/"
    SUDO_HNDLR = udB.get_key("SUDO_HNDLR") or HNDLR

    # Export command decorator for bundled plugins such as vcbot.streaming.
    from ._misc._decorators import monica_cmd
else:

    from logging import getLogger

    LOGS = getLogger("pymonica")

    monica_bot = asst = udB = vcClient = None
