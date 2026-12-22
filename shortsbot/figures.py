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


def snapshots(d) -> dict[str, list[tuple[float, int]]]:
    """youtube_id -> [(time, views)], beginning with 0 views at the moment the video went public."""
    from . import brain
    out: dict[str, list] = {}
    for v in d.query("SELECT youtube_id, uploaded_at, yt_publish_at FROM videos v WHERE youtube_id IS NOT NULL AND "
                     + brain.PUBLIC_SQL):
        start = brain._ts(v["yt_publish_at"]) or v["uploaded_at"]
        if start:
            out[v["youtube_id"]] = [(start, 0)]
    for r in d.query("SELECT youtube_id, taken_at, views FROM stats WHERE views IS NOT NULL ORDER BY taken_at"):
        pts = out.get(r["youtube_id"])
        if pts and r["taken_at"] > pts[-1][0]:
            pts.append((r["taken_at"], max(r["views"], pts[-1][1])))  # YouTube sometimes corrects a count down
    return {k: v for k, v in out.items() if len(v) > 1}


def total_views(d, snaps: dict | None = None) -> int:
    """All views: the sum of the videos, or the channel's own counter when that is ahead (other videos)."""
    snaps = snapshots(d) if snaps is None else snaps
    info = d.kv_get("channel") or {}
    return max(sum(p[-1][1] for p in snaps.values()), int(info.get("views") or 0))


def _gain(pts: list[tuple[float, int]], a: float, b: float) -> float:
    """Views gained between two moments (straight line between measurements)."""
    return max(0.0, _at(pts, b) - _at(pts, a))


def _at(pts: list[tuple[float, int]], t: float) -> float:
    if t <= pts[0][0]:
        return 0.0
    if t >= pts[-1][0]:
        return float(pts[-1][1])
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t0 <= t <= t1:
            return v0 + (v1 - v0) * (t - t0) / max(1.0, t1 - t0)
    return float(pts[-1][1])


def daily(d, days: int, snaps: dict | None = None, now: float | None = None) -> list[dict]:
    """[{'day': '2026-12-20', 'views': 120, 'estimated': False}], oldest first, today last."""
    snaps = snapshots(d) if snaps is None else snaps
    today = _day(now or time.time())
    settled = {k: v for k, v in (d.kv_get("daily_official") or {}).items()}
    out = []
    for i in range(days - 1, -1, -1):
        day = today - dt.timedelta(days=i)
        key = day.isoformat()
        if key in settled and (today - day).days >= SETTLED_DAYS:
            out.append({"day": key, "views": int(settled[key]), "estimated": False})
            continue
        a, b = _midnight(day), _midnight(day + dt.timedelta(days=1))
        out.append({"day": key, "views": round(sum(_gain(p, a, b) for p in snaps.values())), "estimated": True})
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
    snaps = snapshots(d)
    both = daily(d, days * 2, snaps, now)
    cur, prev = both[days:], both[:days]
    total = total_views(d, snaps)
    period = min(total, sum(x["views"] for x in cur))
    before = sum(x["views"] for x in prev)
    first = min((p[0][0] for p in snaps.values()), default=now)
    rows = brain.performance_table(d, days)
    subs = d.kv_get("subs_hist") or {}
    now_subs = (d.kv_get("channel") or {}).get("subscribers")
    start = (_day(now) - dt.timedelta(days=days)).isoformat()
    older = [v for k, v in sorted(subs.items()) if k <= start and v is not None]
    return {
        "total": total, "period": period, "daily": cur,
        # no comparison with a time when the channel had no videos yet
        "change": round(100 * (period - before) / before) if before >= 20 and first < now - days * 1.5 * 86400 else None,
        "videos": len(rows), "per_video": median([r.get("views") for r in rows]),
        "watched": watched(brain.performance_table(d, max(days, 28))),
        "likes": sum(r.get("likes") or 0 for r in rows), "subscribers": now_subs,
        "subs_gain": now_subs - older[-1] if older and now_subs is not None else None,
        "estimated_days": sum(1 for x in cur if x["estimated"]),
        "updated": d.kv_get("last_stats") or 0,
    }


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
