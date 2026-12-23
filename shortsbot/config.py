"""App settings (config.json) and per-channel folders.

Everything the user owns lives in USER_DIR, outside the app folder, so
updates and reinstalls never touch it:

    USER_DIR/config.json              app settings + list of channels
    USER_DIR/client_secret.json       Google OAuth client (shared by channels)
    USER_DIR/channels/<id>/           one folder per YouTube channel
        shortsbot.db, token.json, videos/
    USER_DIR/backups/                 database backups made before updates
"""

from __future__ import annotations

import copy
import datetime as dt
import json
import logging
import os
import shutil
import sys
import time
import uuid
from pathlib import Path

from . import secrets

log = logging.getLogger("shortsbot")
VERSION = 23


def app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def user_dir() -> Path:
    if sys.platform == "win32" and os.environ.get("APPDATA"):
        return Path(os.environ["APPDATA"]) / "ShortsGrowthStudio"
    return Path.home() / ".shortsgrowthstudio"


APP_DIR = app_dir()
USER_DIR = Path(os.environ.get("SHORTSBOT_HOME") or user_dir())
CHANNELS_DIR = USER_DIR / "channels"
BACKUP_DIR = USER_DIR / "backups"
CONFIG_PATH = USER_DIR / "config.json"
CLIENT_SECRET_PATH = USER_DIR / "client_secret.json"
LOG_PATH = USER_DIR / "app.log"
VERSION_PATH = APP_DIR / "VERSION"

CHANNEL_DEFAULTS: dict = {
    "id": "",
    "name": "My channel",
    "niche": "mind-blowing facts about science, space, history, animals and the human body",
    "audience": "viewers aged 16-35",
    "content_language": "en",
    "region_code": "US",
    "trend_queries": ["did you know facts", "science facts", "history facts", "space facts"],
    "autopilot": True,
    "videos_per_day": 3,         # 1..5 = the owner's choice, 0 = the app decides
    "daily_report_time": "23:30",
    "privacy_status": "public",
    "category_id": "27",
    "made_for_kids": False,
    "contains_synthetic_media": True,
    "voice_name": "",            # empty = default voice of the content language
    "voice_rate": 1.1,
    "video_length": "medium",    # short (20-30s) / medium (35-50s) / long (55-75s)
    "subtitle_position": "center",
    "font_size": 75,
    "bgm_volume": 0.15,
    "music": "none",             # none / own (your licensed music folder) / engine (built-in, licence unclear)
    "fact_check": True,          # the AI double-checks every script before rendering
    "review_before_publish": False,  # videos wait on the Videos tab until you approve them
    "video_clip_duration": 3,
    "delete_after_upload": False,
    # 1.2: the channel's host and voice stay the same in every video
    "host_name": "",             # e.g. "Max"; empty = the host never says a name
    "host_personality": "curious, warm and energetic; talks to the viewer like a smart friend",
    "host_signoff": "",          # optional catchphrase at the end of every video
    "voice_gender": "male",      # male / female
    "voice_energy": "lively",    # calm / balanced / lively
    "captions": "short",         # short (2-4 word captions) / word (one word at a time)
    "match_visuals": True,       # one stock clip per sentence, in script order
    "watermark": True,           # channel logo in the corner
    "outro": True,               # short "subscribe" card at the end
    "quality_loop": True,        # the AI scores each plan and rewrites weak ones (max 2 rounds)
    "research_similar": True,    # learn from similar successful Shorts before writing
    "series": True,              # make a "Part 2" when a video clearly beats the average
    "first_comment": True,       # post a question as the first comment after upload
    "profanity_filter": True,    # block swear words in scripts, titles and replies
    "auto_reply": False,         # reply to viewer comments automatically
    "auto_reply_per_day": 10,
    "auto_settings": True,       # 2.0.1: the app picks the best value of everything the owner does not choose
    "schedule_publish": True,    # prepare videos early, YouTube publishes them at the planned time
    "prepare_hours": 10,         # how many hours before a slot the video may be made
    "timezone": "",              # always "" since 2.0: every time in the app is this PC's own time
    "youtube_title": "",         # filled after connecting
    # 2.0: how the videos look. "auto" = the AI picks the look that explains each topic best
    "voice_engine": "free",      # 2.0: free (built-in voices) / elevenlabs (own key)
    "eleven_voice": "",          # ElevenLabs voice id; empty = picked by gender
    "visual_style": "auto",      # auto / pixel / vector / paper / stock
    "visual_styles": ["pixel", "vector", "paper", "stock"],  # what "auto" may choose from
    # 1.3: the app's own editor, style and sound
    "description": "",           # what the channel is about (also read from YouTube)
    "style_pack": "auto",        # auto / clean / energetic / neon / cinematic / minimal / playful
    "fx_level": "recommended",   # recommended / minimal / low / balanced / high
    "editor": True,              # the app edits the video (styled captions, effects, sounds)
    "hook_intro": True,          # big text + zoom + whoosh in the first 2 seconds
    "loop_end": True,            # the last sentence flows back into the first (rewatch loop)
    "stickers": True,            # emoji / GIF stickers on key words
    "sticker_source": "emoji",   # emoji / openverse / folder
    "sfx": True,                 # sound effects
    "sfx_source": "builtin",     # builtin / freesound / openverse / folder
    "music_genre": "auto",       # auto (from the style) or a genre
    "music_allow_attribution": False,  # also allow CC-BY music (credit is added to the description)
    "thumbnail": True,           # make and upload a thumbnail
    "video_qc": True,            # check the finished video before upload
    # 1.4: profile, brand kit, captions
    "tone": "auto",              # auto (from the style) / educational / fun / formal / friendly
    "custom_instructions": "",   # extra rules for every script of this channel
    "banned_terms": [],          # words / topics the channel never uses
    "caption_highlight": "keyword",  # keyword / word (karaoke) / none
    "caption_pos": "auto",       # auto / top / center / bottom
    # 1.4: originality and policy
    "originality": True,         # compare script, picture and sound with older videos
    "sensitive_guard": True,     # health / finance / legal topics: no persona, add a disclaimer, ask approval
    "approve_first": 5,          # the first N videos of a channel wait for approval (0 = off)
    # 1.4: A/B tests
    "ab_titles": True,           # try a second title when the first one underperforms
    "ab_hours": 24,
    "ab_thumbnails": True,
    # 1.4: comments
    "comment_classify": True,    # sort comments into question / praise / criticism / spam / abuse / idea
    "comment_moderation": "flag",  # off / flag (mark only) / hold (hide spam and abuse for review)
    "reply_drafts": True,        # write reply drafts that wait for approval
    "health_check": True,        # look for rejected / hidden / age-restricted / blocked videos daily
    "auto_playlists": True,      # put new videos into topic playlists
    # 2.2: channel page and community posts
    "profile_auto": True,        # the app fills in the channel page (description, banner, ...)
    "profile_locked": [],        # settings the owner typed or chose by hand: never changed automatically
    "community_auto": True,      # publish community posts by itself where YouTube allows it
    "community_per_week": 3,     # 0 = the app decides
}

