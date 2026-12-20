"""Publishing plugins. Each platform is one module with a Publisher subclass.

Add a platform: create platforms/<name>.py with `class Publisher(base.Publisher)` and list it in NAMES.
"""

from __future__ import annotations

import importlib

from .base import PlatformError, Publisher  # noqa: F401

NAMES = ("youtube", "tiktok", "instagram")
_cache: dict[str, type] = {}


def get(name: str) -> type:
    """The Publisher class of a platform (imported on first use, so unused platforms cost nothing)."""
    if name not in NAMES:
        raise PlatformError(f"unknown platform: {name}")
    if name not in _cache:
        _cache[name] = importlib.import_module(f".{name}", __name__).Publisher
    return _cache[name]


def publisher(name: str, cfg: dict, ch: dict) -> Publisher:
    return get(name)(cfg, ch)
