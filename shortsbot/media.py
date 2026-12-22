"""Royalty-free sound effects, background music and stickers (1.3).

Sources (selectable per channel):
  sound effects  builtin (made on this PC, 100% original) / freesound (CC0 only) / openverse (CC0, PD) / folder
  music          none / own folder / engine (built-in songs) / freesound / openverse
  stickers       emoji (Noto emoji, Apache 2.0) / openverse (CC0 GIFs) / folder (your own GIF/PNG)

Pixabay's sounds and music have no API (the Pixabay API only serves images and videos),
so Pixabay audio is used by downloading it into your own folder ("folder" source).

Everything is cached on disk, so the same file is downloaded only once. Any network
problem falls back to the built-in sounds, so a video is never blocked by a source.
"""
from __future__ import annotations

import json
import logging
import random
import subprocess
import sys
from pathlib import Path

import requests

from . import config

log = logging.getLogger("shortsbot")
_NO_WINDOW = (0x08000000 | 0x00004000) if sys.platform == "win32" else 0  # no console, below normal priority

SFX_KINDS = ["whoosh", "pop", "ding", "boom", "rise", "click"]
SFX_SOURCES = ["builtin", "freesound", "openverse", "folder"]
MUSIC_SOURCES = ["none", "own", "engine", "freesound", "openverse"]
STICKER_SOURCES = ["emoji", "openverse", "folder"]
AUDIO_TYPES = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"}
IMAGE_TYPES = {".gif", ".png", ".webp"}

FREESOUND = "https://freesound.org/apiv2"
OPENVERSE = "https://api.openverse.org/v1"
NOTO = "https://raw.githubusercontent.com/googlefonts/noto-emoji/main/2D/png/512/emoji_u{code}.png"
UA = {"User-Agent": "ShortsGrowthStudio/1.3 (desktop app)"}

# Built-in sound effects, synthesised with ffmpeg: original audio, no licence questions.
_SYNTH = {
    "whoosh": ("anoisesrc=d=0.55:c=pink:a=0.7:r=44100,bandpass=f=1400:width_type=o:w=2.5,"
               "afade=t=in:d=0.3:curve=exp,afade=t=out:st=0.3:d=0.25,volume=2.2"),
    "pop": "aevalsrc='0.9*sin(2*PI*(520+2600*exp(-30*t))*t)*exp(-28*t)':d=0.16:s=44100",
    "ding": ("aevalsrc='0.55*sin(2*PI*1318*t)*exp(-5*t)+0.25*sin(2*PI*2637*t)*exp(-8*t)"
             "+0.12*sin(2*PI*3951*t)*exp(-12*t)':d=0.9:s=44100"),
    "boom": ("aevalsrc='0.95*sin(2*PI*(55+90*exp(-9*t))*t)*exp(-3.5*t)':d=0.9:s=44100,"
             "lowpass=f=900"),
    "rise": ("aevalsrc='0.35*sin(2*PI*(220+900*t*t)*t)+0.15*sin(2*PI*(440+1800*t*t)*t)':d=0.9:s=44100,"
             "afade=t=in:d=0.6,afade=t=out:st=0.8:d=0.1"),
    "click": "aevalsrc='0.8*sin(2*PI*2200*t)*exp(-120*t)':d=0.06:s=44100",
}
_QUERIES = {"whoosh": "whoosh", "pop": "pop bubble", "ding": "ding bell", "boom": "boom impact",
            "rise": "riser", "click": "click ui"}
_GENRE_QUERIES = {"upbeat": "upbeat happy", "lofi": "lofi chill", "electronic": "electronic beat",
                  "cinematic": "cinematic epic", "corporate": "corporate background", "acoustic": "acoustic guitar",
                  "ambient": "ambient calm", "funny": "funny quirky", "auto": "background music"}


def media_dir(*parts: str) -> Path:
    p = config.USER_DIR.joinpath("media", *parts)
    p.mkdir(parents=True, exist_ok=True)
    return p


def _credits_path() -> Path:
    return media_dir() / "credits.json"


