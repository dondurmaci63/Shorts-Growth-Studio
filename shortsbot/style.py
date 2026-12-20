"""Channel style packs and effect intensity (1.3).

A style pack decides how a channel's videos look and sound: caption colours and font,
the big hook text, sticker and sound-effect density, music genre and narration tone.
Every field can be changed per channel; the pack is only the starting point.
"""
from __future__ import annotations

import re

# fx levels, from calm to busy. "recommended" picks one from the channel's concept.
FX_LEVELS = ["recommended", "minimal", "low", "balanced", "high"]

# What each level means on screen. Values are per 10 seconds of video.
FX = {
    "minimal":  {"stickers": 0.0, "punch": 0.5, "shake": 0.0, "sfx": 0.6, "music": 0.07, "emoji": False},
    "low":      {"stickers": 0.4, "punch": 1.0, "shake": 0.0, "sfx": 1.2, "music": 0.08, "emoji": False},
    "balanced": {"stickers": 0.9, "punch": 1.6, "shake": 0.3, "sfx": 2.0, "music": 0.10, "emoji": True},
    "high":     {"stickers": 1.6, "punch": 2.4, "shake": 0.6, "sfx": 3.0, "music": 0.12, "emoji": True},
}

MUSIC_GENRES = ["auto", "upbeat", "lofi", "electronic", "cinematic", "corporate", "acoustic", "ambient", "funny"]

# Colours are ASS-friendly hex (#RRGGBB). font: a file in the video engine's resource/fonts.
PACKS: dict[str, dict] = {
    "clean": {
        "text": "#FFFFFF", "accent": "#22D3EE", "outline": "#000000", "box": False,
        "font": "BeVietnamPro-Bold.ttf", "size": 88, "pos": 0.66, "music": "corporate",
        "tone": "clear, confident and friendly; smart but never dry",
    },
    "energetic": {
        "text": "#FFFFFF", "accent": "#FACC15", "outline": "#000000", "box": False,
        "font": "UTM Kabel KT.ttf", "size": 96, "pos": 0.64, "music": "upbeat",
        "tone": "high-energy, playful and funny; quick jokes and surprised reactions",
    },
    "neon": {
        "text": "#FFFFFF", "accent": "#E879F9", "outline": "#3B0764", "box": False,
        "font": "BeVietnamPro-Bold.ttf", "size": 90, "pos": 0.66, "music": "electronic",
        "tone": "cool, modern and hyped; feels like a gaming or tech creator",
    },
    "cinematic": {
        "text": "#F5F5F4", "accent": "#F59E0B", "outline": "#1C1917", "box": False,
        "font": "BeVietnamPro-Bold.ttf", "size": 86, "pos": 0.72, "music": "cinematic",
        "tone": "dramatic storyteller; builds suspense, then a satisfying reveal",
    },
    "minimal": {
        "text": "#FFFFFF", "accent": "#FDE047", "outline": "#000000", "box": True,
        "font": "BeVietnamPro-Bold.ttf", "size": 80, "pos": 0.74, "music": "lofi",
        "tone": "calm, precise and trustworthy; no hype",
    },
    "playful": {
        "text": "#FFFFFF", "accent": "#34D399", "outline": "#064E3B", "box": False,
        "font": "UTM Kabel KT.ttf", "size": 94, "pos": 0.64, "music": "funny",
        "tone": "cheerful and silly in a kind way; talks like a fun friend",
    },
}
PACK_NAMES = list(PACKS)

