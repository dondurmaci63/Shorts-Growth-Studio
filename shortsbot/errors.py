"""Collects errors automatically so they can be sent to the developer in one click.

Errors are grouped by a signature (same place + same type = one entry with a counter),
kept in USER_DIR/errors.json, cleaned of keys and personal paths, and pruned when the
app updates to a new version (fixed errors don't pile up).
"""
from __future__ import annotations

import hashlib
import json
import logging
import platform
import re
import sys
import threading
import time
import traceback
import urllib.parse
from pathlib import Path

from . import __version__, config

log = logging.getLogger("shortsbot")
MAX_ENTRIES = 50
GITHUB_API = "https://api.github.com"
_lock = threading.Lock()

_SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),                 # Google / Gemini keys
    re.compile(r"sk-[A-Za-z0-9_\-]{16,}"),                  # OpenAI style keys
    re.compile(r"sk-ant-[A-Za-z0-9_\-]{16,}"),              # Anthropic keys
    re.compile(r"gsk_[A-Za-z0-9]{16,}"),                    # Groq keys
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),              # GitHub tokens
    re.compile(r"ya29\.[0-9A-Za-z_\-]+"),                   # Google OAuth tokens
    re.compile(r"1//[0-9A-Za-z_\-]{20,}"),                  # Google refresh tokens
    re.compile(r"(?i)(key|token|secret|password|authorization)([\"']?\s*[:=]\s*[\"']?)[^\s\"',&]{8,}"),
    re.compile(r"\b[0-9a-f]{32,}\b"),                       # long hex keys (e.g. Pixabay)
    re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),                 # e-mail addresses
]


def sanitize(text: str) -> str:
    """Remove API keys, tokens, e-mails and the user's home path from text."""
    if not text:
        return ""
    for pat in _SECRET_PATTERNS:
        if pat.groups >= 2:
            text = pat.sub(lambda m: f"{m.group(1)}{m.group(2)}***", text)
        else:
            text = pat.sub("***", text)
    home = str(Path.home())
    if home and len(home) > 3:
        text = text.replace(home, "~").replace(home.replace("\\", "/"), "~")
    return text


def _path() -> Path:
    return config.USER_DIR / "errors.json"


def _load() -> dict:
    try:
        data = json.loads(_path().read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("entries"), list):
            return data
    except Exception:
        pass
    return {"version": __version__, "entries": []}


def _save(data: dict) -> None:
    """Never raises: a file locked by an antivirus or a second copy must not stop the app."""
    try:
        config.atomic_write(_path(), json.dumps(data, ensure_ascii=False, indent=1))
    except Exception as e:  # noqa: BLE001
        log.warning("errors.json could not be written: %s", type(e).__name__)


def _signature(where: str, exc_type: str, tb_text: str) -> str:
    # The last frame of our own code + exception type identifies "the same bug".
    frames = re.findall(r'File "([^"]+)", line (\d+), in (\S+)', tb_text or "")
    own = [f for f in frames if "shortsbot" in f[0]] or frames
    last = own[-1] if own else ("", "", "")
    raw = f"{where}|{exc_type}|{Path(last[0]).name}:{last[2]}"
    return hashlib.sha1(raw.encode()).hexdigest()[:10]


def record(where: str, exc: BaseException | str, tb_text: str | None = None) -> None:
    """Remember an error. Never raises."""
    try:
        if isinstance(exc, BaseException):
            exc_type = type(exc).__name__
            message = str(exc)
            if tb_text is None:
                tb_text = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        else:
            exc_type, message = "Error", str(exc)
        tb_text = sanitize(tb_text or "")[-4000:]
        message = sanitize(message)[:500]
        sig = _signature(where, exc_type, tb_text)
        with _lock:
            data = _load()
            if data.get("version") != __version__:
                data = {"version": __version__, "entries": []}
            for e in data["entries"]:
                if e["sig"] == sig:
                    e["count"] += 1
                    e["last"] = time.time()
                    e["message"] = message
                    e["reported"] = False if e["count"] in (5, 25, 100) else e["reported"]
                    break
            else:
                data["entries"].append({
                    "sig": sig, "where": where, "type": exc_type, "message": message,
                    "traceback": tb_text, "count": 1, "first": time.time(), "last": time.time(),
                    "reported": False})
            data["entries"] = sorted(data["entries"], key=lambda e: e["last"])[-MAX_ENTRIES:]
            _save(data)
    except Exception:
        pass


def entries() -> list[dict]:
    data = _load()
    return data["entries"] if data.get("version") == __version__ else []


def pending() -> list[dict]:
    return [e for e in entries() if not e.get("reported")]


def mark_reported(sigs: list[str] | None = None) -> None:
    with _lock:
        data = _load()
        for e in data["entries"]:
            if sigs is None or e["sig"] in sigs:
                e["reported"] = True
        _save(data)


