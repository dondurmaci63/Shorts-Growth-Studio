"""Counts YouTube Data API usage per day so trend scans never eat the upload budget.

Three separate daily allowances (Google's quota page, 2026): 10,000 units for reading and editing,
100 searches and 100 uploads. A search no longer costs units.

All channels share one Google Cloud project, so the counter is global.
YouTube's quota day resets at midnight Pacific time.
"""
from __future__ import annotations

import datetime as dt
import json
import threading

from . import config

_lock = threading.Lock()
SEARCH_LIMIT = 100


def _today() -> str:
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=8)).strftime("%Y-%m-%d")


def _day_before() -> str:
    return (dt.date.fromisoformat(_today()) - dt.timedelta(days=1)).isoformat()


def _write(data: dict) -> None:
    try:
        _path().write_text(json.dumps(data), encoding="utf-8")
    except OSError:
        pass


def llm_limit() -> None:
    """The shared AI key answered "limit reached": the planner makes fewer videos the next day."""
    with _lock:
        data = _load()
        data["llm_limits"] = data.get("llm_limits", 0) + 1
        _write(data)


def llm_limits_yesterday() -> int:
    return int(_load().get("limits_yesterday", 0))


def _path():
    return config.USER_DIR / "quota.json"


def _load() -> dict:
    try:
        data = json.loads(_path().read_text(encoding="utf-8"))
        if data.get("day") == _today():
            return {"searches": 0, "uploads": 0, "units": 0, **data}
    except Exception:
        data = {}
    new = {"day": _today(), "units": 0, "uploads": 0, "searches": 0}
    if data.get("day") == _day_before():
        new["limits_yesterday"] = data.get("llm_limits", 0)
    return new


def spend(units: int = 0, uploads: int = 0, searches: int = 0) -> None:
    with _lock:
        data = _load()
        data["units"] += int(units)
        data["uploads"] += int(uploads)
        data["searches"] += int(searches)
        _write(data)


def used() -> dict:
    return _load()


def can_spend(units: int, limit: int) -> bool:
    """Keep 15% of the daily limit free for stats, comments and safety."""
    return _load()["units"] + units <= int(limit * 0.85)


def can_search(n: int = 1) -> bool:
    return _load()["searches"] + n <= int(SEARCH_LIMIT * 0.85)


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
        _write(data)
    return lv