def _credits() -> dict:
    try:
        return json.loads(_credits_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _remember_credit(path: Path, text: str) -> None:
    data = _credits()
    data[path.name] = text
    try:
        _credits_path().write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass


def credit_for(path: Path | None) -> str:
    """Attribution text a file needs in the description ('' when none is needed)."""
    return _credits().get(path.name, "") if path else ""


def _download(url: str, dest: Path, timeout: int = 30) -> Path | None:
    try:
        with requests.get(url, headers=UA, stream=True, timeout=timeout) as r:
            if r.status_code != 200:
                return None
            tmp = dest.with_suffix(dest.suffix + ".part")
            with tmp.open("wb") as f:
                for chunk in r.iter_content(1 << 16):
                    f.write(chunk)
            if tmp.stat().st_size < 500:
                tmp.unlink(missing_ok=True)
                return None
            tmp.replace(dest)
            return dest
    except (requests.RequestException, OSError) as e:
        log.info("Download failed (%s): %s", url.split("?")[0], e)
        return None


# ------------------------------------------------------------------ sound effects
def builtin_sfx(ffmpeg: str, kind: str) -> Path | None:
    dest = media_dir("sfx") / f"builtin_{kind}.wav"
    if dest.exists() and dest.stat().st_size > 1000:
        return dest
    spec = _SYNTH.get(kind)
    if not spec or not ffmpeg:
        return None
    try:
        r = subprocess.run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", spec,
                            "-ac", "2", "-ar", "44100", str(dest)],
                           capture_output=True, timeout=60, creationflags=_NO_WINDOW)
        if r.returncode == 0 and dest.exists():
            return dest
        log.info("Built-in sound %s failed: %s", kind, r.stderr.decode(errors="ignore")[-300:])
    except (OSError, subprocess.SubprocessError) as e:
        log.info("Built-in sound %s failed: %s", kind, e)
    return None


def _freesound(api_key: str, query: str, max_dur: float, dest_stem: str, folder: str, keep: int = 3) -> Path | None:
    if not api_key:
        return None
    cached = sorted(media_dir(folder).glob(f"{dest_stem}_fs*.mp3"))
    if len(cached) >= keep:
        return random.choice(cached)
    try:
        r = requests.get(f"{FREESOUND}/search/", headers=UA, timeout=20, params={
            "query": query, "token": api_key, "page_size": 15, "sort": "rating_desc",
            "filter": f'license:"Creative Commons 0" duration:[0.1 TO {max_dur}]',
            "fields": "id,name,previews,license,username,duration"})
        if r.status_code != 200:
            log.info("Freesound search failed: HTTP %s", r.status_code)
            return random.choice(cached) if cached else None
        results = [x for x in r.json().get("results") or [] if "Creative Commons 0" in (x.get("license") or "")
                   or x.get("license", "").endswith("/zero/1.0/")]
    except (requests.RequestException, ValueError) as e:
        log.info("Freesound search failed: %s", e)
        return random.choice(cached) if cached else None
    random.shuffle(results)
    for x in results[:3]:
        url = (x.get("previews") or {}).get("preview-hq-mp3")
        if url:
            got = _download(url, media_dir(folder) / f"{dest_stem}_fs{x['id']}.mp3")
            if got:
                return got
    return random.choice(cached) if cached else None


def _openverse_audio(query: str, category: str, length: str, dest_stem: str, folder: str,
                     allow_by: bool = False, keep: int = 3) -> Path | None:
    cached = sorted(media_dir(folder).glob(f"{dest_stem}_ov*"))
    cached = [p for p in cached if p.suffix.lower() in AUDIO_TYPES]
    if len(cached) >= keep:
        return random.choice(cached)
    licences = "cc0,pdm" + (",by" if allow_by else "")
    try:
        r = requests.get(f"{OPENVERSE}/audio/", headers=UA, timeout=20, params={
            "q": query, "category": category, "length": length, "license": licences,
            "extension": "mp3", "page_size": 15, "mature": "false"})
        if r.status_code != 200:
            log.info("Openverse search failed: HTTP %s", r.status_code)
            return random.choice(cached) if cached else None
        results = [x for x in r.json().get("results") or [] if x.get("url")]
    except (requests.RequestException, ValueError) as e:
        log.info("Openverse search failed: %s", e)
        return random.choice(cached) if cached else None
    random.shuffle(results)
    for x in results[:3]:
        ext = "." + (x.get("filetype") or "mp3").lower().lstrip(".")
        ext = ext if ext in AUDIO_TYPES else ".mp3"
        dest = media_dir(folder) / f"{dest_stem}_ov{str(x.get('id', ''))[:12]}{ext}"
        got = _download(x["url"], dest)
        if got:
            if (x.get("license") or "").lower() not in ("cc0", "pdm"):
                _remember_credit(got, x.get("attribution") or f"\"{x.get('title')}\" by {x.get('creator')} "
                                 f"({x.get('license')}) {x.get('foreign_landing_url') or ''}".strip())
            return got
    return random.choice(cached) if cached else None


def _from_folder(folder: str, kinds: set[str], hint: str = "") -> Path | None:
    p = Path(folder or "")
    if not folder or not p.is_dir():
        return None
    files = [f for f in p.iterdir() if f.suffix.lower() in kinds and f.is_file()]
    if hint:
        named = [f for f in files if hint.lower() in f.stem.lower()]
        files = named or files
    return random.choice(files) if files else None


