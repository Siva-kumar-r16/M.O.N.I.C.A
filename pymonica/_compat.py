# M.O.N.I.C.A. - compatibility helpers
#
# Telethon >= 1.45 replaced the old per-kind keyboard button classes with a
# single ``KeyboardInlineButton(text, type)`` constructor. Telethon-Patch still
# imports two of the old names (``InputKeyboardButtonUserProfile`` and
# ``KeyboardButtonSimpleWebView``) and therefore fails to import.
#
# This shim defines those two names ONLY when they are missing, as thin
# subclasses of ``KeyboardInlineButton`` that build the modern equivalent. On
# older Telethon versions that still ship the original classes, nothing changes.


def apply_telethon_patch_compat():
    from telethon.tl import types

    if hasattr(types, "InputKeyboardButtonUserProfile") and hasattr(
        types, "KeyboardButtonSimpleWebView"
    ):
        return

    base = getattr(types, "KeyboardInlineButton", None)
    if base is None:  # unknown Telethon layout; let telethonpatch decide
        return

    if not hasattr(types, "InputKeyboardButtonUserProfile"):

        class InputKeyboardButtonUserProfile(base):
            def __init__(self, text, user_id, style=None):
                super().__init__(
                    text, types.InputInlineButtonTypeUserProfile(user_id), style
                )

        types.InputKeyboardButtonUserProfile = InputKeyboardButtonUserProfile

    if not hasattr(types, "KeyboardButtonSimpleWebView"):

        class KeyboardButtonSimpleWebView(base):
            def __init__(self, text, url, style=None):
                super().__init__(text, types.InlineButtonTypeWebView(url), style)

        types.KeyboardButtonSimpleWebView = KeyboardButtonSimpleWebView
