# M.O.N.I.C.A. - Personal AI Telegram Userbot

"""
Exceptions which can be raised by py-M.O.N.I.C.A. Itself.
"""


class pymonicaError(Exception):
    ...


class DependencyMissingError(ImportError):
    ...


class RunningAsFunctionLibError(pymonicaError):
    ...