# Concept keywords -> (pack, fx level). The first group that matches wins.
_CONCEPTS = [
    (r"comed|funny|meme|prank|humou?r|joke|gaming|game|anime|fail|reaction", "energetic", "high"),
    (r"animal|pet|dog|cat|kid|toy|cartoon|cute", "playful", "balanced"),
    (r"stock|financ|money|invest|crypto|bitcoin|trading|econom|business|law|legal|news|politic|"
     r"borsa|yatırım|finans|para|ekonomi|haber", "minimal", "low"),
    (r"history|myster|crime|horror|space|universe|ancient|war|documentar|story|tarih|gizem|uzay", "cinematic",
     "low"),
    (r"tech|ai\b|gadget|software|coding|programm|phone|computer|science|teknoloji|bilim|yazılım", "clean", "low"),
    (r"health|fitness|sport|workout|food|recipe|cook|travel|lifestyle|beauty|fashion|motivat", "clean",
     "balanced"),
    (r"fact|did you know|trivia|bilgi|ilginç", "energetic", "balanced"),
]
# YouTube category id -> (pack, fx)
_CATEGORIES = {"23": ("energetic", "high"), "20": ("neon", "high"), "24": ("energetic", "balanced"),
               "15": ("playful", "balanced"), "25": ("minimal", "low"), "28": ("clean", "low"),
               "27": ("clean", "low"), "26": ("clean", "balanced"), "17": ("energetic", "balanced"),
               "10": ("neon", "balanced"), "1": ("cinematic", "balanced"), "19": ("cinematic", "balanced"),
               "22": ("energetic", "balanced"), "29": ("minimal", "low")}


def concept_text(ch: dict) -> str:
    return " ".join(str(ch.get(k) or "") for k in ("niche", "name", "description", "youtube_title")).lower()


def recommend(ch: dict) -> tuple[str, str]:
    """(style pack, fx level) that fit the channel's concept."""
    text = concept_text(ch)
    for pattern, pack, level in _CONCEPTS:
        if re.search(pattern, text):
            return pack, level
    return _CATEGORIES.get(str(ch.get("category_id") or ""), ("clean", "balanced"))


def fx_level(ch: dict) -> str:
    level = ch.get("fx_level") or "recommended"
    if level not in FX:
        level = recommend(ch)[1]
    return level


def fx(ch: dict) -> dict:
    return dict(FX[fx_level(ch)])


def pack_name(ch: dict) -> str:
    name = ch.get("style_pack") or "auto"
    return name if name in PACKS else recommend(ch)[0]


def resolve(ch: dict) -> dict:
    """The channel's full style: pack values with the channel's own overrides on top."""
    s = dict(PACKS[pack_name(ch)])
    s["pack"] = pack_name(ch)
    for key, field in (("accent", "style_accent"), ("text", "style_text"), ("font", "style_font")):
        value = (ch.get(field) or "").strip()
        if value and (key == "font" or re.fullmatch(r"#[0-9A-Fa-f]{6}", value)):
            s[key] = value
    # 1.4: caption overrides of the channel (brand kit)
    for key, field in (("text", "caption_color"), ("outline", "caption_outline_color")):
        value = (ch.get(field) or "").strip()
        if re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
            s[key] = value
    try:
        size = int(ch.get("caption_size") or 0)
    except (TypeError, ValueError):
        size = 0
    if 30 <= size <= 200:
        s["size"] = size
    s["pos"] = {"top": 0.20, "center": 0.50, "bottom": 0.78}.get(ch.get("caption_pos") or "auto", s["pos"])
    s["highlight"] = ch.get("caption_highlight") or "keyword"
    genre = ch.get("music_genre") or "auto"
    s["music"] = s["music"] if genre == "auto" else genre
    s["fx_level"] = fx_level(ch)
    s["fx"] = fx(ch)
    return s


def tone_text(ch: dict) -> str:
    """One line for the AI: how lively and funny the narration should be."""
    s = resolve(ch)
    busy = {"minimal": "Keep humour very light.", "low": "A little humour is fine.",
            "balanced": "Add a light joke or playful reaction now and then.",
            "high": "Be funny and expressive, with playful reactions, but stay accurate."}[s["fx_level"]]
    tone = TONES.get(ch.get("tone") or "auto") or s["tone"]
    return f"Narration tone: {tone}. {busy}"


TONES = {  # 1.4: the owner can pick the tone; "auto" keeps the style pack's tone
    "auto": "",
    "educational": "clear and educational, explains step by step like a great teacher",
    "fun": "playful and funny, energetic reactions, light jokes",
    "formal": "calm, professional and precise, no slang",
    "friendly": "warm and sincere, talks like a close friend",
}
