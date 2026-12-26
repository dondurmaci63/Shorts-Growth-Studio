"""Daily care of each channel: rejected or blocked videos, topic playlists, old files, backup to
this PC and to the owner's Google Drive. Careful with the shared YouTube quota."""

from __future__ import annotations

import logging
import time
from pathlib import Path

from . import brain, drive, languages, quota, stock, storage, topics, updater
from .i18n import t
from .llm import LLM

log = logging.getLogger("shortsbot")
MAX_PLAYLISTS = 8


def _alert(d, key: str, level: str, kind: str, title: str, detail: str = "", link: str = "") -> list[str]:
    """Save an alert once (the same problem is not repeated). Returns [title] when it is new."""
    if d.one("SELECT id FROM alerts WHERE key=?", (key,)):
        return []
    d.execute("INSERT INTO alerts(key,created_at,level,kind,title,detail,link,done) VALUES(?,?,?,?,?,?,?,0)",
              (key, time.time(), level, kind, title[:200], detail[:1000], link))
    d.add_report("alert", title[:200], f"{detail}\n{link}".strip())
    return [title[:200]]


# ------------------------------------------------------------------ health
REJECTED = {"copyright": "hc_copyright", "duplicate": "hc_duplicate", "inappropriate": "hc_inappropriate",
            "legal": "hc_legal", "termsOfUse": "hc_terms", "trademark": "hc_trademark",
            "uploaderAccountSuspended": "hc_suspended", "uploaderAccountClosed": "hc_closed"}


