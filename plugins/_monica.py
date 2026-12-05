# M.O.N.I.C.A. - Personal AI Telegram Userbot

from telethon.errors import (
    BotMethodInvalidError,
    ChatSendInlineForbiddenError,
    ChatSendMediaForbiddenError,
)

from pymonica.monica.owner import link_buttons

from . import LOG_CHANNEL, LOGS, Button, asst, eor, get_string, monica_cmd

REPOMSG = """
• **M.O.N.I.C.A.** •
• Multimodal Operational Neural Intelligence & Conversational Assistant
• Personal AI assistant for Telegram.
"""

RP_BUTTONS = link_buttons(Button)

ULTSTRING = """🎇 **Thanks for Deploying M.O.N.I.C.A.!**

• Here, are the Some Basic stuff from, where you can Know, about its Usage."""


@monica_cmd(
    pattern="repo$",
    manager=True,
)
async def repify(e):
    try:
        q = await e.client.inline_query(asst.me.username, "")
        await q[0].click(e.chat_id)
        return await e.delete()
    except (
        ChatSendInlineForbiddenError,
        ChatSendMediaForbiddenError,
        BotMethodInvalidError,
    ):
        pass
    except Exception as er:
        LOGS.info(f"Error while repo command : {str(er)}")
    await e.eor(REPOMSG)


@monica_cmd(pattern="intro$")
async def monica_intro(rs):
    button = Button.inline("Start >>", "initft_2")
    msg = await asst.send_message(
        LOG_CHANNEL,
        ULTSTRING,
        file="resources/extras/monica.jpg",
        buttons=button,
    )
    if not (rs.chat_id == LOG_CHANNEL and rs.client._bot):
        await eor(rs, f"**[Click Here]({msg.message_link})**")
