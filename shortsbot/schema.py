"""Config checks: a wrong setting is reported before anything runs, not halfway through a job."""

from __future__ import annotations

import re

from . import config

_TIME = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")

ENUMS = {
    "privacy_status": {"public", "unlisted", "private"},
    "video_length": {"short", "medium", "long"},
    "music": {"none", "own", "engine", "freesound", "openverse"},
    "voice_gender": {"male", "female"},
    "voice_energy": {"calm", "balanced", "lively"},
    "captions": {"short", "word"},
    "fx_level": {"recommended", "minimal", "low", "balanced", "high"},
    "style_pack": {"auto", "clean", "energetic", "neon", "cinematic", "minimal", "playful"},
    "sticker_source": {"emoji", "openverse", "folder"},
    "sfx_source": {"builtin", "freesound", "openverse", "folder"},
    "visual_style": {"auto", "pixel", "vector", "paper", "3d", "stock"},
    "tone": {"auto", "educational", "fun", "formal", "friendly"},
    "caption_highlight": {"keyword", "word", "none"},
    "caption_pos": {"auto", "top", "center", "bottom"},
}
RANGES = {  # key: (min, max)
    "voice_rate": (0.5, 2.0), "bgm_volume": (0.0, 1.0), "font_size": (20, 200),
    "auto_reply_per_day": (0, 200), "inbox_minutes": (5, 1440), "prepare_hours": (0, 48), "video_clip_duration": (1, 10),
    "caption_size": (0, 200), "approve_first": (0, 1000), "news_per_day": (0, 10),
}
APP_RANGES = {
    ("schedule", "trend_scan_hours"): (1, 168), ("schedule", "stats_refresh_hours"): (0.5, 48),
    ("schedule", "keep_videos_days"): (0, 3650), ("schedule", "quota_limit"): (1000, 10_000_000),
    ("moneyprinter", "threads"): (1, 64), ("moneyprinter", "max_generation_minutes"): (1, 240),
    ("moneyprinter", "idle_stop_minutes"): (0, 1440),
}


def _num(v) -> float | None:
    if isinstance(v, bool):
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def check_channel(ch: dict) -> list[str]:
    name = ch.get("name") or ch.get("id") or "?"
    errs: list[str] = []

    def err(key, msg):
        errs.append(f"[{name}] {key}: {msg}")

    if not str(ch.get("id") or "").strip():
        err("id", "missing")
    times = ch.get("upload_times")
    if not isinstance(times, list):
        err("upload_times", "must be a list like ['09:00', '15:00']")
    else:
        for x in times:
            if not isinstance(x, str) or not _TIME.match(x):
                err("upload_times", f"'{x}' is not HH:MM")
        if len(set(times)) != len(times):
            err("upload_times", "the same time is listed twice")
    for key, dflt in (("daily_report_time", "23:30"), ("morning_time", "08:30")):
        rt = ch.get(key, dflt)
        if not isinstance(rt, str) or not _TIME.match(rt):
            err(key, f"'{rt}' is not HH:MM")
    tz = ch.get("timezone") or ""
    if tz and config.zone(tz) is None:
        err("timezone", f"unknown time zone '{tz}'")
    if not re.fullmatch(r"\d{1,3}", str(ch.get("category_id", ""))):
        err("category_id", "must be a YouTube category number (e.g. 28)")
    for key, allowed in ENUMS.items():
        if key in ch and ch[key] not in allowed:
            err(key, f"'{ch[key]}' is not one of {', '.join(sorted(allowed))}")
    for key, (lo, hi) in RANGES.items():
        if key in ch:
            v = _num(ch[key])
            if v is None or not lo <= v <= hi:
                err(key, f"'{ch[key]}' must be a number between {lo} and {hi}")
    for key in ("style_accent", "style_text", "brand_color", "caption_color", "caption_outline_color"):
        v = ch.get(key) or ""
        if v and not _HEX.match(v):
            err(key, f"'{v}' is not a colour like #22D3EE")
    for key in ("trend_queries", "banned_terms", "locked", "news_feeds", "news_keywords", "competitors",
                "visual_styles"):
        if key in ch and not isinstance(ch[key], list):
            err(key, "must be a list")
    if not str(ch.get("niche") or "").strip():
        err("niche", "empty: the AI needs to know what the channel is about")
    return errs


def check(cfg: dict) -> list[str]:
    """All problems in the config (empty list = fine)."""
    errs: list[str] = []
    chans = cfg.get("channels")
    if not isinstance(chans, list) or not chans:
        return ["channels: no channel"]
    ids = [c.get("id") for c in chans]
    if len(set(ids)) != len(ids):
        errs.append("channels: two channels share the same id")
    for ch in chans:
        errs += check_channel(ch)
    for (sec, key), (lo, hi) in APP_RANGES.items():
        v = _num((cfg.get(sec) or {}).get(key))
        if v is None or not lo <= v <= hi:
            errs.append(f"{sec}.{key}: '{(cfg.get(sec) or {}).get(key)}' must be between {lo} and {hi}")
    url = str((cfg.get("moneyprinter") or {}).get("url") or "")
    if not re.match(r"^https?://[^\s/]+", url):
        errs.append(f"moneyprinter.url: '{url}' is not a web address")
    if (cfg.get("llm") or {}).get("provider") not in (None, "", "gemini", "groq", "openrouter", "claude",
                                                      "openai", "deepseek", "mistral", "ollama", "custom"):
        errs.append(f"llm.provider: unknown '{cfg['llm']['provider']}'")
    return errs
