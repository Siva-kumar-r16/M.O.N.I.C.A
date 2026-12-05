# M.O.N.I.C.A. - Personal AI Telegram Userbot

from . import get_help

__doc__ = get_help("help_chatbot")

from pymonica.monica import BRAND, get_config, get_engine
from pymonica.monica.providers import friendly_name

from . import LOGS, eod, get_string, inline_mention, udB, monica_cmd


@monica_cmd(pattern="repai")
async def im_lonely_chat_with_me(event):
    if event.reply_to:
        message = (await event.get_reply_message()).message
    else:
        try:
            message = event.text.split(" ", 1)[1]
        except IndexError:
            return await eod(event, get_string("tban_1"), time=10)
    reply_ = await get_engine().one_shot(message)
    await event.eor(reply_)


@monica_cmd(pattern="addai")
async def add_chatBot(event):
    await chat_bot_fn(event, type_="add")


@monica_cmd(pattern="remai")
async def rem_chatBot(event):
    await chat_bot_fn(event, type_="remov")


@monica_cmd(pattern="listai")
async def lister(event):
    key = udB.get_key("CHATBOT_USERS") or {}
    users = key.get(event.chat_id, [])
    if not users:
        return await event.eor(get_string("chab_2"), time=5)
    msg = f"**Total List Of {BRAND} Enabled Users In This Chat :**\n\n"
    for i in users:
        try:
            user = await event.client.get_entity(int(i))
            user = inline_mention(user)
        except BaseException:
            user = f"`{i}`"
        msg += f"• {user}\n"
    await event.eor(msg, link_preview=False)


@monica_cmd(pattern="monica( (.*)|$)")
async def monica_status(event):
    arg = (event.pattern_match.group(1) or "").strip().lower()
    cfg = get_config()
    if arg == "reset":
        await get_engine().clear(
            event.chat_id, event.sender_id, private=event.is_private
        )
        return await event.eor(f"{BRAND} memory for this chat cleared.", time=6)
    chain = " → ".join(friendly_name(m) for m in cfg.models)
    await event.eor(
        f"**{BRAND}**\n"
        f"• Replies: `{'on' if cfg.enabled else 'off'}` (scope: `{cfg.reply_scope}`)\n"
        f"• Models: {chain}\n"
        f"• Groq API key: `{'set' if cfg.api_key else 'missing'}`\n"
        f"• Context: `{cfg.context_messages}` msgs / `{cfg.context_chars}` chars, "
        f"history `{cfg.history_limit}`\n\n"
        "`.addai` (reply/user) enable here · `.remai` disable · "
        "`.listai` list · `.monica reset` clear this chat's memory",
        time=30,
    )


async def chat_bot_fn(event, type_):
    if event.reply_to:
        user_ = (await event.get_reply_message()).sender
    else:
        temp = event.text.split(maxsplit=1)
        try:
            user_ = await event.client.get_entity(await event.client.parse_id(temp[1]))
        except BaseException as er:
            LOGS.exception(er)
            user_ = event.chat if event.is_private else None
    if not user_:
        return await eod(
            event,
            get_string("chab_1"),
        )
    key = udB.get_key("CHATBOT_USERS") or {}
    chat = event.chat_id
    user = user_.id
    if type_ == "add":
        if key.get(chat):
            if user not in key[chat]:
                key[chat].append(user)
        else:
            key.update({chat: [user]})
    elif type_ == "remov":
        if key.get(chat):
            if user in key[chat]:
                key[chat].remove(user)
            if chat in key and not key[chat]:
                del key[chat]
    udB.set_key("CHATBOT_USERS", key)
    await event.eor(f"**{BRAND}:**\n{type_}ed {inline_mention(user_)}")
