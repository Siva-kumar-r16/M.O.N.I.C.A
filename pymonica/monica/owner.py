# Loads the editable owner profile (owner_profile.json) and renders it for the prompt.

import json
import os

from . import log

DEFAULT_PATH = os.path.join(os.path.dirname(__file__), "owner_profile.json")

_cache = {"mtime": None, "data": {}, "text": ""}


def _path():
    return os.environ.get("MONICA_OWNER_PROFILE") or DEFAULT_PATH


def _empty(value):
    return value in (None, "", [], {})


def _render(value, indent=0):
    pad = "  " * indent
    lines = []
    if isinstance(value, dict):
        for key, val in value.items():
            if str(key).startswith("_") or _empty(val):
                continue
            label = str(key).replace("_", " ")
            if isinstance(val, (dict, list)):
                lines.append(f"{pad}- {label}:")
                lines.extend(_render(val, indent + 1))
            else:
                lines.append(f"{pad}- {label}: {val}")
    elif isinstance(value, list):
        for item in value:
            if _empty(item):
                continue
            if isinstance(item, dict):
                parts = [f"{k}: {v}" for k, v in item.items() if not _empty(v)]
                lines.append(f"{pad}- " + "; ".join(parts))
            else:
                lines.append(f"{pad}- {item}")
    return lines


def load_owner(force=False):
    """Return (data, prompt_text). Re-reads the file only when it changed."""
    path = _path()
    try:
        mtime = os.path.getmtime(path)
    except OSError:
        if _cache["mtime"] != -1:
            log(f"Owner profile not found at {path}", "warning")
        _cache.update(mtime=-1, data={}, text="")
        return _cache["data"], _cache["text"]
    if force or _cache["mtime"] != mtime:
        try:
            with open(path, encoding="utf-8") as file:
                data = json.load(file)
            if not isinstance(data, dict):
                raise ValueError("owner profile must be a JSON object")
        except Exception as er:
            log(f"Could not read owner profile: {er}", "error")
            data = _cache["data"]  # keep last good copy
        _cache.update(mtime=mtime, data=data, text="\n".join(_render(data)))
    return _cache["data"], _cache["text"]


def portfolio_url():
    data, _ = load_owner()
    return (data.get("portfolio") or "").strip()


def link_buttons(Button):
    """Inline URL buttons built from the owner profile (portfolio / GitHub)."""
    data, _ = load_owner()
    row = []
    for label, key in (("Portfolio", "portfolio"), ("GitHub", "github")):
        url = (data.get(key) or "").strip()
        if url.startswith("http"):
            row.append(Button.url(label, url))
    return [row] if row else []
