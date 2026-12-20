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


# ------------------------------------------------------------------ 1.4: own clip download
# The app picks and downloads the clips itself, so every video has an exact licence record
# (source, clip id, author, link) and a clip is not reused within a month (originality).
LICENCES = {"pixabay": "Pixabay Content License", "pexels": "Pexels License", "coverr": "Coverr License"}


def clips_dir():
    d = config.USER_DIR / "media" / "clips"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _search(source: str, key: str, term: str, landscape: bool) -> list[dict]:
    """Candidate clips: id, url of a small rendition, page, author, seconds, width, height."""
    out = []
    try:
        if source == "pixabay":
            r = requests.get("https://pixabay.com/api/videos/", timeout=15, params={
                "key": key, "q": term[:100], "per_page": 15, "safesearch": "true"})
            if r.status_code != 200:
                return []
            for h in r.json().get("hits", []):
                vids = h.get("videos") or {}
                # "small" (~960 px) is plenty for 1080x1920 after crop and is a quarter of the download
                pick = next((vids[k] for k in ("small", "medium", "tiny", "large") if (vids.get(k) or {}).get("url")), None)
                if not pick:
                    continue
                out.append({"id": str(h.get("id")), "url": pick["url"], "page": h.get("pageURL", ""),
                            "author": h.get("user", ""), "seconds": int(h.get("duration") or 0),
                            "w": int(pick.get("width") or 0), "h": int(pick.get("height") or 0),
                            "tags": h.get("tags", "")})
        elif source == "pexels":
            r = requests.get("https://api.pexels.com/videos/search", timeout=15, headers={"Authorization": key},
                             params={"query": term[:100], "per_page": 15,
                                     "orientation": "landscape" if landscape else "portrait"})
            if r.status_code != 200:
                return []
            for v in r.json().get("videos", []):
                files = sorted((f for f in v.get("video_files", []) if f.get("link") and f.get("width")),
                               key=lambda f: abs(min(f["width"], f["height"]) - 1080))
                if not files:
                    continue
                f = files[0]
                out.append({"id": str(v.get("id")), "url": f["link"], "page": v.get("url", ""),
                            "author": (v.get("user") or {}).get("name", ""), "seconds": int(v.get("duration") or 0),
                            "w": int(f["width"]), "h": int(f["height"]),
                            "tags": re.sub(r"[-/\d]+", " ", (v.get("url") or "").split("/video/")[-1])})
    except (requests.RequestException, ValueError):
        return []
    return out


def _score(c: dict, term: str, landscape: bool, used: set[str]) -> float:
    if c["id"] in used:
        return -1.0
    s = relevance(term, [c["tags"]]) * 2
    if c["w"] and c["h"]:
        s += 1.0 if (c["w"] > c["h"]) == landscape else 0.0
    s += 0.5 if 4 <= c["seconds"] <= 30 else 0.0
    return s


def fetch_clips(cfg: dict, terms: list[str], landscape: bool = False, used: set[str] | None = None,
                max_mb: int = 60) -> list[dict]:
    """One downloaded clip per term (cached on disk). Returns [{path, term, source, item, url, author, license}].

    Terms that find nothing are skipped; an empty list means "let the video engine search itself".
    """
    st = cfg.get("stock", {})
    source = st.get("source", "pixabay")
    key = (st.get(f"{source}_api_key") or "").strip()
    if source not in ("pixabay", "pexels") or not key:
        return []
    used = set(used or ())
    out = []
    for term in terms:
        cands = sorted(_search(source, key, term, landscape), key=lambda c: -_score(c, term, landscape, used))
        for c in cands[:3]:
            if c["id"] in used:
                continue
            dest = clips_dir() / f"{source}_{c['id']}.mp4"
            if not dest.exists() or dest.stat().st_size < 10_000:
                try:
                    with requests.get(c["url"], stream=True, timeout=60) as r:
                        r.raise_for_status()
                        size, tmp = 0, dest.with_suffix(".part")
                        with tmp.open("wb") as f:
                            for chunk in r.iter_content(1 << 16):
                                size += len(chunk)
                                if size > max_mb * 1024 * 1024:
                                    raise ValueError("clip too big")
                                f.write(chunk)
                        tmp.replace(dest)
                except (requests.RequestException, ValueError, OSError) as e:
                    log.info("clip download skipped (%s): %s", term, type(e).__name__)
                    dest.with_suffix(".part").unlink(missing_ok=True)
                    continue
            used.add(c["id"])
            dest.touch()
            out.append({"path": str(dest), "term": term, "source": source, "item": c["id"], "url": c["page"],
                        "author": c["author"], "license": LICENCES[source]})
            break
    return out


def prune_clips(keep_mb: int = 1500) -> None:
    """Keep the clip cache small: oldest-used files go first."""
    files = sorted(clips_dir().glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
    total = 0
    for p in files:
        total += p.stat().st_size
        if total > keep_mb * 1024 * 1024:
            p.unlink(missing_ok=True)