DEFAULTS: dict = {
    "ui": {
        "language": "tr",        # tr / en
        "appearance": "dark",    # dark / light / system
        "scale": 1.0,
        "close_to_tray": True,   # 1.4: the X keeps the autopilot running in the tray
        "start_minimized": True,  # when started with Windows
    },
    "llm": {
        "provider": "gemini",
        "providers": {},         # provider id -> {"api_key", "model", "base_url"}
    },
    "stock": {
        "source": "pixabay",     # pixabay / pexels / coverr
        "pixabay_api_key": "",
        "pexels_api_key": "",
        "coverr_api_key": "",
        "music_folder": "",      # your own licensed music (e.g. YouTube Audio Library downloads)
    },
    "media": {
        "freesound_api_key": "", # free key from freesound.org (sound effects and music, CC0 only)
        "sfx_folder": "",        # your own sound effects (e.g. downloaded from Pixabay)
        "gif_folder": "",        # your own GIF / PNG stickers
        "elevenlabs_api_key": "",  # 2.0: the best (paid) voice; empty = the free voices
    },
    "moneyprinter": {
        "url": "http://127.0.0.1:8080",
        "api_key": "",
        "folder": "",
        "python": "python",
        "auto_start": False,
        "max_generation_minutes": 30,
        "threads": 2,            # render threads (fewer = cooler, quieter PC)
        "idle_stop_minutes": 10, # stop the engine when it is not needed (0 = keep running)
    },
    "schedule": {
        "trend_scan_hours": 8,
        "stats_refresh_hours": 2,
        "paused": False,          # pause every channel's autopilot at once
        "pause_on_battery": True, # laptops: wait for the charger before rendering
        "keep_awake": True,       # don't let Windows sleep in the middle of a job
        "keep_videos_days": 14,   # delete uploaded video files older than this (0 = never)
        "quota_limit": 10000,     # YouTube API units per day for the Google project
    },
    "update": {
        "repo": "dondurmaci63/Shorts-Growth-Studio",
        "branch": "desktop-app",
        "github_token": "",
        "check_on_start": True,
        "auto_report": True,      # with a GitHub token: send new errors automatically
        "send_reports": False,    # with a GitHub token: also send the daily stats summary (label "report")
        "drive_reports": True,    # daily stats go to a private folder in your Google Drive
    },
    "storage": {
        "enabled": True,          # 1.5: reports, analyses, statistics and videos go to Google Drive
        "account_email": "",      # the Google account that keeps the data (can differ from the channels)
        "root_id": "",            # the app's own "SG Studio Veri" folder
        "folders": {},
        "videos": True,           # also the finished videos and thumbnails
        "stats": True,            # statistics + daily analysis files
        "delete_local": False,    # free disk space: delete a video from this PC once it is safely in Drive
        "every_hours": 6,
    },
    "config_version": 0,
    "active_channel": "",
    "channels": [],
}


