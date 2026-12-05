# M.O.N.I.C.A. - Personal AI Telegram Userbot

from . import *


def main():
    import os
    import sys
    import time

    from .fns.helper import bash, time_formatter, updater
    from .startup.funcs import (
        WasItRestart,
        autopilot,
        customize,
        plug,
        ready,
        startup_stuff,
    )
    from .startup.loader import load_other_plugins

    try:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
    except ImportError:
        AsyncIOScheduler = None

    # Option to Auto Update On Restarts..
    if (
        udB.get_key("UPDATE_ON_RESTART")
        and os.path.exists(".git")
        and monica_bot.run_in_loop(updater())
    ):
        monica_bot.run_in_loop(bash("bash installer.sh"))

        os.execl(sys.executable, sys.executable, "-m", "pymonica")

    LOGS.info("[M.O.N.I.C.A.] Starting...")
    monica_bot.run_in_loop(startup_stuff())

    monica_bot.me.phone = None

    if not monica_bot.me.bot:
        udB.set_key("OWNER_ID", monica_bot.uid)

    LOGS.info("Initialising...")

    monica_bot.run_in_loop(autopilot())

    pmbot = udB.get_key("PMBOT")
    manager = udB.get_key("MANAGER")
    addons_setting = udB.get_key("ADDONS")
    addons = Var.ADDONS if addons_setting is None else addons_setting
    vcbot_setting = udB.get_key("VCBOT")
    vcbot = Var.VCBOT if vcbot_setting is None else vcbot_setting
    if (HOSTED_ON == "termux" or udB.get_key("LITE_DEPLOY")) and udB.get_key(
        "EXCLUDE_OFFICIAL"
    ) is None:
        _plugins = "autocorrect autopic audiotools compressor forcesubscribe fedutils gdrive glitch instagram nsfwfilter nightmode pdftools profanityfilter writer youtube"
        udB.set_key("EXCLUDE_OFFICIAL", _plugins)

    load_other_plugins(addons=addons, pmbot=pmbot, manager=manager, vcbot=vcbot)

    from .monica.startup import init_monica

    init_monica(monica_bot.loop, udB)

    suc_msg = """
            ----------------------------------------------------------------------
                M.O.N.I.C.A. is ready.
            ----------------------------------------------------------------------
    """

    # for channel plugins
    plugin_channels = udB.get_key("PLUGIN_CHANNEL")

    # Customize assistant bot (no-op in user-account mode)...
    monica_bot.run_in_loop(customize())

    # Load Addons from Plugin Channels.
    if plugin_channels:
        monica_bot.run_in_loop(plug(plugin_channels))

    # Send/Ignore Deploy Message..
    if not udB.get_key("LOG_OFF"):
        monica_bot.run_in_loop(ready())

    # Edit Restarting Message (if It's restarting)
    monica_bot.run_in_loop(WasItRestart(udB))

    try:
        udB.re_cache()
    except BaseException:
        pass

    LOGS.info(
        f"[M.O.N.I.C.A.] Started in {time_formatter((time.time() - start_time)*1000)}."
    )
    LOGS.info(suc_msg)


if __name__ == "__main__":
    main()

    asst.run()
