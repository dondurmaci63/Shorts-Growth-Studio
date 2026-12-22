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
import os
import shutil
import sys
import uuid
from pathlib import Path

from . import secrets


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
    "upload_times": ["09:00", "15:00", "21:00"],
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
    "auto_times": False,         # move upload times to the hours that work best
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
    "style_accent": "",          # optional own colours (#RRGGBB) on top of the pack
    "style_text": "",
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
    "locked": [],                # settings groups "Best settings" must not change
    # 1.4: profile, brand kit, captions
    "tone": "auto",              # auto (from the style) / educational / fun / formal / friendly
    "custom_instructions": "",   # extra rules for every script of this channel
    "prompt_templates": {},      # content format -> extra instructions for that format
    "banned_terms": [],          # words / topics the channel never uses
    "brand_logo": "",            # own logo file (empty = the YouTube channel picture)
    "brand_font": "",            # own .ttf/.otf font for captions
    "brand_color": "",           # own main colour (#RRGGBB) for the end card
    "intro_clip": "",            # short video put before every video (optional)
    "outro_clip": "",            # short video put after every video (optional)
    "caption_font": "",          # caption overrides on top of the style pack ("" / 0 = pack)
    "caption_size": 0,
    "caption_color": "",
    "caption_outline_color": "",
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
    # 1.4: news
    "news": False,               # follow news and make videos about fresh stories
    "news_keywords": [],
    "news_feeds": [],            # extra RSS feed links
    "news_per_day": 1,
    "news_hot": True,            # a very hot story jumps the queue
    # 1.4: comments
    "comment_classify": True,    # sort comments into question / praise / criticism / spam / abuse / idea
    "comment_moderation": "flag",  # off / flag (mark only) / hold (hide spam and abuse for review)
    "reply_drafts": True,        # write reply drafts that wait for approval
    "faq": [],                   # [{"q": ..., "a": ...}] ready answers
    # 1.4: analytics
    "competitors": [],           # public channel ids / @handles to follow
    "weekly_report": True,       # weekly summary by Telegram / e-mail
    # 1.5: account management
    "inbox": True,               # read the channel's Gmail (after "Connect Gmail"), sort and summarise it
    "inbox_minutes": 30,         # how often new mails are read
    "mail_notify": True,         # tell the owner about important / risky mails
    "morning": True,             # morning summary every day
    "morning_time": "08:30",
    "morning_notify": True,      # also by Telegram / e-mail (if set up) and as a desktop pop-up
    "health_check": True,        # look for rejected / hidden / age-restricted / blocked videos daily
    "auto_playlists": True,      # put new videos into topic playlists
    "refresh_old": True,         # new title/description/tags ideas for weak old videos (weekly)
    "refresh_auto": False,       # apply those ideas without asking
    "community_drafts": True,    # 3 community post drafts every week
    "business_email": "",        # contact address for the media kit
}

