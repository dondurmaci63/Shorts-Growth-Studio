"""One-click updates from GitHub. User data lives in config.USER_DIR and is never touched."""

from __future__ import annotations

import datetime as dt
import json
import logging
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import requests

from . import __version__, config

log = logging.getLogger("shortsbot")
API = "https://api.github.com"


def _headers(cfg: dict) -> dict:
    h = {"Accept": "application/vnd.github+json", "User-Agent": "SGStudio-updater"}
    token = (cfg.get("update", {}).get("github_token") or "").strip()
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


def releases(cfg: dict) -> list[dict]:
    """Every published version, newest first: tag, name, date, notes, sha.

    GitHub Releases when the repo has them, otherwise versions.json on the branch (exact commit per version).
    """
    u = cfg["update"]
    out = []
    try:
        r = requests.get(f"{API}/repos/{u['repo']}/releases", headers=_headers(cfg), timeout=20,
                         params={"per_page": 50})
        r.raise_for_status()
        for rel in r.json():
            if rel.get("draft"):
                continue
            out.append({"tag": rel["tag_name"], "name": rel.get("name") or rel["tag_name"],
                        "date": (rel.get("published_at") or "")[:10], "notes": (rel.get("body") or "").strip(),
                        "prerelease": bool(rel.get("prerelease")), "url": rel.get("html_url", ""), "sha": ""})
    except requests.RequestException as e:
        log.info("Releases list: %s", e)
    known = {x["tag"] for x in out}
    for v in _versions_file(cfg):
        tag = f"v{v['version']}"
        if tag not in known:
            out.append({"tag": tag, "name": tag, "date": v.get("date", ""), "notes": "", "prerelease": False,
                        "url": f"https://github.com/{u['repo']}/archive/{v['sha']}.zip", "sha": v["sha"]})
    return out


def _versions_file(cfg: dict) -> list[dict]:
    u = cfg["update"]
    try:
        r = requests.get(f"{API}/repos/{u['repo']}/contents/versions.json", params={"ref": u["branch"]},
                         headers={**_headers(cfg), "Accept": "application/vnd.github.raw+json"}, timeout=20)
        r.raise_for_status()
        rows = r.json().get("versions") or []
        return [x for x in rows if re.fullmatch(r"[0-9a-f]{40}", x.get("sha", "")) and x.get("version")]
    except (requests.RequestException, ValueError, AttributeError) as e:
        log.info("versions.json: %s", e)
        return []


def _resolve(cfg: dict, ref: str) -> str:
    """A version name like v1.3.0 -> its commit (when the repo has no git tag for it)."""
    if not re.fullmatch(r"v?\d+\.\d+\.\d+", ref):
        return ref
    want = ref.lstrip("v")
    for v in _versions_file(cfg):
        if v["version"] == want:
            return v["sha"]
    return ref


def releases_page(cfg: dict) -> str:
    """README's version table (every version's ZIP)."""
    u = cfg["update"]
    return f"https://github.com/{u['repo']}/tree/{u['branch']}#t%C3%BCm-s%C3%BCr%C3%BCmler"


def check(cfg: dict, tag: str = "") -> dict:
    """Info about the newest version on GitHub (or about one release tag, e.g. v1.3.0)."""
    u = cfg["update"]
    ref = tag or u.get("pinned_version") or u["branch"]
    if not re.fullmatch(r"[\w.\-/]+", ref):
        raise RuntimeError("Invalid version name.")
    ref = _resolve(cfg, ref)
    r = requests.get(f"{API}/repos/{u['repo']}/commits/{ref}", headers=_headers(cfg), timeout=20)
    if r.status_code == 404:
        raise RuntimeError("Güncelleme sunucusuna erişilemedi. Repo gizliyse Ayarlar'a GitHub token gir.")
    if r.status_code == 401:
        raise RuntimeError("GitHub token geçersiz.")
    r.raise_for_status()
    c = r.json()
    current = config.installed_version().get("sha")
    version, notes = _remote_release(cfg, c["sha"])
    if not current and version == __version__:
        # Fresh install from the ZIP: this is the newest version, remember it.
        current = c["sha"]
        try:
            config.VERSION_PATH.write_text(json.dumps({"sha": current, "version": version,
                                                       "date": c["commit"]["committer"]["date"]}),
                                           encoding="utf-8")
        except OSError:
            pass
    return {
        "version": version,
        "tag": tag or u.get("pinned_version") or "",
        "notes": notes,
        "available": c["sha"] != current,
        "latest_sha": c["sha"],
        "current_sha": current,
        "message": c["commit"]["message"].splitlines()[0],
        "date": c["commit"]["committer"]["date"],
    }


def _remote_release(cfg: dict, sha: str) -> tuple[str, str]:
    """Version number and release notes of the remote version (best effort)."""
    base = f"https://raw.githubusercontent.com/{cfg['update']['repo']}/{sha}"
    version, notes = "", ""
    try:
        r = requests.get(f"{base}/shortsbot/__init__.py", headers=_headers(cfg), timeout=15)
        m = re.search(r'__version__\s*=\s*"([^"]+)"', r.text) if r.ok else None
        version = m.group(1) if m else ""
        r = requests.get(f"{base}/CHANGELOG.md", headers=_headers(cfg), timeout=15)
        if r.ok and "\n## " in r.text:
            section = r.text.split("\n## ")[1]
            notes = "\n".join(section.splitlines()[1:]).strip()
    except requests.RequestException:
        pass
    return version, notes


def backup_database(db_path: Path, channel_id: str = "main", keep: int = 10) -> Path | None:
    """Copy a channel database into the backup folder (the newest `keep` copies are kept)."""
    db_path = Path(db_path)
    if not db_path.exists():
        return None
    config.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    dest = config.BACKUP_DIR / f"{channel_id}-{dt.datetime.now():%Y%m%d-%H%M%S}.db"
    src = sqlite3.connect(str(db_path))
    dst = sqlite3.connect(str(dest))
    with dst:
        src.backup(dst)
    src.close()
    dst.close()
    for old in sorted(config.BACKUP_DIR.glob(f"{channel_id}-*.db"))[:-keep]:
        old.unlink(missing_ok=True)
    return dest


def download(cfg: dict, sha: str) -> Path:
    """Download and unpack the new version; returns the folder with its files."""
    u = cfg["update"]
    if not re.fullmatch(r"[0-9a-f]{40}", sha or ""):
        raise RuntimeError("Invalid update version id.")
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
    # The archive must be exactly the commit we checked (GitHub names the folder after it).
    if len(roots) != 1 or not (roots[0] / "app.py").exists() or not roots[0].name.endswith(sha[:7]):
        shutil.rmtree(work, ignore_errors=True)
        raise RuntimeError("İndirilen güncelleme doğrulanamadı, iptal edildi.")
    # Never install a version that doesn't even compile.
    import py_compile
    for py in roots[0].rglob("*.py"):
        try:
            py_compile.compile(str(py), cfile=str(work / "check.pyc"), doraise=True)
        except py_compile.PyCompileError as e:
            shutil.rmtree(work, ignore_errors=True)
            raise RuntimeError(f"Güncelleme bozuk görünüyor, iptal edildi: {py.name}") from e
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