def health_check(d, yt, lang: str) -> list[str]:
    """Look at every video of the last 90 days for problems. Returns the titles of new alerts."""
    rows = d.query("SELECT id, youtube_id, title, yt_state FROM videos WHERE status='uploaded' AND youtube_id IS NOT NULL "
                   "AND uploaded_at > ?", (time.time() - 90 * 86400,))
    if not rows:
        return []
    info = yt.video_health([r["youtube_id"] for r in rows])
    quota.spend(units=(len(rows) + 49) // 50)
    new: list[str] = []
    for r in rows:
        h = info.get(r["youtube_id"])
        url = f"https://studio.youtube.com/video/{r['youtube_id']}/edit"
        title = (r["title"] or "")[:60]
        if h is None:
            new += _alert(d, f"gone:{r['youtube_id']}", "high", "gone", t("al_gone", lang).format(title=title),
                         t("al_gone_d", lang), url)
            continue
        if h["upload"] in ("rejected", "failed", "deleted"):
            reason = t(REJECTED.get(h["rejected"], "hc_other"), lang)
            new += _alert(d, f"rej:{r['youtube_id']}", "high", "rejected",
                         t("al_rejected", lang).format(title=title, reason=reason), t("al_rejected_d", lang), url)
        if h["age"]:
            new += _alert(d, f"age:{r['youtube_id']}", "medium", "age", t("al_age", lang).format(title=title),
                         t("al_age_d", lang), url)
        if h["blocked"]:
            new += _alert(d, f"blk:{r['youtube_id']}", "medium", "region",
                         t("al_blocked", lang).format(title=title, n=len(h["blocked"])),
                         ", ".join(h["blocked"][:30]), url)
        if r["yt_state"] == "public" and h["privacy"] in ("private", "unlisted") and not h["publish_at"]:
            new += _alert(d, f"hid:{r['youtube_id']}", "medium", "hidden", t("al_hidden", lang).format(title=title),
                         t("al_hidden_d", lang), url)
    return new


# ------------------------------------------------------------------ nobody sees the channel
STUCK_VIDEOS, STUCK_VIEWS = 8, 20


def no_views(ch: dict, d, lang: str) -> list[str]:
    """Many public videos and nearly no views at all is not about one video. Told once a month."""
    rows = [r for r in brain.performance_table(d, 30) if r["hours_live"] >= 24 and r["views"] is not None]
    views = sum(r["views"] for r in rows)
    if len(rows) < STUCK_VIDEOS or views >= STUCK_VIEWS:
        return []
    return _alert(d, f"noviews:{time.strftime('%Y-%m')}", "high", "views",
                  t("al_noviews", lang).format(n=len(rows), views=views), t("al_noviews_d", lang),
                  "https://studio.youtube.com")


# ------------------------------------------------------------------ playlists
PL_SCHEMA = {"type": "object", "properties": {"items": {"type": "array", "items": {"type": "object", "properties": {
    "id": {"type": "string"}, "playlist": {"type": "string"}}, "required": ["id", "playlist"],
    "additionalProperties": False}}}, "required": ["items"], "additionalProperties": False}


def organize_playlists(cfg: dict, ch: dict, d, yt, limit_videos: int = 10) -> int:
    """Put public videos that are in no playlist yet into topic playlists. Returns videos added."""
    lim = cfg["schedule"].get("quota_limit", 10000)
    done = set(d.kv_get("pl_done") or [])
    rows = [r for r in d.query("SELECT id, youtube_id, title, format, kind FROM videos WHERE status='uploaded' AND "
                               "youtube_id IS NOT NULL AND COALESCE(yt_state,'public')='public' ORDER BY id DESC LIMIT 60")
            if r["youtube_id"] not in done][:limit_videos]
    if not rows or not quota.can_spend(50 * len(rows) + 2, lim):
        return 0
    mine = {p["title"]: p["id"] for p in yt.playlists()}
    quota.spend(units=1)
    names = list((d.kv_get("pl_map") or {}).keys()) or [x for x in mine][:MAX_PLAYLISTS]
    assign: dict[str, str] = {}
    llm = LLM(cfg)
    if llm.ready():
        try:
            res = llm.json(
                "You organise a YouTube channel's videos into a few clear topic playlists that keep viewers "
                "watching. Playlist names are short (2-5 words), catchy and in the channel's language.",
                f"Channel niche: {ch.get('niche')}\nLanguage: {languages.for_ai(ch)}\n"
                f"Existing playlists: {', '.join(names) or '-'}\nVideos:\n"
                + brain.table([{"id": r["youtube_id"], "title": r["title"]} for r in rows], ["id", "title"], {"title": 90})
                + f"\n\nGive every video one playlist. Prefer existing names; at most {MAX_PLAYLISTS} playlists in total.",
                PL_SCHEMA, max_tokens=1500)
            assign = {it["id"]: it["playlist"].strip()[:60] for it in res.get("items") or [] if it.get("playlist")}
        except Exception as e:  # noqa: BLE001
            log.info("Playlist AI skipped: %s", e)
    pl_map = d.kv_get("pl_map") or {}
    added = 0
    for r in rows:
        name = assign.get(r["youtube_id"]) or (r["format"] or "").strip().title() or None
        if not name:
            continue
        if name not in pl_map and name not in mine and len(pl_map) >= MAX_PLAYLISTS:
            name = next(iter(pl_map))  # keep the number of playlists small
        pid = pl_map.get(name) or mine.get(name)
        try:
            if not pid:
                pid = yt.create_playlist(name, t("pl_desc", ch.get("content_language", "en")).format(
                    name=topics.shown_name(ch)), language=ch.get("content_language", "en"))
                quota.spend(units=50)
            pl_map[name] = pid
            yt.add_to_playlist(pid, r["youtube_id"])
            quota.spend(units=50)
            done.add(r["youtube_id"])
            added += 1
        except Exception as e:  # noqa: BLE001 - try again next time
            log.info("Playlist: %s", e)
            break
    d.kv_set("pl_map", pl_map)
    d.kv_set("pl_done", sorted(done)[-3000:])
    return added


# ------------------------------------------------------------------ files
def cleanup(cfg: dict, d, mpt) -> None:
    """Remove old local video files, very old statistics rows and temporary copies."""
    days = int(cfg["schedule"].get("keep_videos_days", 14) or 0)
    if days:
        for r in d.query("SELECT id, file FROM videos WHERE status='uploaded' AND file IS NOT NULL "
                         "AND file != '' AND uploaded_at < ?", (time.time() - days * 86400,)):
            try:
                Path(r["file"]).unlink(missing_ok=True)
            except OSError:
                continue
            d.execute("UPDATE videos SET file='' WHERE id=?", (r["id"],))
    # keep the newest row of every video: its totals still count
    d.execute("DELETE FROM stats WHERE taken_at < ? AND taken_at < (SELECT MAX(s.taken_at) FROM stats s "
              "WHERE s.youtube_id=stats.youtube_id)", (time.time() - 120 * 86400,))
    try:
        mpt.prune_local(2)
        stock.prune_clips(1500)
    except Exception as e:  # noqa: BLE001
        log.info("cleanup: %s", e)


def backup(cfg: dict, ch: dict, d) -> None:
    """A safety copy of the channel's database (last 7 kept), then Google Drive if it is connected."""
    updater.backup_database(d.path, ch["id"], keep=7)
    if cfg.get("storage", {}).get("enabled", True) and drive.connected():
        res = storage.sync(cfg, ch, d)
        log.info("[%s] Google Drive: %s", ch["name"], res)


def run(cfg: dict, ch: dict, d, yt, mpt, lang: str) -> list[str]:
    """The daily jobs; each one runs even if another fails. Returns new alerts for the owner."""
    new: list[str] = []
    cleanup(cfg, d, mpt)
    if yt is None:
        return new
    new += no_views(ch, d, lang)
    error = None
    if ch.get("health_check", True):
        try:
            new += health_check(d, yt, lang)
        except Exception as e:  # noqa: BLE001
            error = e
    if ch.get("auto_playlists", True) and quota.can_spend(600, cfg["schedule"].get("quota_limit", 10000)):
        try:
            organize_playlists(cfg, ch, d, yt)
        except Exception as e:  # noqa: BLE001
            error = e
    if error:
        raise error
    return new