DEFAULTS: dict = {
    "ui": {
        "language": "tr",
        "appearance": "dark",    # dark / light / system
        "accent": "aurora",
        "theme": "aurora",       # aurora (1.5) / classic / midnight / graphite / ocean / forest / sunset
        "animations": True,      # 1.5: smooth page changes, counters and charts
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
        "drive_folder_id": "",
        "pinned_version": "",     # "" = newest; a tag like v1.3.0 = stay on that version
    },
    "notify": {
        "telegram_token": "",     # weekly report by Telegram (bot token from @BotFather)
        "telegram_chat": "",
        "smtp_host": "",          # or by e-mail (e.g. smtp.gmail.com with an app password)
        "smtp_port": 587,
        "smtp_user": "",
        "smtp_password": "",
        "email_to": "",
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
        "ask_account": False,     # show the "which Drive account?" question once
    },
    "web": {
        "enabled": False,         # web panel in the browser (http://127.0.0.1:port)
        "port": 8765,
        "lan": False,             # also reachable from phones in the same Wi-Fi
        "web_token": "",          # password of the web panel (made automatically)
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


TIMEZONES = ["", "America/New_York", "America/Chicago", "America/Denver", "America/Los_Angeles",
             "America/Toronto", "America/Mexico_City", "America/Sao_Paulo", "Europe/London",
             "Europe/Berlin", "Europe/Paris", "Europe/Madrid", "Europe/Rome", "Europe/Amsterdam",
             "Europe/Warsaw", "Europe/Istanbul", "Europe/Moscow", "Asia/Dubai", "Asia/Kolkata",
             "Asia/Jakarta", "Asia/Tokyo", "Asia/Taipei", "Asia/Shanghai",
             "Australia/Sydney"]


def zone(name: str | None):
    """A tzinfo for the name, or None (= this PC's time) if empty or unknown."""
    if not name:
        return None
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name)
    except Exception:  # unknown name or no time zone data on this PC
        return None


def channel_now(ch: dict) -> dt.datetime:
    """Current time in the channel's audience time zone, as a naive datetime (used by the scheduler)."""
    z = zone(ch.get("timezone"))
    return dt.datetime.now(z).replace(tzinfo=None) if z else dt.datetime.now()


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
    _migrate_14(cfg)
    _migrate_15(cfg)
    _migrate_20(cfg)
    _migrate_201(cfg)
    save(cfg)
    return cfg


_REMOVED_20 = ("longform", "longform_minutes", "longform_day", "longform_time", "teaser", "clips_per_long",
               "platforms", "platform_delay_minutes", "tiktok_privacy")


def _migrate_20(cfg: dict) -> None:
    """2.0: YouTube Shorts only, and every time in the app is this PC's own time.

    Upload times that were in the audience's zone are turned into local ones once (same moments).
    Removed settings are dropped; everything else, the videos and the sign-ins stay as they were.
    """
    if int(cfg.get("config_version") or 0) >= 20:
        return
    for ch in cfg["channels"]:
        for key in _REMOVED_20:
            ch.pop(key, None)
        tz = ch.get("timezone") or ""
        if zone(tz):
            ch["upload_times"] = sorted({to_local(x, tz) for x in ch.get("upload_times") or []})
            for key in ("daily_report_time", "morning_time"):
                ch[key] = to_local(ch.get(key) or CHANNEL_DEFAULTS[key], tz)
            ch["zone_before_20"] = tz  # the engine converts the slots that are already made, once
        ch["timezone"] = ""
    cfg.pop("platforms", None)
    cfg["config_version"] = 20


def _migrate_201(cfg: dict) -> None:
    """2.0.1: five Shorts a day at the audience's busy hours, a calmer and faster window."""
    if int(cfg.get("config_version") or 0) >= 21:
        return
    from .languages import upload_times
    for ch in cfg["channels"]:
        ch["upload_times"] = upload_times(ch.get("region_code") or "US", 5)
        ch["auto_times"] = False  # the weekly check moves the times now
        ch["auto_settings_due"] = True
    cfg["ui"]["animations"] = False
    cfg["config_version"] = 21


def _migrate_15(cfg: dict) -> None:
    """1.5: the new look once, and ask which Google Drive account keeps the data."""
    if int(cfg.get("config_version") or 0) < 15:
        cfg["ui"]["theme"], cfg["ui"]["accent"] = "aurora", "aurora"
        cfg["storage"]["ask_account"] = True
        if cfg["update"].get("drive_folder_id"):
            cfg["update"]["drive_folder_id"] = ""  # old reports folder; 1.5 uses "SG Studio Veri"
        cfg["config_version"] = 15


def _migrate_14(cfg: dict) -> None:
    """1.4: daily stats go to Google Drive (private) instead of public GitHub Issues."""
    if int(cfg.get("config_version") or 0) < 14:
        cfg["update"]["send_reports"] = False
        cfg["config_version"] = 14
    if not cfg["web"].get("web_token"):
        cfg["web"]["web_token"] = uuid.uuid4().hex[:12]


def save(cfg: dict) -> None:
    """Write config.json atomically; API keys are encrypted for this Windows user."""
    ensure_dirs()
    data = copy.deepcopy(cfg)
    secrets.walk(data, secrets.protect)
    tmp = CONFIG_PATH.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    if CONFIG_PATH.exists():
        try:
            shutil.copy2(CONFIG_PATH, CONFIG_PATH.with_suffix(".bak"))
        except OSError:
            pass
    tmp.replace(CONFIG_PATH)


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