def _merge(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def ensure_dirs() -> None:
    for d in (USER_DIR, CHANNELS_DIR, BACKUP_DIR):
        d.mkdir(parents=True, exist_ok=True)


def channel_dir(channel_id: str) -> Path:
    d = CHANNELS_DIR / channel_id
    (d / "videos").mkdir(parents=True, exist_ok=True)
    return d


def new_channel(name: str = "My channel", **values) -> dict:
    ch = copy.deepcopy(CHANNEL_DEFAULTS)
    ch.update(values)
    ch["id"] = uuid.uuid4().hex[:8]
    ch["name"] = name
    return ch


def zone(name: str | None):
    """A tzinfo for the name, or None (= this PC's time) if empty or unknown."""
    if not name:
        return None
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name)
    except Exception:  # unknown name or no time zone data on this PC
        return None


def to_local(hhmm: str, tz_name: str | None) -> str:
    """'09:00' in the channel's zone -> the same moment on this PC's clock."""
    z = zone(tz_name)
    try:
        h, m = (int(x) for x in hhmm.split(":"))
    except ValueError:
        return hhmm
    if not z:
        return f"{h:02d}:{m:02d}"
    now = dt.datetime.now(z)
    moment = now.replace(hour=h, minute=m, second=0, microsecond=0)
    return moment.astimezone().strftime("%H:%M")


def get_channel(cfg: dict, channel_id: str | None = None) -> dict:
    cid = channel_id or cfg.get("active_channel")
    for ch in cfg["channels"]:
        if ch["id"] == cid:
            return ch
    return cfg["channels"][0]


def atomic_write(path: Path, text: str, tries: int = 5) -> None:
    """Write a file in one step. The temporary name is unique and a locked file (virus scanner, a second
    start) is tried again; the last failure is raised."""
    tmp = path.with_name(f"{path.name}.{os.getpid()}.{uuid.uuid4().hex[:6]}.tmp")
    try:
        for attempt in range(tries):
            try:
                tmp.write_text(text, encoding="utf-8")
                os.replace(tmp, path)
                return
            except PermissionError:
                if attempt == tries - 1:
                    raise
                time.sleep(0.1 * (attempt + 1))
    finally:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass


