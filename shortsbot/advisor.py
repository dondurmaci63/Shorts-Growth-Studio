"""Automatic settings: every choice the owner does not make is kept on its best value.

Looks at the channel's target country, niche and description, and at how long viewers watch
once at least figures.MIN_GROUP videos have that number. Publish times belong to the planner.
"""
from __future__ import annotations

import re
import time

from . import brain, figures, languages, media, style

# what the owner decides: the automatic mode never touches these
OWNER = {"content_language", "voice_gender", "privacy_status", "made_for_kids", "contains_synthetic_media"}

# niche words -> YouTube category (first match wins)
_CATEGORY = [(r"tech|software|gadget|phone|computer|\bai\b|teknoloji|yazılım|bilim|science|space|uzay", "28"),
             (r"gaming|game|oyun", "20"), (r"music|müzik|song", "10"), (r"sport|spor|football|futbol", "17"),
             (r"how ?to|diy|tutorial|recipe|tarif|nasıl", "26"), (r"comedy|fun|meme|prank|eğlence|komik", "24"),
             (r"history|tarih|fact|bilgi|education|eğitim|learn", "27")]

_ENERGY = {"energetic": "lively", "playful": "lively", "neon": "lively", "clean": "lively",
           "cinematic": "balanced", "minimal": "calm"}


def _watched(d) -> float | None:
    """Average percentage watched over the channel's own videos, or None while there are too few."""
    pcts = [r["avg_view_pct"] for r in brain.performance_table(d, 30)
            if r.get("avg_view_pct") and r["hours_live"] >= 24]
    return sum(pcts) / len(pcts) if len(pcts) >= figures.MIN_GROUP else None


def suggest(cfg: dict, ch: dict, d=None) -> dict:
    """The best value of every automatic setting."""
    region = ch.get("region_code") or "US"
    pack, level = style.recommend(ch)
    pct = _watched(d) if d is not None else None
    length = "medium"
    if pct is not None and pct < 55:
        length = "short"
    elif pct is not None and pct > 85:
        length = ch.get("video_length", "medium")
    has_music = bool(media._from_folder(cfg.get("stock", {}).get("music_folder", ""), media.AUDIO_TYPES))
    concept = f"{ch.get('niche', '')} {ch.get('description', '')} {ch.get('youtube_title') or ch.get('name', '')}".lower()
    out = {
        "content_language": languages.best_settings(region)["content_language"],
        "video_length": length,
        "category_id": next((c for pat, c in _CATEGORY if re.search(pat, concept)), ch.get("category_id") or "27"),
        "tone": "auto",
        "voice_energy": _ENERGY.get(pack, "lively"),
        "voice_name": "",
        "style_pack": pack,
        "fx_level": "recommended",
        "captions": "short",
        "music": "own" if has_music else "openverse",
        "music_genre": "auto",
        "sfx": True,
        "sfx_source": "freesound" if cfg.get("media", {}).get("freesound_api_key") else "builtin",
        "bgm_volume": 0.15,
        "stickers": level != "minimal",
        "sticker_source": "emoji",
        "subtitle_position": "center",
        "video_clip_duration": 3,
        "font_size": 75,
        "comment_moderation": "hold",
    }
    for key in ("editor", "hook_intro", "loop_end", "match_visuals", "thumbnail", "watermark", "outro",
                "fact_check", "quality_loop", "research_similar", "video_qc", "profanity_filter", "series",
                "first_comment", "originality", "sensitive_guard", "ab_titles", "ab_thumbnails",
                "comment_classify", "reply_drafts", "health_check", "auto_playlists"):
        out[key] = True
    out.update(privacy_status="public", made_for_kids=False, contains_synthetic_media=True)
    return out


def apply(cfg: dict, ch: dict, d) -> list[str]:
    """Write the automatic values into the channel. Returns the keys changed."""
    done = []
    for key, value in suggest(cfg, ch, d).items():
        if key not in OWNER and ch.get(key) != value:
            ch[key] = value
            done.append(key)
    return done


def auto(cfg: dict, ch: dict, d) -> list[str]:
    """Put every setting the owner does not choose on its best value now. Returns the keys changed."""
    if not ch.get("auto_settings", True):
        return []
    ch["visual_style"] = "auto"
    return apply(cfg, ch, d)


def recheck(cfg: dict, ch: dict, d) -> list[str]:
    """Weekly, after the daily report: adjust the settings as the channel grows."""
    if time.time() - (d.kv_get("advice") or {}).get("at", 0) < 7 * 86400 or not ch.get("auto_settings", True):
        return []
    done = apply(cfg, ch, d)
    d.kv_set("advice", {"at": time.time()})
    return done
