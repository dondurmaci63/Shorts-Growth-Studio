"""Channel branding (1.5): banner, profile picture and an SEO channel description.

The pictures are drawn with Pillow in the channel's colours (style pack / brand colour), so they
match the videos. The banner keeps all text inside YouTube's safe area (1546 x 423 in the middle),
which shows on phones, TVs and computers. YouTube's API can set the banner and the description
(after the owner approves); the profile picture can only be changed in YouTube Studio, so it is saved
for the owner to upload.
"""

from __future__ import annotations

import logging
import math
import os
import random
from pathlib import Path

from . import config, style
from .llm import LLM

log = logging.getLogger("shortsbot")
BANNER = (2560, 1440)
SAFE = (1546, 423)
STUDIO_IMAGES = "https://studio.youtube.com/channel/{id}/editing/images"

_FONT_DIRS = [Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts", Path("/usr/share/fonts/truetype/dejavu"),
              Path("/usr/share/fonts/TTF"), Path("/Library/Fonts"), Path("/System/Library/Fonts/Supplemental")]
_FONTS = {True: ["segoeuib.ttf", "seguisb.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf"],
          False: ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf", "Arial.ttf"]}


def font(size: int, bold: bool = False):
    from PIL import ImageFont
    for d in _FONT_DIRS:
        for name in _FONTS[bold]:
            p = d / name
            if p.exists():
                try:
                    return ImageFont.truetype(str(p), size)
                except OSError:
                    continue
    try:
        return ImageFont.load_default(size)
    except TypeError:  # very old Pillow
        return ImageFont.load_default()


def _hex(c: str) -> tuple[int, int, int]:
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) if len(c) == 6 else (124, 77, 255)


def palette(ch: dict) -> tuple[str, str]:
    """Two vivid colours for the channel: brand colour / style accent + a partner colour."""
    pack, _ = style.recommend(ch)
    pack = ch.get("style_pack") if ch.get("style_pack") in style.PACKS else pack
    a = (ch.get("brand_color") or ch.get("style_accent") or style.PACKS[pack]["accent"]).strip()
    if len(a.lstrip("#")) != 6:
        a = style.PACKS[pack]["accent"]
    partner = {"clean": "#6366F1", "energetic": "#F43F5E", "neon": "#22D3EE", "cinematic": "#B91C1C",
               "minimal": "#0EA5E9", "playful": "#F59E0B"}.get(pack, "#7C4DFF")
    return a, partner


