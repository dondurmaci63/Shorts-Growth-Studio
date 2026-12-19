"""Smart "Best settings" (1.3).

Looks at the channel's target country, niche, name, description and (once there is data)
how the videos performed, and suggests settings in groups. The owner sees every change
with a reason, picks the groups to apply and can lock groups so they are never touched.
Weekly, after the daily report, the suggestions are checked again as the channel grows.
"""
from __future__ import annotations

import logging
import time

from . import brain, languages, media, style

log = logging.getLogger("shortsbot")

GROUPS = ["schedule", "content", "voice", "style", "sound", "visuals", "quality", "growth"]

ADVICE_SCHEMA = {
    "type": "object",
    "properties": {
        "style_pack": {"type": "string", "enum": style.PACK_NAMES},
        "fx_level": {"type": "string", "enum": [x for x in style.FX_LEVELS if x != "recommended"]},
        "music_genre": {"type": "string", "enum": style.MUSIC_GENRES},
        "voice_gender": {"type": "string", "enum": ["male", "female"]},
        "voice_energy": {"type": "string", "enum": ["calm", "balanced", "lively"]},
        "host_personality": {"type": "string"},
        "audience": {"type": "string"},
        "trend_queries": {"type": "array", "items": {"type": "string"}},
        "reason": {"type": "string"},
    },
    "required": ["style_pack", "fx_level", "music_genre", "voice_gender", "voice_energy",
                 "host_personality", "audience", "trend_queries", "reason"],
    "additionalProperties": False,
}

_ENERGY = {"energetic": "lively", "playful": "lively", "neon": "lively", "clean": "lively",
           "cinematic": "balanced", "minimal": "calm"}


def _item(group: str, key: str, value, reason: str, **params) -> dict:
    """reason is an i18n key (r_...); params fill its placeholders."""
    return {"group": group, "key": key, "value": value, "reason": reason, "params": params}


def _perf(d) -> dict:
    rows = [r for r in brain.performance_table(d, 30) if r.get("views") is not None and r["hours_live"] >= 24]
    pcts = [r["avg_view_pct"] for r in rows if r.get("avg_view_pct")]
    return {"videos": len(rows), "avg_pct": (sum(pcts) / len(pcts)) if pcts else None}


def suggest(cfg: dict, ch: dict, d=None, llm=None, ai_reason_lang: str = "English") -> list[dict]:
    """Every suggested setting, grouped, with a short reason."""
    region = ch.get("region_code") or "US"
    gender = ch.get("voice_gender") or "male"
    preset = languages.best_settings(region, gender)
    pack, level = style.recommend(ch)
    perf = _perf(d) if d is not None else {"videos": 0, "avg_pct": None}
    out: list[dict] = []

    # schedule
    out.append(_item("schedule", "timezone", preset["timezone"], "r_country", region=region))
    times = list(preset["upload_times"])
    reason_times = "r_country"
    if d is not None and perf["videos"] >= 8:
        hours = [h for h in brain.best_hours(d, tz=preset["timezone"] or None) if h["videos"] >= 2][:3]
        if len(hours) == 3:
            times = sorted(f"{h['hour']:02d}:00" for h in hours)
            reason_times = "r_best_hours"
    out.append(_item("schedule", "upload_times", times, reason_times, region=region))
    out.append(_item("schedule", "schedule_publish", True, "r_publish"))
    if d is not None and perf["videos"] >= 12:
        out.append(_item("schedule", "auto_times", True, "r_auto_times"))

    # content
    out.append(_item("content", "content_language", preset["content_language"], "r_country", region=region))
    length = "medium"
    reason_len = "r_len_default"
    pct = round(perf["avg_pct"]) if perf["avg_pct"] is not None else 0
    if perf["avg_pct"] is not None and perf["avg_pct"] < 55:
        length, reason_len = "short", "r_len_short"
    elif perf["avg_pct"] is not None and perf["avg_pct"] > 85:
        length, reason_len = ch.get("video_length", "medium"), "r_len_keep"
    out.append(_item("content", "video_length", length, reason_len, pct=pct))

    # voice
    out.append(_item("voice", "voice_gender", gender, "r_keep_voice"))
    out.append(_item("voice", "voice_energy", _ENERGY.get(pack, "lively"), "r_energy", pack=pack))
    out.append(_item("voice", "voice_name", "", "r_voice_auto"))

    # style
    out.append(_item("style", "style_pack", pack, "r_pack"))
    out.append(_item("style", "fx_level", "recommended", "r_fx", level=level))
    out.append(_item("style", "captions", "short", "r_captions"))

    # sound
    has_folder = bool(media._from_folder(cfg.get("stock", {}).get("music_folder", ""), media.AUDIO_TYPES))
    out.append(_item("sound", "music", "own" if has_folder else "openverse",
                     "r_music_own" if has_folder else "r_music_free"))
    out.append(_item("sound", "music_genre", "auto", "r_genre", genre=style.PACKS[pack]["music"]))
    out.append(_item("sound", "sfx", True, "r_sfx"))
    out.append(_item("sound", "sfx_source", "freesound" if cfg.get("media", {}).get("freesound_api_key")
                     else "builtin", "r_sfx_safe"))

    # visuals
    out.append(_item("visuals", "editor", True, "r_editor"))
    out.append(_item("visuals", "stickers", level != "minimal", "r_stickers"))
    out.append(_item("visuals", "sticker_source", "emoji", "r_sticker_src"))
    out.append(_item("visuals", "hook_intro", True, "r_hook"))
    out.append(_item("visuals", "loop_end", True, "r_loop"))
    out.append(_item("visuals", "match_visuals", True, "r_match"))
    out.append(_item("visuals", "thumbnail", True, "r_thumb"))
    out.append(_item("visuals", "watermark", True, "r_watermark"))
    out.append(_item("visuals", "outro", True, "r_outro"))

    # quality
    for key, why in (("fact_check", "r_fact"), ("quality_loop", "r_quality"), ("research_similar", "r_research"),
                     ("video_qc", "r_qc"), ("profanity_filter", "r_profanity")):
        out.append(_item("quality", key, True, why))

    # growth
    out.append(_item("growth", "series", True, "r_series"))
    out.append(_item("growth", "first_comment", True, "r_first_comment"))

    if llm is not None and llm.ready():
        out = _with_ai(llm, ch, out, ai_reason_lang)
    return out


