"""Smart "Best settings" (1.3).

Looks at the channel's target country, niche, name, description and (once there is data)
how the videos performed, and suggests settings in groups. The owner sees every change
with a reason, picks the groups to apply and can lock groups so they are never touched.
Weekly, after the daily report, the suggestions are checked again as the channel grows.
"""
from __future__ import annotations

import hashlib
import logging
import re
import time

from . import brain, languages, media, style

log = logging.getLogger("shortsbot")

GROUPS = ["schedule", "content", "voice", "style", "sound", "visuals", "quality", "growth", "account"]

# what the owner decides: the automatic mode never touches these
OWNER = {"content_language", "voice_gender", "privacy_status", "made_for_kids", "contains_synthetic_media"}

# niche words -> YouTube category (first match wins)
_CATEGORY = [(r"tech|software|gadget|phone|computer|\bai\b|teknoloji|yazılım|bilim|science|space|uzay", "28"),
             (r"gaming|game|oyun", "20"), (r"music|müzik|song", "10"), (r"sport|spor|football|futbol", "17"),
             (r"how ?to|diy|tutorial|recipe|tarif|nasıl", "26"), (r"comedy|fun|meme|prank|eğlence|komik", "24"),
             (r"history|tarih|fact|bilgi|education|eğitim|learn", "27")]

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
    count = len(ch.get("upload_times") or []) or 5  # how many a day is the owner's choice
    times = languages.upload_times(region, count)
    reason_times = "r_country"
    if d is not None and perf["videos"] >= 8:
        hours = [h["hour"] for h in brain.best_hours(d)[:3]]
        if hours:
            times = languages.upload_times(region, count, hours)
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

    # 1.5: every other setting too, so one click sets the whole channel
    concept = f"{ch.get('niche', '')} {ch.get('description', '')} {ch.get('youtube_title') or ch.get('name', '')}".lower()
    cat = next((c for pat, c in _CATEGORY if re.search(pat, concept)), ch.get("category_id") or "27")
    out.append(_item("content", "category_id", cat, "r_category"))
    out.append(_item("content", "tone", "auto", "r_tone"))
    for key, value in (("subtitle_position", "center"), ("video_clip_duration", 3), ("font_size", 75)):
        out.append(_item("visuals", key, value, "r_video_defaults"))
    music = next((it["value"] for it in out if it["key"] == "music"), "none")
    out.append(_item("sound", "bgm_volume", 0.15 if music != "none" else ch.get("bgm_volume", 0.15), "r_volume"))
    for key, value in (("privacy_status", "public"), ("made_for_kids", False), ("contains_synthetic_media", True)):
        out.append(_item("schedule", key, value, "r_publish_defaults"))
    for key in ("originality", "sensitive_guard"):
        out.append(_item("quality", key, True, "r_policy"))
    for key in ("ab_titles", "ab_thumbnails", "comment_classify", "reply_drafts", "weekly_report"):
        out.append(_item("growth", key, True, "r_growth_tools"))
    out.append(_item("growth", "comment_moderation", "hold", "r_moderation"))
    for key in ("inbox", "morning", "health_check", "auto_playlists", "refresh_old", "community_drafts",
                "mail_notify", "morning_notify"):
        out.append(_item("account", key, True, "r_account"))

    if llm is not None and llm.ready():
        ai_refine(llm, ch, d, out, ai_reason_lang)
        out = with_cached_ai(ch, d, out)
    return out


def _sig(ch: dict) -> str:
    text = "|".join(str(ch.get(k) or "") for k in ("youtube_title", "name", "niche", "description", "region_code"))
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]


def ai_stale(ch: dict, d) -> bool:
    """True when the AI picks are missing, older than a week or the channel's concept changed."""
    if d is None:
        return True
    c = d.kv_get("advice_ai") or {}
    return c.get("sig") != _sig(ch) or time.time() - c.get("at", 0) > 7 * 86400


def with_cached_ai(ch: dict, d, out: list[dict]) -> list[dict]:
    """Put the remembered AI picks on top of the rule-based suggestions (instant, no AI call)."""
    c = (d.kv_get("advice_ai") or {}) if d is not None else {}
    if not c or c.get("sig") != _sig(ch):
        return out
    text = c.get("text", "")
    picks = c.get("picks") or {}
    out = [dict(it) for it in out]
    for item in out:
        v = picks.get(item["key"])
        if v:
            item.update(value=v, reason="r_ai", params={"text": text})
    have = {it["key"] for it in out}
    for key, group in (("host_personality", "voice"), ("audience", "content"), ("trend_queries", "content")):
        v = (c.get("extra") or {}).get(key)
        if v:
            if key in have:
                for it in out:
                    if it["key"] == key:
                        it.update(value=v, reason="r_ai", params={"text": text})
            else:
                out.append(_item(group, key, v, "r_ai", text=text))
    return out


def ai_refine(llm, ch: dict, d, out: list[dict], lang: str) -> dict | None:
    """One small AI call picks style, sound, voice and audience from the channel's concept.

    The answer is remembered for a week (until the concept changes), so the Best settings button
    never waits for the AI: it uses the remembered picks at once and refreshes them in the background.
    """
    titles = []
    try:
        if d is not None:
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
        return None
    cache = {"sig": _sig(ch), "at": time.time(), "text": (a.get("reason") or "").strip()[:160],
             "picks": {k: a.get(k) for k in ("style_pack", "fx_level", "music_genre", "voice_gender", "voice_energy")
                       if a.get(k)},
             "extra": {"host_personality": (a.get("host_personality") or "").strip()[:200],
                       "audience": (a.get("audience") or "").strip()[:120],
                       "trend_queries": [x.strip() for x in a.get("trend_queries") or [] if x.strip()][:5]}}
    if d is not None:
        d.kv_set("advice_ai", cache)
    return cache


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
    diff = [c for c in changes(ch, with_cached_ai(ch, d, suggest(cfg, ch, d))) if c["group"] not in locked]
    if ch.get("auto_settings", True):  # 2.0.1: the app keeps the best values by itself
        apply(ch, [c for c in diff if c["key"] not in OWNER], set(GROUPS))
        diff = []
    d.kv_set("advice", {"at": time.time(), "changes": diff})
    return diff


def auto(cfg: dict, ch: dict, d) -> list[str]:
    """2.0.1: put every setting the owner does not choose on its best value now. Returns the keys changed."""
    if not ch.get("auto_settings", True):
        return []
    ch["visual_style"] = "auto"
    done = apply(ch, [c for c in with_cached_ai(ch, d, suggest(cfg, ch, d)) if c["key"] not in OWNER], set(GROUPS))
    d.kv_set("advice", {"at": time.time(), "changes": []})
    return done
