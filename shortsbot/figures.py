"""2.0: the one place every number in the app comes from, so two screens can never disagree.

Rules
- Total and period views come from the same source (the views of each video), so a period can never be
  larger than the total.
- Views are booked on the days they really came in: the gain between two measurements is spread over the
  time between them. Days that YouTube Analytics has finished counting use YouTube's own number; the last
  days (Google finishes them after 48-72 hours) are marked as estimated.
- A missing value is missing: it is never counted as zero and never enters a score.
- A comparison only becomes advice when every group has at least MIN_GROUP videos.
"""

from __future__ import annotations

import bisect
import datetime as dt
import statistics
import time

MIN_GROUP = 5        # videos a group (hour, day, format, look) needs before we recommend it
MIN_WATCH = 3        # videos with watch data before the average is shown without a warning
SETTLED_DAYS = 3     # YouTube Analytics finishes a day after 48-72 hours


def _day(ts: float) -> dt.date:
    return dt.date.fromtimestamp(ts)


def _midnight(day: dt.date) -> float:
    return time.mktime(day.timetuple())


def median(vals):
    vals = [v for v in vals if v is not None]
    return statistics.median(vals) if vals else None


def snapshots(d, since: float | None = None) -> dict[str, list[tuple[float, int]]]:
    """youtube_id -> [(time, views)], beginning with 0 views at the moment the video went public.

    `since` folds everything older into one point per video (much less to read for recent periods)."""
    from . import brain
    out: dict[str, list] = {}
    for v in d.query("SELECT youtube_id, uploaded_at, yt_publish_at FROM videos v WHERE youtube_id IS NOT NULL AND "
                     + brain.PUBLIC_SQL):
        start = brain._ts(v["yt_publish_at"]) or v["uploaded_at"]
        if start:
            out[v["youtube_id"]] = [(start, 0)]
    since = since or 0
    # plain tuples: this is by far the largest read of the app
    rows = d.tuples("SELECT youtube_id, MAX(taken_at), MAX(views) FROM stats WHERE views IS NOT NULL AND taken_at < ? "
                    "GROUP BY youtube_id", (since,)) if since else []
    rows += d.tuples("SELECT youtube_id, taken_at, views FROM stats WHERE views IS NOT NULL AND taken_at >= ? "
                     "ORDER BY taken_at", (since,))
    for vid, taken, views in rows:
        pts = out.get(vid)
        if pts and taken > pts[-1][0]:
            last = pts[-1][1]
            pts.append((taken, views if views > last else last))  # YouTube sometimes corrects a count down
    return {k: v for k, v in out.items() if len(v) > 1}


def total_views(d, snaps: dict | None = None) -> int:
    """All views: the sum of the videos, or the channel's own counter when that is ahead (other videos)."""
    snaps = snapshots(d) if snaps is None else snaps
    info = d.kv_get("channel") or {}
    return max(sum(p[-1][1] for p in snaps.values()), int(info.get("views") or 0))


def _at(pts: list[tuple[float, int]], t: float) -> float:
    if t <= pts[0][0]:
        return 0.0
    if t >= pts[-1][0]:
        return float(pts[-1][1])
    i = bisect.bisect_right(pts, (t, float("inf")))
    (t0, v0), (t1, v1) = pts[i - 1], pts[i]
    return v0 + (v1 - v0) * (t - t0) / max(1.0, t1 - t0)


def daily(d, days: int, snaps: dict | None = None, now: float | None = None) -> list[dict]:
    """[{'day': '2026-12-20', 'views': 120, 'estimated': False}], oldest first, today last."""
    snaps = snapshots(d) if snaps is None else snaps
    today = _day(now or time.time())
    settled = {k: v for k, v in (d.kv_get("daily_official") or {}).items()}
    dates = [today - dt.timedelta(days=i) for i in range(days - 1, -1, -1)]
    edges = [_midnight(x) for x in (*dates, today + dt.timedelta(days=1))]
    gained = _per_day(snaps, edges)
    out = []
    for day, views in zip(dates, gained):
        key = day.isoformat()
        if key in settled and (today - day).days >= SETTLED_DAYS:
            out.append({"day": key, "views": int(settled[key]), "estimated": False})
        else:
            out.append({"day": key, "views": round(views), "estimated": True})
    return out


