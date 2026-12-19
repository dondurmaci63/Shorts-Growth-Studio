"""Checks stock-footage search terms before rendering, so off-topic clips don't slip in.

For every term we look at what the stock site would return (Pixabay tags or the Pexels
video page names). A term whose results don't match it (e.g. "invisible superpower"
returning cozy coffee clips) is replaced by a backup term. Results are cached for a week.
Network problems never block a video: then the terms are used as they are.
"""
from __future__ import annotations

import json
import logging
import re
import threading
import time

import requests

from . import config

log = logging.getLogger("shortsbot")
_lock = threading.Lock()
CACHE_DAYS = 7
_STOP = {"the", "and", "with", "for", "from", "into", "over", "under", "close", "closeup", "shot",
         "view", "video", "footage", "slow", "motion", "person", "people", "hand", "hands", "man",
         "woman", "using", "use", "day", "night", "new", "old", "big", "small", "very"}


def _path():
    return config.USER_DIR / "stock_cache.json"


def _load() -> dict:
    try:
        return json.loads(_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save(data: dict) -> None:
    try:
        cut = time.time() - CACHE_DAYS * 86400
        data = {k: v for k, v in data.items() if v.get("t", 0) > cut}
        _path().write_text(json.dumps(data), encoding="utf-8")
    except OSError:
        pass


def _tokens(text: str) -> set[str]:
    words = re.findall(r"[a-zà-ÿ0-9]+", (text or "").lower())
    return {w[:5] for w in words if len(w) >= 3 and w not in _STOP}


def relevance(term: str, labels: list[str]) -> float:
    """Share of results whose labels share a word (stem) with the term."""
    want = _tokens(term)
    if not want or not labels:
        return 0.0
    hits = sum(1 for lab in labels if want & _tokens(lab))
    return hits / len(labels)


def _labels(source: str, key: str, term: str) -> list[str] | None:
    """Labels of the top results, or None when the check isn't possible."""
    try:
        if source == "pixabay":
            r = requests.get("https://pixabay.com/api/videos/", timeout=15,
                             params={"key": key, "q": term[:100], "per_page": 10, "safesearch": "true"})
            if r.status_code != 200:
                return None
            return [h.get("tags", "") for h in r.json().get("hits", [])]
        if source == "pexels":
            r = requests.get("https://api.pexels.com/videos/search", timeout=15,
                             headers={"Authorization": key},
                             params={"query": term[:100], "per_page": 10, "orientation": "portrait"})
            if r.status_code != 200:
                return None
            # The page link carries the clip's description: /video/a-man-using-a-phone-123/
            return [re.sub(r"[-/\d]+", " ", (v.get("url") or "").split("/video/")[-1])
                    for v in r.json().get("videos", [])]
    except (requests.RequestException, ValueError):
        return None
    return None


def term_ok(cfg: dict, term: str, threshold: float = 0.4) -> bool | None:
    """True/False, or None if it couldn't be checked."""
    st = cfg.get("stock", {})
    source = st.get("source", "pixabay")
    key = (st.get(f"{source}_api_key") or "").strip()
    if source not in ("pixabay", "pexels") or not key:
        return None
    ck = f"{source}|{term.lower().strip()}"
    with _lock:
        cached = _load().get(ck)
    if cached:
        return cached["ok"]
    labels = _labels(source, key, term)
    if labels is None:
        return None
    ok = len(labels) >= 3 and relevance(term, labels) >= threshold
    with _lock:
        data = _load()
        data[ck] = {"ok": ok, "t": time.time()}
        _save(data)
    return ok


def check_terms(cfg: dict, terms: list[str], backups: list[str] | None = None,
                minimum: int = 4) -> tuple[list[str], list[str]]:
    """Keep the terms in order, swap off-topic ones for backups. Returns (terms, dropped)."""
    backups = [b for b in (backups or []) if b and b.lower() not in {t.lower() for t in terms}]
    out, dropped = [], []
    for term in terms:
        verdict = term_ok(cfg, term)
        if verdict is None or verdict:
            out.append(term)
            continue
        dropped.append(term)
        while backups:
            b = backups.pop(0)
            if term_ok(cfg, b) is not False:
                out.append(b)
                break
    while len(out) < minimum and backups:  # keep enough clips for the whole narration
        b = backups.pop(0)
        if term_ok(cfg, b) is not False:
            out.append(b)
    if dropped:
        log.info("Off-topic stock terms replaced: %s", ", ".join(dropped))
    return (out or terms), dropped
