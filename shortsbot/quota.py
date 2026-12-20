"""Estimates YouTube Data API usage per day so trend scans never eat the upload budget.

All channels share one Google Cloud project, so the counter is global.
YouTube's quota day resets at midnight Pacific time.
"""
from __future__ import annotations

import datetime as dt
import json
import threading

from . import config

_lock = threading.Lock()
COST = {"search": 100, "list": 1, "insert": 0}  # uploads use their own daily bucket


def _today() -> str:
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=8)).strftime("%Y-%m-%d")


def _path():
    return config.USER_DIR / "quota.json"


def _load() -> dict:
    try:
        data = json.loads(_path().read_text(encoding="utf-8"))
        return data if data.get("day") == _today() else {"day": _today(), "units": 0, "uploads": 0}
    except Exception:
        return {"day": _today(), "units": 0, "uploads": 0}


def spend(units: int = 0, uploads: int = 0) -> None:
    with _lock:
        data = _load()
        data["units"] += int(units)
        data["uploads"] += int(uploads)
        try:
            _path().write_text(json.dumps(data), encoding="utf-8")
        except OSError:
            pass


def used() -> dict:
    return _load()


def can_spend(units: int, limit: int) -> bool:
    """Keep 15% of the daily limit free for stats, comments and safety."""
    return _load()["units"] + units <= int(limit * 0.85)


def level(limit: int) -> str:
    """'ok', 'high' (>= 70 %) or 'full' (>= 85 %, only stats and uploads still run)."""
    u = _load()["units"] / max(1, int(limit))
    return "full" if u >= 0.85 else "high" if u >= 0.70 else "ok"


def warn_once(limit: int) -> str:
    """The level the first time it rises today ('' otherwise), so the warning shows once per level."""
    lv = level(limit)
    if lv == "ok":
        return ""
    with _lock:
        data = _load()
        if lv in data.get("warned", []):
            return ""
        data.setdefault("warned", []).append(lv)
        try:
            _path().write_text(json.dumps(data), encoding="utf-8")
        except OSError:
            pass
    return lv
