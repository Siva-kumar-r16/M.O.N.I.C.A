# M.O.N.I.C.A. - Personal AI Telegram Userbot

import os

from decouple import config
from git import Repo

from .. import *
from ..dB._core import HELP
from ..loader import Loader
from . import *
from .utils import load_addons


def _after_load(loader, module, plugin_name=""):
    if not module or plugin_name.startswith("_"):
        return
    from strings import get_help

    if doc_ := get_help(plugin_name) or module.__doc__:
        try:
            doc = doc_.format(i=HNDLR)
        except Exception as er:
            loader._logger.exception(er)
            loader._logger.info(f"Error in {plugin_name}: {module}")
            return
        if loader.key in HELP.keys():
            update_cmd = HELP[loader.key]
            try:
                update_cmd.update({plugin_name: doc})
            except BaseException as er:
                loader._logger.exception(er)
        else:
            try:
                HELP.update({loader.key: {plugin_name: doc}})
            except BaseException as em:
                loader._logger.exception(em)


def load_other_plugins(addons=None, pmbot=None, manager=None, vcbot=None):

    # for official
    _exclude = udB.get_key("EXCLUDE_OFFICIAL") or config("EXCLUDE_OFFICIAL", None)
    _exclude = _exclude.split() if _exclude else []

    # "INCLUDE_ONLY" was added to reduce Big List in "EXCLUDE_OFFICIAL" Plugin
    _in_only = udB.get_key("INCLUDE_ONLY") or config("INCLUDE_ONLY", None)
    _in_only = _in_only.split() if _in_only else []
    Loader().load(include=_in_only, exclude=_exclude, after_load=_after_load)

    # for assistant
    if not USER_MODE and not udB.get_key("DISABLE_AST_PLUGINS"):
        _ast_exc = ["pmbot"]
        if _in_only and "games" not in _in_only:
            _ast_exc.append("games")
        Loader(path="assistant").load(
            log=False, exclude=_ast_exc, after_load=_after_load
        )

    # Add-ons are loaded only from the local ./addons directory in this edition.
    # No git clone/pull or automatic dependency installation occurs at startup.
    if addons:
        if not os.path.isdir("addons"):
            os.makedirs("addons", exist_ok=True)
        _exclude = udB.get_key("EXCLUDE_ADDONS")
        _exclude = _exclude.split() if _exclude else []
        _in_only = udB.get_key("INCLUDE_ADDONS")
        _in_only = _in_only.split() if _in_only else []

        Loader(path="addons", key="Addons").load(
            func=load_addons,
            include=_in_only,
            exclude=_exclude,
            after_load=_after_load,
            load_all=True,
        )

    if not USER_MODE:
        # group manager
        if manager:
            Loader(path="assistant/manager", key="Group Manager").load()

        # chat via assistant
        if pmbot:
            Loader(path="assistant/pmbot.py").load(log=False)

    # Voice-chat bot is an optional component. Do not abort normal startup
    # when its separate source folder or dependency is absent.
    if vcbot and (vcClient and not vcClient.me.bot):
        if not os.path.isdir("vcbot"):
            LOGS.info("[M.O.N.I.C.A.] VCBot folder not found; skipping optional voice-chat features.")
        else:
            try:
                import pytgcalls  # ignore: pylint

                os.makedirs("vcbot/downloads", exist_ok=True)
                Loader(path="vcbot", key="VCBot").load(after_load=_after_load)
            except ModuleNotFoundError:
                LOGS.warning("[M.O.N.I.C.A.] PyTgCalls is not installed; skipping optional VCBot features.")
            except Exception:
                LOGS.exception("[M.O.N.I.C.A.] Failed to load optional VCBot features.")