def clear() -> None:
    with _lock:
        _save({"version": __version__, "entries": []})


def prune_on_update() -> int:
    """After an update, errors from the old version are considered handled: drop them."""
    with _lock:
        data = _load()
        if data.get("version") == __version__:
            return 0
        n = len(data.get("entries", []))
        _save({"version": __version__, "entries": []})
        return n


def environment() -> str:
    return (f"- App: v{__version__}\n- Windows/OS: {platform.platform()}\n"
            f"- Python: {sys.version.split()[0]}")


def issue_body(description: str, log_tail: str = "", include: list[dict] | None = None,
               limit: int = 60000) -> str:
    parts = [description.strip() or "-", "", "### Environment", environment()]
    for e in include or []:
        when = time.strftime("%Y-%m-%d %H:%M", time.localtime(e["last"]))
        parts += ["", f"### [{e['sig']}] {e['where']}: {e['type']} ×{e['count']} (last {when})",
                  e["message"], "```", e["traceback"][-1200:], "```"]
    if log_tail:
        parts += ["", "### Log", "```", sanitize(log_tail)[-2500:], "```"]
    if include:
        # Hidden markers let the next report find this issue instead of opening a duplicate.
        parts += ["", " ".join(f"<!-- sgs-sig:{e['sig']} -->" for e in include)]
    body = "\n".join(parts)
    return body if len(body) <= limit else body[:limit] + "\n…"


def issue_url(repo: str, title: str, description: str, log_tail: str = "",
              include: list[dict] | None = None) -> str:
    """Build a prefilled 'new issue' link (GitHub limits URLs, so the body is trimmed)."""
    body = issue_body(description, log_tail, include)
    labels = "bug,auto-report" if include else "bug"
    while True:
        url = (f"https://github.com/{repo}/issues/new?"
               + urllib.parse.urlencode({"title": f"[v{__version__}] " + sanitize(title)[:110], "body": body, "labels": labels}))
        if len(url) <= 7800 or len(body) < 500:
            return url
        body = body[: int(len(body) * 0.8)] + "\n…"


class SubmitError(Exception):
    pass


def submit(repo: str, token: str, title: str, description: str, log_tail: str = "",
           include: list[dict] | None = None) -> str:
    """Send the report straight to GitHub Issues (no browser). Returns the issue link.

    If an open issue already carries one of these error signatures, a comment is added
    to it instead of opening a duplicate.
    """
    import requests

    api = f"{GITHUB_API}/repos/{repo}"
    h = {"Accept": "application/vnd.github+json", "Authorization": f"Bearer {token.strip()}",
         "User-Agent": "ShortsGrowthStudio-reporter", "X-GitHub-Api-Version": "2022-11-28"}
    body = issue_body(description, log_tail, include)
    try:
        if include:
            r = requests.get(f"{api}/issues", headers=h, timeout=20,
                             params={"state": "open", "labels": "auto-report", "per_page": 50})
            if r.status_code == 200:
                sigs = [f"sgs-sig:{e['sig']}" for e in include]
                for issue in r.json():
                    if "pull_request" not in issue and any(x in (issue.get("body") or "") for x in sigs):
                        c = requests.post(f"{api}/issues/{issue['number']}/comments", headers=h,
                                          json={"body": f"**[v{__version__}] {sanitize(title)[:120]}** (again)\n\n{body}"},
                                          timeout=20)
                        if c.status_code in (200, 201):
                            return issue["html_url"]
                        break
        payload = {"title": f"[v{__version__}] " + sanitize(title)[:110], "body": body,
                   "labels": ["bug", "auto-report"] if include else ["bug"]}
        r = requests.post(f"{api}/issues", headers=h, json=payload, timeout=20)
        if r.status_code == 422:          # labels not allowed for this token: send without them
            payload.pop("labels")
            r = requests.post(f"{api}/issues", headers=h, json=payload, timeout=20)
    except requests.RequestException as e:
        raise SubmitError(f"network: {type(e).__name__}") from e
    if r.status_code in (200, 201):
        return r.json().get("html_url", "")
    if r.status_code in (401, 403, 404):
        raise SubmitError(f"token ({r.status_code})")
    raise SubmitError(f"GitHub {r.status_code}")


def install_hooks() -> None:
    """Catch crashes in the main thread and in background threads."""
    old_hook = sys.excepthook

    def hook(t, v, tb):
        record("crash", v, "".join(traceback.format_exception(t, v, tb)))
        old_hook(t, v, tb)

    sys.excepthook = hook

    def thread_hook(args):
        if args.exc_type is SystemExit:
            return
        record(f"thread:{getattr(args.thread, 'name', '?')}", args.exc_value,
               "".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback)))

    threading.excepthook = thread_hook