def _per_day(snaps: dict, edges: list[float]) -> list[float]:
    """Views of all videos between neighbouring edges: each gain between two measurements is shared over the
    time between them (one pass over the measurements)."""
    out = [0.0] * (len(edges) - 1)
    first, last, n = edges[0], edges[-1], len(out)
    for pts in snaps.values():
        t0, v0 = pts[0]
        i = 0
        for t1, v1 in pts[1:]:
            if v1 != v0 and t1 > first and t0 < last:
                while i + 1 < n and edges[i + 1] <= t0:
                    i += 1
                if first <= t0 and t1 <= edges[i + 1]:  # the usual case: both measurements on one day
                    out[i] += v1 - v0
                else:
                    rate = (v1 - v0) / max(1.0, t1 - t0)
                    k = i
                    while k < n and edges[k] < t1:
                        end = edges[k + 1]
                        out[k] += rate * ((t1 if t1 < end else end) - (t0 if t0 > edges[k] else edges[k]))
                        k += 1
            t0, v0 = t1, v1
    return out


def views_after(pts: list[tuple[float, int]], hours: float = 48) -> float | None:
    """Views a video had `hours` after it went public: the fair way to compare old and new videos."""
    end = pts[0][0] + hours * 3600
    return _at(pts, end) if pts[-1][0] >= end else None


def watched(rows: list[dict]) -> dict:
    """Average share of the video that people watch, weighted by views. {'pct', 'videos', 'of', 'enough'}"""
    good = [r for r in rows if (r.get("avg_view_pct") or 0) > 0]
    weight = sum(max(1, r.get("views") or 0) for r in good)
    value = sum(r["avg_view_pct"] * max(1, r.get("views") or 0) for r in good) / weight if good else None
    return {"pct": round(value, 1) if value is not None else None, "videos": len(good), "of": len(rows),
            "enough": len(good) >= MIN_WATCH and sum(r.get("views") or 0 for r in good) >= 100}


def overview(d, days: int = 7, now: float | None = None) -> dict:
    """The numbers of the Home and Statistics pages, all from one reading of the data."""
    from . import brain
    now = now or time.time()
    snaps = snapshots(d, now - (2 * days + 2) * 86400)
    both = daily(d, days * 2, snaps, now)
    cur, prev = both[days:], both[:days]
    total = total_views(d, snaps)
    period = min(total, sum(x["views"] for x in cur))
    before = sum(x["views"] for x in prev)
    first = min((p[0][0] for p in snaps.values()), default=now)
    recent = brain.performance_table(d, max(days, 28))
    rows = [r for r in recent if (r["uploaded_at"] or 0) >= now - days * 86400]
    subs = d.kv_get("subs_hist") or {}
    now_subs = (d.kv_get("channel") or {}).get("subscribers")
    start = (_day(now) - dt.timedelta(days=days)).isoformat()
    older = [v for k, v in sorted(subs.items()) if k <= start and v is not None]
    return {
        "total": total, "period": period, "daily": cur,
        # no comparison with a time when the channel had no videos yet
        "change": round(100 * (period - before) / before) if before >= 20 and first < now - days * 1.5 * 86400 else None,
        "videos": len(rows), "per_video": median([r.get("views") for r in rows]),
        "watched": watched(recent), "rows": rows,
        "likes": sum(r.get("likes") or 0 for r in rows), "subscribers": now_subs,
        "subs_gain": now_subs - older[-1] if older and now_subs is not None else None,
        "estimated_days": sum(1 for x in cur if x["estimated"]),
        "updated": d.kv_get("last_stats") or 0,
    }


