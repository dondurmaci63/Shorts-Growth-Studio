"""Settings stored in config.json next to the app."""

from __future__ import annotations

import copy
import json
import os
import shutil
import sys
from pathlib import Path


def app_dir() -> Path:
    # When packaged with PyInstaller, keep data next to the .exe.
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def user_dir() -> Path:
    """Settings, keys and collected data live outside the app folder,
    so updating or reinstalling the app never touches them."""
    if sys.platform == "win32" and os.environ.get("APPDATA"):
        return Path(os.environ["APPDATA"]) / "ShortsGrowthStudio"
    return Path.home() / ".shortsgrowthstudio"


APP_DIR = app_dir()
USER_DIR = Path(os.environ.get("SHORTSBOT_HOME") or user_dir())
DATA_DIR = USER_DIR / "data"
OUTPUT_DIR = DATA_DIR / "videos"
REPORT_DIR = DATA_DIR / "reports"
BACKUP_DIR = USER_DIR / "backups"
CONFIG_PATH = USER_DIR / "config.json"
CLIENT_SECRET_PATH = USER_DIR / "client_secret.json"
TOKEN_PATH = DATA_DIR / "token.json"
DB_PATH = DATA_DIR / "shortsbot.db"
LOG_PATH = DATA_DIR / "app.log"
VERSION_PATH = APP_DIR / "VERSION"

DEFAULTS: dict = {
    "channel": {
        "niche": "mind-blowing facts about science, space, history, animals and the human body",
        "audience": "English-speaking viewers aged 16-35 in the US, UK and Canada",
        "region_code": "US",
    },
    "llm": {
        # "gemini" (free key from aistudio.google.com/apikey) is the default.
        # "claude" uses the official Anthropic SDK (paid API key).
        # "openai_compatible" works with Groq, OpenRouter, Ollama, DeepSeek...
        "provider": "gemini",
        "gemini_api_key": "",
        "gemini_model": "gemini-2.5-flash",
        "anthropic_api_key": "",
        "claude_model": "claude-opus-5-5",
        "base_url": "",
        "api_key": "",
        "model": "",
    },
    "moneyprinter": {
        "url": "http://127.0.0.1:8080",
        "api_key": "",
        # Optional: folder of MoneyPrinterTurbo; the app starts `python main.py` there.
        "folder": "",
        "python": "python",
        "auto_start": False,
        # Written into MoneyPrinterTurbo's config.toml (stock footage sources).
        "pexels_api_key": "",
        "pixabay_api_key": "",
    },
    "video": {
        "voice_name": "en-US-AndrewNeural-Male",
        "voice_rate": 1.1,
        "video_source": "pixabay",
        "video_clip_duration": 3,
        "font_name": "BeVietnamPro-Bold.ttf",
        "font_size": 75,
        "subtitle_position": "center",
        "bgm_volume": 0.15,
        "max_generation_minutes": 30,
        "delete_after_upload": False,
    },
    "youtube": {
        "privacy_status": "public",
        "category_id": "27",
        "made_for_kids": False,
        "contains_synthetic_media": True,
        "trend_queries": ["did you know facts", "science facts", "history facts", "space facts"],
    },
    "update": {
        "repo": "dondurmaci63/youtube-autovideo",
        "branch": "desktop-app",
        "github_token": "",
        "check_on_start": True,
    },
    "schedule": {
        "enabled": True,
        "upload_times": ["09:00", "15:00", "21:00"],
        "trend_scan_hours": 8,
        "stats_refresh_hours": 2,
        "daily_report_time": "23:30",
    },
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
    for d in (USER_DIR, DATA_DIR, OUTPUT_DIR, REPORT_DIR, BACKUP_DIR):
        d.mkdir(parents=True, exist_ok=True)
    _migrate_old_layout()


def _migrate_old_layout() -> None:
    """Move files from the app folder (older versions) into the user folder."""
    for name, dest in (("config.json", CONFIG_PATH), ("client_secret.json", CLIENT_SECRET_PATH)):
        src = APP_DIR / name
        if src.exists() and not dest.exists() and APP_DIR != USER_DIR:
            shutil.move(str(src), str(dest))
    old_data = APP_DIR / "data"
    if old_data.is_dir() and not DB_PATH.exists() and APP_DIR != USER_DIR:
        for item in old_data.iterdir():
            target = DATA_DIR / item.name
            if not target.exists():
                shutil.move(str(item), str(target))


def find_client_secret() -> Path:
    """client_secret.json may also be dropped into the app folder; adopt it."""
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


def load() -> dict:
    ensure_dirs()
    if CONFIG_PATH.exists():
        with CONFIG_PATH.open(encoding="utf-8") as f:
            cfg = _merge(DEFAULTS, json.load(f))
    else:
        cfg = copy.deepcopy(DEFAULTS)
    _detect_moneyprinter(cfg)
    save(cfg)
    return cfg


def _detect_moneyprinter(cfg: dict) -> None:
    """Use the MoneyPrinterTurbo copy installed next to the app, if any."""
    m = cfg["moneyprinter"]
    local = APP_DIR / "MoneyPrinterTurbo"
    if m.get("folder") or not (local / "main.py").exists():
        return
    m["folder"] = str(local)
    venv_py = local / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    if venv_py.exists():
        m["python"] = str(venv_py)
    m["auto_start"] = True


def save(cfg: dict) -> None:
    tmp = CONFIG_PATH.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    tmp.replace(CONFIG_PATH)