def _with_ai(llm, ch: dict, out: list[dict], lang: str) -> list[dict]:
    """One small AI call refines style, sound, voice and audience from the channel's concept."""
    titles = []
    try:
        from . import db as _db
        d = _db.for_channel(ch["id"])
        titles = [r["title"] for r in d.query("SELECT title FROM videos WHERE status='uploaded' "
                                              "ORDER BY id DESC LIMIT 12")]
    except Exception:
        pass
    brief = (f"Channel name: {ch.get('youtube_title') or ch.get('name')}\nNiche: {ch.get('niche')}\n"
             f"Description: {(ch.get('description') or '')[:400]}\nTarget country: {ch.get('region_code')}\n"
             f"Recent titles: {' | '.join(t[:70] for t in titles)}")
    try:
        a = llm.json("You are a YouTube Shorts channel strategist. Pick settings that make this channel's "
                     "Shorts feel right for its concept: fun channels lively and busy, serious ones calm and clean.",
                     f"{brief}\n\nStyle packs: " + ", ".join(f"{k} ({v['tone']})" for k, v in style.PACKS.items())
                     + f"\nReturn the best settings. reason: one short sentence in {lang}. trend_queries: 3-5 "
                     "short YouTube search phrases in the channel's content language for finding trends.",
                     ADVICE_SCHEMA, max_tokens=1500)
    except Exception as e:
        log.info("AI settings advice skipped: %s", e)
        return out
    text = (a.get("reason") or "").strip()[:160]
    repl = {"style_pack": a.get("style_pack"), "fx_level": a.get("fx_level"), "music_genre": a.get("music_genre"),
            "voice_gender": a.get("voice_gender"), "voice_energy": a.get("voice_energy")}
    for item in out:
        v = repl.get(item["key"])
        if v:
            item.update(value=v, reason="r_ai", params={"text": text})
    if (a.get("host_personality") or "").strip():
        out.append(_item("voice", "host_personality", a["host_personality"].strip()[:200], "r_ai", text=text))
    if (a.get("audience") or "").strip():
        out.append(_item("content", "audience", a["audience"].strip()[:120], "r_ai", text=text))
    q = [x.strip() for x in a.get("trend_queries") or [] if x.strip()][:5]
    if q:
        out.append(_item("content", "trend_queries", q, "r_ai", text=text))
    return out


def changes(ch: dict, items: list[dict]) -> list[dict]:
    """Only the suggestions that differ from the current settings, with the old value."""
    res = []
    for it in items:
        old = ch.get(it["key"])
        if old != it["value"]:
            res.append(dict(it, old=old))
    return res


def apply(ch: dict, items: list[dict], groups: set[str]) -> list[str]:
    """Apply the chosen groups (locked groups never). Returns the keys changed."""
    locked = set(ch.get("locked") or [])
    done = []
    for it in items:
        if it["group"] in groups and it["group"] not in locked and ch.get(it["key"]) != it["value"]:
            ch[it["key"]] = it["value"]
            done.append(it["key"])
    return done


def recheck(cfg: dict, ch: dict, d) -> list[dict]:
    """Weekly: are there new suggestions for unlocked groups? Saved for the Best settings window."""
    last = d.kv_get("advice") or {}
    if time.time() - last.get("at", 0) < 7 * 86400:
        return []
    locked = set(ch.get("locked") or [])
    diff = [c for c in changes(ch, suggest(cfg, ch, d)) if c["group"] not in locked]
    d.kv_set("advice", {"at": time.time(), "changes": diff})
    return diff