def _read_config() -> dict:
    """Read config.json; fall back to the last good copy if the file is damaged."""
    for path in (CONFIG_PATH, CONFIG_PATH.with_suffix(".bak")):
        if not path.exists():
            continue
        try:
            with path.open(encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
        except (OSError, ValueError):
            if path == CONFIG_PATH:
                try:
                    shutil.copy2(path, path.with_suffix(".broken"))
                except OSError:
                    pass
    return {}


def load() -> dict:
    ensure_dirs()
    raw = _read_config()
    _migrate_app_folder()
    cfg = _merge(DEFAULTS, raw)
    _migrate_single_channel(cfg, raw)
    if not cfg["channels"]:
        cfg["channels"].append(new_channel())
    cfg["channels"] = [_merge(CHANNEL_DEFAULTS, ch) for ch in cfg["channels"]]
    if not any(ch["id"] == cfg["active_channel"] for ch in cfg["channels"]):
        cfg["active_channel"] = cfg["channels"][0]["id"]
    _detect_moneyprinter(cfg)
    if cfg["update"]["repo"].lower() in ("dondurmaci63/youtube-autovideo",):  # repository was renamed
        cfg["update"]["repo"] = DEFAULTS["update"]["repo"]
    secrets.walk(cfg, secrets.reveal)
    version = int(raw.get("config_version") or 0)
    if not raw:
        cfg["config_version"] = VERSION
    elif version < VERSION and _backup_before_migration(raw):
        _migrate(cfg, version)
    if cfg["ui"].get("language") not in ("tr", "en"):
        cfg["ui"]["language"] = "en"
    try:
        save(cfg)
    except OSError as e:  # never keep the app from starting; the next change saves again
        log.warning("Could not save the settings: %s", e)
    return cfg


def _backup_before_migration(raw: dict) -> bool:
    """Keep the old settings once. False = no copy could be made, so nothing is removed this time."""
    copy_path = BACKUP_DIR / "config-2.0.json"
    if copy_path.exists():
        return True
    try:
        atomic_write(copy_path, json.dumps(raw, ensure_ascii=False, indent=2))
        return True
    except OSError as e:
        log.warning("Could not back up the settings, updating them later: %s", e)
        return False


def _migrate(cfg: dict, version: int) -> None:
    if version < 14:  # daily stats go to Google Drive (private) instead of public GitHub Issues
        cfg["update"]["send_reports"] = False
    if version < 20:  # every time in the app is this PC's own time
        for ch in cfg["channels"]:
            tz = ch.get("timezone") or ""
            if zone(tz):
                ch["daily_report_time"] = to_local(ch.get("daily_report_time") or "23:30", tz)
            ch["timezone"] = ""
    if version < 21:
        for ch in cfg["channels"]:
            ch["auto_settings_due"] = True
    if version < 23:
        for ch in cfg["channels"]:
            _to_american(ch)
    _drop_removed(cfg)
    cfg["config_version"] = VERSION


# What a channel with Turkish texts is about, in English: niche and trend searches by subject.
_ENGLISH = {
    "tech": ("how everyday technology works: phones, computers, AI, gadgets and the surprising stories behind them",
             ["how technology works", "tech facts", "smartphone tips", "ai explained"]),
    "biology": ("surprising biology: the human body, animals, cells and how life works",
                ["biology facts", "human body facts", "animal facts", "how the body works"]),
    "chemistry": ("chemistry in everyday life: elements, reactions and why materials behave the way they do",
                  ["chemistry facts", "chemistry experiments", "chemical reactions", "elements explained"]),
    "history": ("surprising true stories from history: ancient civilizations, inventions and forgotten events",
                ["history facts", "ancient history", "history stories", "forgotten history"]),
}


def _to_american(ch: dict) -> None:
    """2.2.1 (the owner's wish): every channel is in English, made for the US, with 3 Shorts a day."""
    from . import languages, profile_art
    if ch.get("content_language") != "en" or not str(ch.get("voice_name") or "en-").startswith("en-"):
        ch["voice_name"] = ch["eleven_voice"] = ""
    ch.update(content_language="en", region_code="US", videos_per_day=3)
    ch["profile_locked"] = [f for f in ch.get("profile_locked") or [] if f not in ("country", "language")]
    known = _ENGLISH.get(profile_art.subject(ch, ch.get("youtube_title", "")))
    if known and languages.looks_turkish(ch.get("niche")):
        ch["niche"] = known[0]
    if languages.looks_turkish(ch.get("audience")):
        ch["audience"] = CHANNEL_DEFAULTS["audience"]
    for key in ("description", "host_signoff"):
        if languages.looks_turkish(ch.get(key)):
            ch[key] = ""
    queries = ch.get("trend_queries") or []
    if queries == CHANNEL_DEFAULTS["trend_queries"] or languages.looks_turkish(" ".join(map(str, queries))):
        ch["trend_queries"] = list(known[1] if known else CHANNEL_DEFAULTS["trend_queries"])


def _drop_removed(cfg: dict) -> None:
    """2.1: settings of removed features leave the file. Keys, tokens and channels stay."""
    keep = {"ui": ("tray_hint_shown",)}
    for key in [k for k in cfg if k not in DEFAULTS]:
        del cfg[key]
    for section, default in DEFAULTS.items():
        if isinstance(default, dict) and isinstance(cfg.get(section), dict):
            for key in [k for k in cfg[section] if k not in default and k not in keep.get(section, ())]:
                del cfg[section][key]
    for ch in cfg["channels"]:
        for key in [k for k in ch if k not in CHANNEL_DEFAULTS and k != "auto_settings_due"]:
            del ch[key]


def save(cfg: dict) -> None:
    """Write config.json atomically; API keys are encrypted for this Windows user."""
    ensure_dirs()
    data = copy.deepcopy(cfg)
    secrets.walk(data, secrets.protect)
    if CONFIG_PATH.exists():
        try:
            shutil.copy2(CONFIG_PATH, CONFIG_PATH.with_suffix(".bak"))
        except OSError:
            pass
    atomic_write(CONFIG_PATH, json.dumps(data, ensure_ascii=False, indent=2))


# ------------------------------------------------------------- migrations
def _migrate_app_folder() -> None:
    """Very old versions kept config/data in the app folder."""
    if APP_DIR == USER_DIR:
        return
    for name, dest in (("config.json", CONFIG_PATH), ("client_secret.json", CLIENT_SECRET_PATH)):
        src = APP_DIR / name
        if src.exists() and not dest.exists():
            shutil.move(str(src), str(dest))
    old_data = APP_DIR / "data"
    if old_data.is_dir() and not (USER_DIR / "data").exists():
        shutil.move(str(old_data), str(USER_DIR / "data"))


def _migrate_single_channel(cfg: dict, raw: dict) -> None:
    """Versions before 1.0 had one channel; turn it into channel #1."""
    if raw.get("channels") or not raw:
        return
    old_ch, old_v, old_y, old_s = (raw.get(k, {}) for k in ("channel", "video", "youtube", "schedule"))
    ch = new_channel("Kanal 1")
    for key, src in (("niche", old_ch), ("audience", old_ch), ("region_code", old_ch),
                     ("voice_name", old_v), ("voice_rate", old_v), ("delete_after_upload", old_v),
                     ("video_clip_duration", old_v), ("font_size", old_v), ("subtitle_position", old_v),
                     ("bgm_volume", old_v), ("privacy_status", old_y), ("category_id", old_y),
                     ("trend_queries", old_y), ("made_for_kids", old_y), ("contains_synthetic_media", old_y),
                     ("upload_times", old_s), ("daily_report_time", old_s)):
        if key in src:
            ch[key] = src[key]
    if "enabled" in old_s:
        ch["autopilot"] = old_s["enabled"]
    old_llm = raw.get("llm", {})
    prov = cfg["llm"]["providers"]
    if old_llm.get("gemini_api_key"):
        prov["gemini"] = {"api_key": old_llm["gemini_api_key"], "model": old_llm.get("gemini_model", "")}
    if old_llm.get("anthropic_api_key"):
        prov["claude"] = {"api_key": old_llm["anthropic_api_key"], "model": old_llm.get("claude_model", "")}
    m = raw.get("moneyprinter", {})
    for k in ("pixabay_api_key", "pexels_api_key"):
        if m.get(k):
            cfg["stock"][k] = m[k]
    if old_v.get("max_generation_minutes"):
        cfg["moneyprinter"]["max_generation_minutes"] = old_v["max_generation_minutes"]
    if old_v.get("video_source"):
        cfg["stock"]["source"] = old_v["video_source"]
    for k in ("channel", "video", "youtube"):
        cfg.pop(k, None)
    for k in ("enabled", "upload_times", "daily_report_time"):
        cfg["schedule"].pop(k, None)
    for k in ("pixabay_api_key", "pexels_api_key"):
        cfg["moneyprinter"].pop(k, None)
    for k in ("gemini_api_key", "gemini_model", "anthropic_api_key", "claude_model", "base_url", "api_key", "model"):
        cfg["llm"].pop(k, None)
    cfg["channels"] = [ch]
    cfg["active_channel"] = ch["id"]
    # Move the old data folder into the channel folder.
    old_data = USER_DIR / "data"
    dest = channel_dir(ch["id"])
    if old_data.is_dir():
        for item in old_data.iterdir():
            target = dest / item.name
            if not target.exists():
                shutil.move(str(item), str(target))
        shutil.rmtree(old_data, ignore_errors=True)


def _detect_moneyprinter(cfg: dict) -> None:
    m = cfg["moneyprinter"]
    local = APP_DIR / "MoneyPrinterTurbo"
    if m.get("folder") or not (local / "main.py").exists():
        return
    m["folder"] = str(local)
    venv_py = local / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    if venv_py.exists():
        m["python"] = str(venv_py)
    m["auto_start"] = True


def find_client_secret() -> Path:
    if not CLIENT_SECRET_PATH.exists():
        for candidate in APP_DIR.glob("client_secret*.json"):
            shutil.copy2(candidate, CLIENT_SECRET_PATH)
            break
    return CLIENT_SECRET_PATH


def installed_version() -> dict:
    try:
        return json.loads(VERSION_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