def channels(cfg: dict, days: int = 7, now: float | None = None) -> list[dict]:
    """One row per channel for the Home and comparison pages. Unknown = None, never 0."""
    from . import brain, community, config, db, planner
    now = now or time.time()
    plan = planner.plan(cfg, now)
    out = []
    for ch in cfg["channels"]:
        d = db.for_channel(ch["id"])
        o = overview(d, days, now)
        info = d.kv_get("channel") or {}
        measured = d.one("SELECT 1 x FROM stats WHERE views IS NOT NULL LIMIT 1") is not None
        since = now - days * 86400
        rows = o["rows"]
        known = [r for r in rows if r.get("views") is not None]
        likes = [r["likes"] for r in known if r.get("likes") is not None]
        comments = [r["comments"] for r in known if r.get("comments") is not None]
        liked = sum(r["views"] for r in known if r.get("likes") is not None)
        best = max(known, key=lambda r: r["views"], default=None)
        counts = d.one("SELECT COUNT(*) total, MAX(COALESCE(uploaded_at,0)) up FROM videos v WHERE youtube_id IS NOT "
                       "NULL AND " + brain.PUBLIC_SQL)
        last = [brain._ts(r["yt_publish_at"]) or r["uploaded_at"] for r in d.query(
            "SELECT uploaded_at, yt_publish_at FROM videos v WHERE youtube_id IS NOT NULL AND " + brain.PUBLIC_SQL
            + " ORDER BY uploaded_at DESC LIMIT 5")]
        nxt = planner.next_for(cfg, ch["id"], plan, now)
        problem = d.kv_get("problem") or {}
        if problem.get("job") == "community" and not community.ENABLED:
            problem = {}
        quality = d.one("SELECT AVG(score) q FROM videos WHERE score IS NOT NULL AND status='uploaded' AND "
                        "uploaded_at >= ?", (since,))["q"]
        out.append({
            "id": ch["id"], "name": ch["name"], "connected": (config.channel_dir(ch["id"]) / "token.json").exists(),
            "autopilot": bool(ch.get("autopilot", True)), "subscribers": o["subscribers"], "subs_gain": o["subs_gain"],
            "total": o["total"] if measured or info.get("views") is not None else None,
            "period": o["period"] if measured else None,
            "change": o["change"] if measured else None,
            "per_video": o["per_video"], "videos_total": counts["total"], "videos_period": len(rows),
            "watched": o["watched"]["pct"], "watched_enough": o["watched"]["enough"],
            "likes": sum(likes) if likes else None, "comments": sum(comments) if comments else None,
            "like_rate": round(100 * sum(likes) / liked, 2) if likes and liked else None,
            "best_video": {"title": best["title"], "views": best["views"], "youtube_id": best["youtube_id"]}
            if best else None,
            "daily": [{"day": x["day"], "views": x["views"]} for x in o["daily"]] if measured else [],
            "next_at": nxt["at"] if nxt else None, "last_at": max((t for t in last if t), default=None),
            "waiting": d.one("SELECT COUNT(*) n FROM videos WHERE status='review'")["n"],
            "problem": problem.get("text", "") if problem.get("until", 0) > now else "",
            "quality": round(quality, 1) if quality is not None else None,
            "updated": d.kv_get("last_stats") or None,
        })
    return out


def groups(d, by, days: int = 90, hours: float = 48) -> list[dict]:
    """Compare groups of videos by their views in the first 48 hours. `by` is a function row -> group name."""
    from . import brain
    snaps = snapshots(d)
    per: dict = {}
    for r in brain.performance_table(d, days):
        first = views_after(snaps.get(r["youtube_id"]) or [(0, 0), (0, 0)], hours) if r["youtube_id"] in snaps else None
        if first is None:
            continue
        per.setdefault(by(r), []).append((first, r.get("avg_view_pct") or None))
    out = [{"group": k, "videos": len(v), "views_48h": round(median([x[0] for x in v])),
            "pct": median([x[1] for x in v]), "enough": len(v) >= MIN_GROUP} for k, v in per.items()]
    return sorted(out, key=lambda x: (-x["enough"], -x["views_48h"]))


def verdict(row: dict, usual: float | None, first48: float | None) -> str:
    """One word per video for the list: 'new' / 'hit' / 'good' / 'normal' / 'low'."""
    if first48 is None or not usual:
        return "new"
    k = first48 / max(usual, 1)
    return "hit" if k >= 2 else "good" if k >= 1.2 else "low" if k < 0.6 else "normal"


def video_rows(d, days: int = 90) -> list[dict]:
    """Every public video with its verdict against the channel's own usual result."""
    from . import brain
    snaps = snapshots(d)
    rows = brain.performance_table(d, days)
    for r in rows:
        pts = snaps.get(r["youtube_id"])
        r["first48"] = views_after(pts) if pts else None
    known = [r["first48"] for r in rows if r["first48"] is not None]
    usual = median(known) if len(known) >= 4 else None
    for r in rows:
        r["verdict"] = verdict(r, usual, r["first48"])
        r["times"] = round(r["first48"] / usual, 1) if usual and r["first48"] is not None else None
    return rows


def explain_retention(curve: list[tuple[float, float]], seconds: float) -> dict:
    """What the second-by-second curve says: [(share of the video 0-1, share of viewers still there)].
    Returns {'start': % left after 3 s, 'drop_at': second of the biggest loss, 'drop': points lost, 'end': %}."""
    if len(curve) < 5 or seconds <= 0:
        return {}
    pts = [(x * seconds, y * 100) for x, y in sorted(curve)]
    at3 = min(pts, key=lambda p: abs(p[0] - 3))[1]
    step = max(1, len(pts) // 20)
    falls = [(pts[i][1] - pts[i + step][1], pts[i][0]) for i in range(len(pts) - step) if pts[i][0] >= 1]
    drop, when = max(falls, default=(0, 0))
    return {"start": min(100, round(at3)), "drop": round(drop), "drop_at": round(when, 1), "end": round(pts[-1][1])}
