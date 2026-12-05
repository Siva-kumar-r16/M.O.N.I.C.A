# M.O.N.I.C.A. - Personal AI Telegram Userbot

from telethon import Button, custom

from plugins import ATRA_COL, InlinePlugin
from pymonica import *
from pymonica import _ult_cache
from pymonica._misc import owner_and_sudos
from pymonica._misc._assistant import asst_cmd, callback, in_pattern
from pymonica.fns.helper import *
from pymonica.fns.tools import get_stored_file
from strings import get_languages, get_string

OWNER_NAME = monica_bot.full_name
OWNER_ID = monica_bot.uid

AST_PLUGINS = {}


async def setit(event, name, value):
    try:
        udB.set_key(name, value)
    except BaseException as er:
        LOGS.exception(er)
        return await event.edit("`Something Went Wrong`")


def get_back_button(name):
    return [Button.inline("« Bᴀᴄᴋ", data=f"{name}")]
