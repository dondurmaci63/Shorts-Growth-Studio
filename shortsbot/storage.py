"""Everything to Google Drive (1.5): reports, analyses, statistics, inbox summaries and videos.

Runs every few hours per channel. Each item is sent once (what was sent is remembered in the
channel database), so a slow line or a closed PC only delays it. Failures never stop production.
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import json
import logging
import re
import time
from pathlib import Path

from . import __version__, analytics, brain, drive, errors

log = logging.getLogger("shortsbot")
SUB = {"reports": "Raporlar", "analyses": "Analizler", "stats": "İstatistikler", "videos": "Videolar",
       "inbox": "Gelen kutusu", "brand": "Marka", "errors": "Hatalar"}


def settings(cfg: dict) -> dict:
    return cfg.setdefault("storage", {})


def enabled(cfg: dict) -> bool:
    return bool(settings(cfg).get("enabled", True)) and drive.connected()


def parts(ch: dict, kind: str) -> tuple[str, str]:
    return (ch.get("name") or ch["id"], SUB[kind])


def _slug(text: str) -> str:
    return re.sub(r"[^a-zA-Z0-9ğüşöçıİĞÜŞÖÇ]+", "-", text or "").strip("-")[:50] or "video"


def stats_csv(d) -> str:
    """Every uploaded video with its newest numbers (one row per video)."""
    rows = d.query(
        "SELECT v.id, v.youtube_id, v.title, v.kind, v.format, v.source, v.uploaded_at, v.yt_state, "
        "s.views, s.likes, s.comments, s.avg_view_pct, s.avg_view_duration, s.subs_gained "
        "FROM videos v LEFT JOIN (SELECT s1.* FROM stats s1 JOIN (SELECT youtube_id, MAX(taken_at) t FROM stats "
        "GROUP BY youtube_id) m ON m.youtube_id=s1.youtube_id AND m.t=s1.taken_at) s ON s.youtube_id=v.youtube_id "
        "WHERE v.status='uploaded' ORDER BY v.id")
    out = io.StringIO()
    cols = ["id", "youtube_id", "title", "kind", "format", "source", "uploaded", "state", "views", "likes",
            "comments", "avg_view_pct", "avg_view_seconds", "subs_gained"]
    w = csv.writer(out)
    w.writerow(cols)
    for r in rows:
        up = dt.datetime.fromtimestamp(r["uploaded_at"]).strftime("%Y-%m-%d %H:%M") if r["uploaded_at"] else ""
        w.writerow([r["id"], r["youtube_id"], r["title"], r["kind"] or "short", r["format"], r["source"], up,
                    r["yt_state"], r["views"], r["likes"], r["comments"], r["avg_view_pct"],
                    r["avg_view_duration"], r["subs_gained"]])
    return out.getvalue()


def analysis_json(ch: dict, d) -> str:
    """Today's analysis in one machine-readable file (what the developer reads to improve the app)."""
    data = {"version": __version__, "date": dt.date.today().isoformat(), "channel": d.kv_get("channel") or {},
            "settings": {k: ch.get(k) for k in ("niche", "content_language", "region_code", "style_pack", "fx_level",
                                                 "video_length", "upload_times", "timezone", "tone", "category_id")}}
    for key, fn in (("health", lambda: analytics.health(d, ch)),
                    ("by_format", lambda: analytics.compare(d, "format")),
                    ("by_weekday", lambda: analytics.compare(d, "weekday")),
                    ("best_hours", lambda: brain.best_hours(d, tz=ch.get("timezone"))),
                    ("ab", lambda: analytics.ab_summary(d)),
                    ("ypp", lambda: brain.ypp_progress(d))):
        try:
            data[key] = fn()
        except Exception as e:  # noqa: BLE001 - a missing part is fine
            data[key] = f"unavailable: {type(e).__name__}"
    try:
        from . import account
        data["inbox"] = account.inbox_counts(d)
        data["alerts"] = [a["title"] for a in d.query("SELECT title FROM alerts WHERE done=0 ORDER BY id DESC LIMIT 20")]
    except Exception:  # noqa: BLE001
        pass
    return json.dumps(data, ensure_ascii=False, default=str, indent=1)


def sync(cfg: dict, ch: dict, d, max_videos: int = 3) -> dict:
    """Send what is new. Returns counts per kind."""
    st = settings(cfg)
    done = {"reports": 0, "stats": 0, "analyses": 0, "videos": 0, "errors": 0}
    today = dt.date.today().isoformat()
    # reports (daily, trend, weekly, morning, error ...): each once
    last = int(d.kv_get("drive_report_id") or 0)
    for r in d.query("SELECT * FROM reports WHERE id>? ORDER BY id LIMIT 60", (last,)):
        day = dt.datetime.fromtimestamp(r["created_at"]).strftime("%Y-%m-%d_%H%M")
        kind = "errors" if r["kind"] == "error" else "reports"
        body = f"# {r['title']}\n\n{r['body'] or ''}\n\n---\nSG Studio v{__version__} · {r['kind']}"
        if kind == "errors":
            body = errors.sanitize(body)
        drive.upload(cfg, f"{day}_{r['kind']}_{r['id']}.md", body, parts=parts(ch, kind))
        d.kv_set("drive_report_id", r["id"])
        done[kind] += 1
    # statistics and analysis: one file per day (replaced during the day)
    if st.get("stats", True):
        drive.upload(cfg, "videolar.csv", stats_csv(d), "text/csv", parts=parts(ch, "stats"))
        drive.upload(cfg, f"{today}_analiz.json", analysis_json(ch, d), "application/json", parts=parts(ch, "analyses"))
        done["stats"] += 1
        done["analyses"] += 1
    # videos (+ thumbnail): newest first, a few per run so the line stays free
    if st.get("videos", True):
        sent = set(d.kv_get("drive_videos") or [])
        for v in d.query("SELECT id, title, file, thumb, uploaded_at FROM videos WHERE status='uploaded' AND file != '' "
                         "AND file IS NOT NULL ORDER BY id DESC LIMIT 40"):
            if v["id"] in sent or done["videos"] >= max_videos:
                continue
            p = Path(v["file"])
            if not p.exists():
                continue
            month = dt.datetime.fromtimestamp(v["uploaded_at"] or time.time()).strftime("%Y-%m")
            folder = parts(ch, "videos") + (month,)
            drive.upload_file(cfg, p, folder, name=f"{v['id']}_{_slug(v['title'])}{p.suffix}")
            if v.get("thumb") and Path(v["thumb"]).exists():
                drive.upload_file(cfg, Path(v["thumb"]), folder, name=f"{v['id']}_kapak{Path(v['thumb']).suffix}")
            sent.add(v["id"])
            d.kv_set("drive_videos", sorted(sent)[-2000:])
            done["videos"] += 1
            busy = d.one("SELECT id FROM publications WHERE video_id=? AND status IN ('queued','uploading','processing')",
                         (v["id"],))
            if st.get("delete_local") and not busy:
                p.unlink(missing_ok=True)
                d.execute("UPDATE videos SET file='' WHERE id=?", (v["id"],))
    d.kv_set("drive_sync_at", time.time())
    return done
