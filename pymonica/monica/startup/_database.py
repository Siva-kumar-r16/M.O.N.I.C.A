# M.O.N.I.C.A. - Personal AI Telegram Userbot

import ast
import os
import sys

from .. import run_as_module
from . import *

if run_as_module:
    from ..configs import Var


# Local-only database backend. No Redis, MongoDB, or SQL services are used.
Database = None
try:
    from localdb import Database
except ImportError:
    LOGS.info("Installing local file database dependency.")
    os.system(f"{sys.executable} -m pip install -q localdb.json")
    from localdb import Database

# --------------------------------------------------------------------------------------------- #


class _BaseDatabase:
    def __init__(self, *args, **kwargs):
        self._cache = {}

    def get_key(self, key):
        if key in self._cache:
            return self._cache[key]
        value = self._get_data(key)
        self._cache.update({key: value})
        return value

    def re_cache(self):
        self._cache.clear()
        for key in self.keys():
            self._cache.update({key: self.get_key(key)})

    def ping(self):
        return 1

    @property
    def usage(self):
        return 0

    def keys(self):
        return []

    def del_key(self, key):
        if key in self._cache:
            del self._cache[key]
        self.delete(key)
        return True

    def _get_data(self, key=None, data=None):
        if key:
            data = self.get(str(key))
        if data and isinstance(data, str):
            try:
                data = ast.literal_eval(data)
            except BaseException:
                pass
        return data

    def set_key(self, key, value, cache_only=False):
        value = self._get_data(data=value)
        self._cache[key] = value
        if cache_only:
            return
        return self.set(str(key), str(value))

    def rename(self, key1, key2):
        _ = self.get_key(key1)
        if _:
            self.del_key(key1)
            self.set_key(key2, _)
            return 0
        return 1


class LocalDB(_BaseDatabase):
    def __init__(self):
        try:
            self.db = Database("monica")
        except SyntaxError:
            # The local file is empty/corrupt (e.g. the app was killed mid-write).
            # Keep a backup and start with a fresh database instead of crashing.
            import os
            import time

            for name in ("monica.json", "monica"):
                if os.path.exists(name):
                    os.replace(name, f"{name}.corrupt-{int(time.time())}")
            LOGS.warning("[M.O.N.I.C.A.] Local database was corrupt; started a new one.")
            self.db = Database("monica")
        self.get = self.db.get
        self.set = self.db.set
        self.delete = self.db.delete
        super().__init__()

    @property
    def name(self):
        return "LocalDB"

    def keys(self):
        try:
            raw = self.db._raw_data()
            if isinstance(raw, dict):
                return list(raw.keys())
        except Exception:
            pass
        return list(self._cache.keys())

    def __repr__(self):
        return f"<M.O.N.I.C.A..LocalDB\n -total_keys: {len(self.keys())}\n>"


def MonicaDB():
    """Always use the local file database; no external database services."""
    return LocalDB()


# --------------------------------------------------------------------------------------------- #
