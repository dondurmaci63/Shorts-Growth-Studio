"""One-click updates from GitHub. User data lives in config.USER_DIR and is never touched."""

from __future__ import annotations

import datetime as dt
import logging
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import requests

from . import config

log = logging.getLogger("shortsbot")
API = "https://api.github.com"


def _headers(cfg: dict) -> dict:
    h = {"Accept": "application/vnd.github+json", "User-Agent": "ShortsGrowthStudio-updater"}
    token = (cfg.get("update", {}).get("github_token") or "").strip()
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


def check(cfg: dict) -> dict:
    """Return info about the newest version on GitHub."""
    u = cfg["update"]
    r = requests.get(f"{API}/repos/{u['repo']}/commits/{u['branch']}", headers=_headers(cfg), timeout=20)
    if r.status_code == 404:
        raise RuntimeError("Güncelleme sunucusuna erişilemedi. Repo gizliyse Ayarlar'a GitHub token gir.")
    if r.status_code == 401:
        raise RuntimeError("GitHub token geçersiz.")
    r.raise_for_status()
    c = r.json()
    current = config.installed_version().get("sha")
    return {
        "available": c["sha"] != current,
        "latest_sha": c["sha"],
        "current_sha": current,
        "message": c["commit"]["message"].splitlines()[0],
        "date": c["commit"]["committer"]["date"],
    }


def backup_database() -> Path | None:
    """Keep a copy of the database before every update (last 10 are kept)."""
    if not config.DB_PATH.exists():
        return None
    config.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    dest = config.BACKUP_DIR / f"shortsbot-{dt.datetime.now():%Y%m%d-%H%M%S}.db"
    src = sqlite3.connect(str(config.DB_PATH))
    dst = sqlite3.connect(str(dest))
    with dst:
        src.backup(dst)
    src.close()
    dst.close()
    for old in sorted(config.BACKUP_DIR.glob("shortsbot-*.db"))[:-10]:
        old.unlink(missing_ok=True)
    return dest


def download(cfg: dict, sha: str) -> Path:
    """Download and unpack the new version; returns the folder with its files."""
    u = cfg["update"]
    work = Path(tempfile.mkdtemp(prefix="sgs-update-"))
    zpath = work / "update.zip"
    with requests.get(f"{API}/repos/{u['repo']}/zipball/{sha}", headers=_headers(cfg),
                      stream=True, timeout=120) as r:
        r.raise_for_status()
        with zpath.open("wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    with zipfile.ZipFile(zpath) as z:
        z.extractall(work / "src")
    roots = [p for p in (work / "src").iterdir() if p.is_dir()]
    if len(roots) != 1 or not (roots[0] / "app.py").exists():
        raise RuntimeError("İndirilen güncelleme beklenen dosyaları içermiyor.")
    return roots[0]


def launch_helper(cfg: dict, src: Path, info: dict) -> None:
    """Start the helper that waits for this app to close, installs, and restarts it."""
    helper = src.parent.parent / "update_helper.py"
    shutil.copy2(src / "update_helper.py", helper)
    py = config.APP_DIR / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    python = str(py if py.exists() else Path(sys.executable))
    args = [python, "-I", str(helper),
            "--pid", str(os.getpid()), "--src", str(src), "--app", str(config.APP_DIR),
            "--sha", info["latest_sha"], "--date", info["date"],
            "--log", str(config.USER_DIR / "update.log")]
    flags = 0x08000000 if sys.platform == "win32" else 0  # CREATE_NO_WINDOW
    subprocess.Popen(args, creationflags=flags, close_fds=True)
    log.info("Update helper started for %s", info["latest_sha"][:7])
