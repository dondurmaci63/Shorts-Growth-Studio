"""Settings stored in config.json next to the app."""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path


def app_dir() -> Path:
    # When packaged with PyInstaller, keep data next to the .exe.
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


APP_DIR = app_dir()
DATA_DIR = APP_DIR / "data"
OUTPUT_DIR = DATA_DIR / "videos"
REPORT_DIR = DATA_DIR / "reports"
CONFIG_PATH = APP_DIR / "config.json"
CLIENT_SECRET_PATH = APP_DIR / "client_secret.json"
TOKEN_PATH = DATA_DIR / "token.json"
DB_PATH = DATA_DIR / "shortsbot.db"
LOG_PATH = DATA_DIR / "app.log"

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
    for d in (DATA_DIR, OUTPUT_DIR, REPORT_DIR):
        d.mkdir(parents=True, exist_ok=True)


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