def sfx(cfg: dict, ch: dict, ffmpeg: str, kind: str) -> Path | None:
    """One sound effect of the given kind from the channel's source (falls back to built-in)."""
    kind = kind if kind in SFX_KINDS else "pop"
    source = ch.get("sfx_source") or "builtin"
    m = cfg.get("media", {})
    got = None
    if source == "freesound":
        got = _freesound(m.get("freesound_api_key", ""), _QUERIES[kind], 2.5, kind, "sfx")
    elif source == "openverse":
        got = _openverse_audio(_QUERIES[kind], "sound_effect", "shortest", kind, "sfx")
    elif source == "folder":
        got = _from_folder(m.get("sfx_folder", ""), AUDIO_TYPES, kind)
    return got or builtin_sfx(ffmpeg, kind)


# ------------------------------------------------------------------ music
def engine_songs(cfg: dict) -> list[Path]:
    folder = (cfg.get("moneyprinter", {}).get("folder") or "").strip()
    p = Path(folder) / "resource" / "songs" if folder else None
    return sorted(f for f in p.glob("*") if f.suffix.lower() in AUDIO_TYPES) if p and p.is_dir() else []


def music(cfg: dict, ch: dict, genre: str, avoid: set[str] | None = None) -> Path | None:
    """Background music for one video, or None. 1.4: a track used in the last videos is avoided."""
    avoid = avoid or set()
    got = None
    for _ in range(4):
        got = _music_once(cfg, ch, genre)
        if not got or got.name not in avoid:
            return got
    return got


def _music_once(cfg: dict, ch: dict, genre: str) -> Path | None:
    mode = ch.get("music", "none")
    m = cfg.get("media", {})
    query = _GENRE_QUERIES.get(genre, _GENRE_QUERIES["auto"])
    if mode == "own":
        got = _from_folder(cfg.get("stock", {}).get("music_folder", ""), AUDIO_TYPES, genre)
        if not got:
            log.warning("No music files found in the music folder, making the video without music")
        return got
    if mode == "engine":
        songs = engine_songs(cfg)
        return random.choice(songs) if songs else None
    if mode == "freesound":
        return _freesound(m.get("freesound_api_key", ""), query + " music loop", 120, f"music_{genre}", "music", keep=8)
    if mode == "openverse":
        return _openverse_audio(query, "music", "short,medium", f"music_{genre}", "music",
                                allow_by=bool(ch.get("music_allow_attribution", True)), keep=8)
    return None


# ------------------------------------------------------------------ stickers
def emoji_code(emoji: str) -> str:
    """'🤯' -> '1f92f' (Noto file name; variation selectors dropped)."""
    return "_".join(f"{ord(c):x}" for c in emoji if ord(c) not in (0xFE0F, 0xFE0E))


def emoji_png(emoji: str) -> Path | None:
    code = emoji_code(emoji.strip())
    if not code:
        return None
    dest = media_dir("stickers") / f"emoji_{code}.png"
    if dest.exists():
        return dest
    return _download(NOTO.format(code=code), dest, timeout=20)


def _openverse_gif(query: str) -> Path | None:
    stem = "gif_" + "".join(c for c in query.lower() if c.isalnum())[:20]
    cached = sorted(media_dir("stickers").glob(f"{stem}_*.gif"))
    if cached:
        return random.choice(cached)
    try:
        r = requests.get(f"{OPENVERSE}/images/", headers=UA, timeout=20, params={
            "q": query, "extension": "gif", "license": "cc0,pdm", "page_size": 10, "mature": "false"})
        results = [x for x in (r.json().get("results") or []) if x.get("url")] if r.status_code == 200 else []
    except (requests.RequestException, ValueError) as e:
        log.info("Openverse GIF search failed: %s", e)
        return None
    for x in results[:3]:
        got = _download(x["url"], media_dir("stickers") / f"{stem}_{str(x.get('id', ''))[:10]}.gif")
        if got and got.stat().st_size < 6_000_000:
            return got
    return None


def sticker(cfg: dict, ch: dict, emoji: str, word: str = "") -> Path | None:
    """A sticker for a moment in the video: the channel's source first, the emoji as fallback."""
    source = ch.get("sticker_source") or "emoji"
    got = None
    if source == "openverse" and word:
        got = _openverse_gif(word + " reaction")
    elif source == "folder":
        got = _from_folder(cfg.get("media", {}).get("gif_folder", ""), IMAGE_TYPES, word)
    return got or (emoji_png(emoji) if emoji else None)


def prune(max_files: int = 400) -> None:
    """Keep the media cache small (oldest files go first)."""
    root = config.USER_DIR / "media"
    if not root.is_dir():
        return
    files = sorted((p for p in root.rglob("*") if p.is_file() and p.name != "credits.json"
                    and not p.name.startswith("builtin_")), key=lambda p: p.stat().st_mtime)
    for p in files[:-max_files] if len(files) > max_files else []:
        p.unlink(missing_ok=True)


def touch(path: Path | None) -> None:
    if path:
        try:
            path.touch()
        except OSError:
            pass
