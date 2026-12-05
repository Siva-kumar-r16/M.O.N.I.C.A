# M.O.N.I.C.A. - Personal AI Telegram Userbot

import re

from . import *

STRINGS = {
    1: """🎇 **Thanks for Deploying M.O.N.I.C.A.!**

• Here, are the Some Basic stuff from, where you can Know, about its Usage.""",
    2: """🎉** About M.O.N.I.C.A.**

🧿 M.O.N.I.C.A. (Multimodal Operational Neural Intelligence & Conversational Assistant) is a personal AI assistant that runs on your own Telegram account, on top of a pluggable Telethon userbot.""",
    3: f"""**💡• Tips •**

-> Enable replies for a person with `{HNDLR}addai`
-> Check status with `{HNDLR}monica`
-> Edit what M.O.N.I.C.A. knows about you in `pymonica/monica/owner_profile.json`""",
    4: f"""• `To Know All Available Commands`

  - `{HNDLR}help`
  - `{HNDLR}cmds`""",
    5: """• **For Any Other Query or Suggestion**
  - Ask the owner.

• Thanks for Reaching till END.""",
}


@callback(re.compile("initft_(\\d+)"))
async def init_depl(e):
    CURRENT = int(e.data_match.group(1))
    if CURRENT == 5:
        return await e.edit(
            STRINGS[5],
            buttons=Button.inline("<< Back", "initbk_4"),
            link_preview=False,
        )

    await e.edit(
        STRINGS[CURRENT],
        buttons=[
            Button.inline("<<", f"initbk_{str(CURRENT - 1)}"),
            Button.inline(">>", f"initft_{str(CURRENT + 1)}"),
        ],
        link_preview=False,
    )


@callback(re.compile("initbk_(\\d+)"))
async def ineiq(e):
    CURRENT = int(e.data_match.group(1))
    if CURRENT == 1:
        return await e.edit(
            STRINGS[1],
            buttons=Button.inline("Start Back >>", "initft_2"),
            link_preview=False,
        )

    await e.edit(
        STRINGS[CURRENT],
        buttons=[
            Button.inline("<<", f"initbk_{str(CURRENT - 1)}"),
            Button.inline(">>", f"initft_{str(CURRENT + 1)}"),
        ],
        link_preview=False,
    )