def gradient(size: tuple[int, int], a: str, b: str, angle: float = 25):
    """Diagonal two-colour gradient (fast: drawn small, then scaled up)."""
    from PIL import Image
    w, h = size
    sw, sh = max(2, w // 8), max(2, h // 8)
    ca, cb = _hex(a), _hex(b)
    img = Image.new("RGB", (sw, sh))
    px = img.load()
    rad = math.radians(angle)
    dx, dy = math.cos(rad), math.sin(rad)
    span = abs(sw * dx) + abs(sh * dy) or 1
    for y in range(sh):
        for x in range(sw):
            k = min(1.0, max(0.0, (x * dx + y * dy) / span))
            px[x, y] = tuple(int(ca[i] + (cb[i] - ca[i]) * k) for i in range(3))
    return img.resize((w, h))


def _darken(img, amount: float = 0.35):
    from PIL import Image
    return Image.blend(img, Image.new("RGB", img.size, (8, 10, 22)), amount)


def _shapes(img, a: str, b: str, seed: int):
    """Soft glowing circles and lines for depth (cinematic look)."""
    from PIL import Image, ImageDraw, ImageFilter
    w, h = img.size
    layer = Image.new("RGBA", (w // 4, h // 4), (0, 0, 0, 0))
    dr = ImageDraw.Draw(layer)
    rnd = random.Random(seed)
    for i in range(7):
        r = rnd.randint(h // 16, h // 6)
        x, y = rnd.randint(0, w // 4), rnd.randint(0, h // 4)
        c = _hex(a if i % 2 else b) + (rnd.randint(50, 110),)
        dr.ellipse((x - r, y - r, x + r, y + r), fill=c)
    layer = layer.filter(ImageFilter.GaussianBlur(18)).resize((w, h))
    base = img.convert("RGBA")
    base.alpha_composite(layer)
    return base.convert("RGB")


def _fit(dr, text: str, max_w: int, size: int, bold: bool = True):
    f = font(size, bold)
    while size > 20 and dr.textlength(text, font=f) > max_w:
        size -= 4
        f = font(size, bold)
    return f


def banner(ch: dict, tagline: str = "", schedule: str = "", logo: Path | None = None) -> Path:
    from PIL import Image, ImageDraw
    a, b = palette(ch)
    img = _shapes(_darken(gradient(BANNER, a, b), 0.25), a, b, seed=len(ch.get("name", "")))
    dr = ImageDraw.Draw(img)
    W, H = BANNER
    sx, sy = (W - SAFE[0]) // 2, (H - SAFE[1]) // 2
    name = ch.get("youtube_title") or ch.get("name") or "My channel"
    left = sx + 40
    if logo and Path(logo).exists():
        try:
            lg = Image.open(logo).convert("RGB").resize((300, 300))
            mask = Image.new("L", (300, 300), 0)
            ImageDraw.Draw(mask).ellipse((0, 0, 299, 299), fill=255)
            img.paste(lg, (sx + 30, sy + (SAFE[1] - 300) // 2), mask)
            left = sx + 370
        except OSError:
            pass
    max_w = sx + SAFE[0] - left - 30
    f1 = _fit(dr, name, max_w, 150)
    dr.text((left + 4, sy + 64), name, font=f1, fill=(0, 0, 0))
    dr.text((left, sy + 60), name, font=f1, fill="white")
    if tagline:
        f2 = _fit(dr, tagline, max_w, 62, bold=False)
        dr.text((left, sy + 245), tagline, font=f2, fill=(245, 245, 255))
    if schedule:
        f3 = font(44, True)
        tw = dr.textlength(schedule, font=f3)
        dr.rounded_rectangle((left, sy + 330, left + tw + 60, sy + 395), 30, fill=_hex(a))
        dr.text((left + 30, sy + 337), schedule, font=f3, fill=(10, 10, 20))
    out = config.channel_dir(ch["id"]) / "brand" / "banner.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "JPEG", quality=92)
    return out


def avatar(ch: dict, logo: Path | None = None) -> Path:
    """800 x 800 profile picture: the logo on the channel gradient, or big initials."""
    from PIL import Image, ImageDraw
    a, b = palette(ch)
    S = 800
    img = _shapes(gradient((S, S), a, b, 45), b, a, seed=7)
    dr = ImageDraw.Draw(img)
    if logo and Path(logo).exists() and not str(logo).endswith("logo.jpg"):
        try:
            lg = Image.open(logo).convert("RGBA")
            lg.thumbnail((520, 520))
            img.paste(lg, ((S - lg.width) // 2, (S - lg.height) // 2), lg)
        except OSError:
            logo = None
    else:
        name = ch.get("youtube_title") or ch.get("name") or "SG"
        words = [w for w in name.replace("-", " ").split() if w[:1].isalnum()]
        initials = "".join(w[0] for w in words[:2]).upper() or "SG"
        f = font(330 if len(initials) == 1 else 280, True)
        tw = dr.textlength(initials, font=f)
        dr.text(((S - tw) / 2 + 6, 216), initials, font=f, fill=(0, 0, 0))
        dr.text(((S - tw) / 2, 210), initials, font=f, fill="white")
    out = config.channel_dir(ch["id"]) / "brand" / "profile.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG")
    return out


DESC_SCHEMA = {"type": "object", "properties": {
    "description": {"type": "string"}, "keywords": {"type": "array", "items": {"type": "string"}},
    "tagline": {"type": "string"}}, "required": ["description", "keywords", "tagline"], "additionalProperties": False}


def description(cfg: dict, ch: dict, current: str = "") -> dict:
    """SEO channel description (max 1000 chars), keywords and a short banner tagline."""
    lang = ch.get("content_language", "en")
    llm = LLM(cfg)
    if llm.ready():
        try:
            res = llm.json(
                "You are a YouTube channel branding and SEO expert. You write channel descriptions that rank in "
                "search and make visitors subscribe: the main keywords in the first 2 lines, what viewers get, how "
                "often new videos come, a call to subscribe. Honest, friendly, advertiser-friendly, no hashtag spam.",
                f"Channel: {ch.get('youtube_title') or ch['name']}\nNiche: {ch.get('niche')}\nAudience: {ch.get('audience')}\n"
                f"Host: {ch.get('host_name') or '-'} ({ch.get('host_personality') or ''})\nUploads: {len(ch.get('upload_times') or [])}"
                f" Shorts a day\nCurrent description: {current[:600] or '-'}\nLanguage: {lang}\n\nReturn: description "
                "(max 900 characters, short paragraphs, may end with 'Business: <email>' placeholder only if the "
                "current one has an e-mail), keywords (10-15 short search phrases), tagline (max 6 words for the banner).",
                DESC_SCHEMA, max_tokens=1500)
            return {"description": res["description"].strip()[:1000],
                    "keywords": [k.strip() for k in res["keywords"] if k.strip()][:15],
                    "tagline": res["tagline"].strip()[:60]}
        except Exception as e:  # noqa: BLE001
            log.info("Channel description AI skipped: %s", e)
    name = ch.get("youtube_title") or ch["name"]
    niche = ch.get("niche") or ""
    if lang == "tr":
        text = (f"{name}: {niche}.\n\nHer gün {len(ch.get('upload_times') or [3])} kısa video ile merak ettiğin "
                f"şeyleri hızlı ve eğlenceli anlatıyoruz.\n\nYeni videoları kaçırmamak için abone ol ve bildirimleri aç! 🔔")
        tag = "Her gün yeni Shorts"
    else:
        text = (f"{name}: {niche}.\n\n{len(ch.get('upload_times') or [3])} new Shorts every day — quick, fun and easy "
                f"to understand.\n\nSubscribe and turn on notifications so you never miss a video! 🔔")
        tag = "New Shorts every day"
    kws = [w.strip() for w in niche.replace(" and ", ",").split(",") if w.strip()][:10]
    return {"description": text[:1000], "keywords": kws, "tagline": tag}


def keywords_text(words: list[str]) -> str:
    """YouTube wants keywords space-separated, phrases in quotes."""
    return " ".join(f'"{w}"' if " " in w else w for w in words)[:500]
