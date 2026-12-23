"""Channel health score, comparisons and title/thumbnail A/B tests.

Only public videos are analysed (private and still-scheduled ones are left out).
YouTube's API gives no thumbnail impressions or click-through rate, so the A/B tests compare
views per hour of each variant in its own time window.
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import statistics
import time
from pathlib import Path

from . import brain, figures, quota

log = logging.getLogger("shortsbot")


def _median(vals):
    vals = [v for v in vals if v is not None]
    return statistics.median(vals) if vals else None


# ------------------------------------------------------------------ health
def health(d, ch: dict) -> dict:
    """0-100 score with its parts, so the owner sees what to fix. Parts without data are left out."""
    from . import planner
    o = figures.overview(d, 7)
    rows = brain.performance_table(d, 28)
    now = time.time()
    week = [r for r in rows if r["live_at"] >= now - 7 * 86400]
    parts: dict = {}
    if o["change"] is not None:
        parts["growth"] = max(0, min(100, 50 + o["change"] / 2))
    w = o["watched"]
    if w["enough"]:
        parts["retention"] = max(0, min(100, w["pct"] / 0.8))  # 80 % watched = 100
    planned = max(1, planner.count(ch, d) * 7)
    first = d.one("SELECT MIN(uploaded_at) t FROM videos WHERE status='uploaded'")["t"] or now
    if now - first >= 7 * 86400:
        parts["consistency"] = min(100, 100 * len(week) / planned)
    likes = [r["like_rate_pct"] for r in rows if r.get("like_rate_pct") is not None and (r.get("views") or 0) >= 50]
    if len(likes) >= 3:
        parts["engagement"] = max(0, min(100, _median(likes) * 20))  # 5 % likes = 100
    if o["subs_gain"] is not None:
        parts["subscribers"] = max(0, min(100, 40 + o["subs_gain"] * 3))
    made = d.one("SELECT COUNT(*) AS n FROM videos WHERE created_at > ?", (now - 7 * 86400,))["n"]
    bad = d.one("SELECT COUNT(*) AS n FROM videos WHERE created_at > ? AND status IN ('failed','rejected')",
                (now - 7 * 86400,))["n"]
    if made:
        parts["reliability"] = max(0, 100 - bad * 15)
    weights = {"growth": 0.25, "retention": 0.25, "consistency": 0.15, "engagement": 0.15,
               "subscribers": 0.1, "reliability": 0.1}
    known = sum(weights[k] for k in parts)
    # a score needs at least half of the picture; until then the screen says "not enough data yet"
    score = round(sum(parts[k] * weights[k] for k in parts) / known) if known >= 0.5 else None
    return {"score": score, "parts": {k: round(v) for k, v in parts.items()}, "week_views": o["period"],
            "change": o["change"], "videos_week": len(week)}


WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def compare(d, by: str) -> list[dict]:
    """Median views in the first 48 hours per format / kind / source / weekday / look (90 days).
    'enough' is False while a group has fewer than figures.MIN_GROUP videos."""
    extra = {x["youtube_id"]: x for x in d.query("SELECT youtube_id, source, style FROM videos WHERE youtube_id IS NOT NULL")}

    def key(r):
        if by == "weekday":
            return WEEKDAYS[dt.datetime.fromtimestamp(r["live_at"]).weekday()]
        x = extra.get(r["youtube_id"]) or {}
        if by == "look":
            name = (x.get("style") or "").split("/")[0].split(" ")[0]
            return name if name in ("pixel", "vector", "paper") else "stock"
        if by == "source":
            return x.get("source") or "-"
        if by == "style":
            return (x.get("style") or "-").split(" ")[0]
        return str(r.get(by) or "-")
    return [{"group": g["group"], "videos": g["videos"], "views_48h": g["views_48h"], "enough": g["enough"],
             "median_vph": round(g["views_48h"] / 48, 1), "median_pct": round(g["pct"], 1) if g["pct"] else None}
            for g in figures.groups(d, key)]


# ------------------------------------------------------------------ A/B tests
def start_ab(d, video_id: int, youtube_id: str, kind: str, variants: list[str]) -> None:
    variants = [v for v in variants if v]
    if len(variants) < 2 or variants[0] == variants[1]:
        return
    if d.one("SELECT id FROM ab_tests WHERE video_id=? AND kind=?", (video_id, kind)):
        return
    d.execute("INSERT INTO ab_tests(video_id,youtube_id,kind,variants,current,started_at,results) "
              "VALUES(?,?,?,?,0,?,?)", (video_id, youtube_id, kind, json.dumps(variants, ensure_ascii=False),
                                        time.time(), json.dumps({})))


def _views(d, youtube_id: str) -> int:
    s = d.one("SELECT views FROM stats WHERE youtube_id=? ORDER BY taken_at DESC LIMIT 1", (youtube_id,))
    return int((s or {}).get("views") or 0)


def run_ab(cfg: dict, ch: dict, d, yt) -> list[str]:
    """Advance the running tests (called after a stats refresh). Returns log lines."""
    hours = max(6, int(ch.get("ab_hours", 24) or 24))
    limit = cfg["schedule"].get("quota_limit", 10000)
    notes = []
    perf = {r["youtube_id"]: r for r in brain.performance_table(d, 30)}
    rates = [r["views_per_hour"] for r in perf.values() if r["hours_live"] >= hours]
    baseline = _median(rates) if len(rates) >= figures.MIN_GROUP else 0  # too few videos: always test B
    for t in d.query("SELECT * FROM ab_tests WHERE done=0"):
        r = perf.get(t["youtube_id"])
        if not r:  # not public yet (scheduled) or gone
            if time.time() - (t["started_at"] or 0) > 14 * 86400:
                d.execute("UPDATE ab_tests SET done=1 WHERE id=?", (t["id"],))
            continue
        res = json.loads(t["results"] or "{}")
        variants = json.loads(t["variants"])
        views = _views(d, t["youtube_id"])
        now = time.time()
        if t["current"] == 0 and r["hours_live"] >= hours:
            vph_a = views / max(r["hours_live"], 1)
            res["a"] = {"views": views, "hours": round(r["hours_live"], 1), "vph": round(vph_a, 1)}
            if baseline and vph_a >= baseline:  # A already beats the channel: keep it, no test needed
                d.execute("UPDATE ab_tests SET results=?, winner=0, done=1 WHERE id=?", (json.dumps(res), t["id"]))
                notes.append(f"A/B {t['kind']}: '{variants[0][:40]}' already above average, kept")
                continue
            if not quota.can_spend(50, limit):
                continue
            try:
                _apply(cfg, ch, d, yt, t, variants[1])
            except Exception as e:
                log.info("A/B switch failed: %s", e)
                d.execute("UPDATE ab_tests SET done=1, results=? WHERE id=?", (json.dumps(res), t["id"]))
                continue
            d.execute("UPDATE ab_tests SET current=1, switched_at=?, results=? WHERE id=?",
                      (now, json.dumps(res), t["id"]))
            notes.append(f"A/B {t['kind']}: switched to B '{variants[1][:40]}'")
        elif t["current"] == 1 and now - (t["switched_at"] or now) >= hours * 3600:
            hb = (now - t["switched_at"]) / 3600
            gained = views - res.get("a", {}).get("views", 0)
            res["b"] = {"views": gained, "hours": round(hb, 1), "vph": round(gained / max(hb, 1), 1)}
            # Later hours always bring fewer views, so B wins already at 70 % of A's speed.
            b_wins = res["b"]["vph"] >= 0.7 * res.get("a", {}).get("vph", 0)
            if not b_wins and quota.can_spend(50, limit):
                try:
                    _apply(cfg, ch, d, yt, t, variants[0])
                except Exception as e:
                    log.info("A/B revert failed: %s", e)
            d.execute("UPDATE ab_tests SET results=?, winner=?, done=1 WHERE id=?",
                      (json.dumps(res), 1 if b_wins else 0, t["id"]))
            notes.append(f"A/B {t['kind']}: winner {'B' if b_wins else 'A'}")
    return notes


def _apply(cfg: dict, ch: dict, d, yt, test: dict, value: str) -> None:
    if test["kind"] == "title":
        yt.update_video(test["youtube_id"], title=value)
        d.execute("UPDATE videos SET title=? WHERE id=?", (value, test["video_id"]))
    elif test["kind"] == "thumbnail":
        yt.set_thumbnail(test["youtube_id"], Path(value))
    quota.spend(units=50)


def ab_summary(d) -> dict:
    rows = d.query("SELECT kind, winner FROM ab_tests WHERE done=1 AND winner IS NOT NULL")
    out = {}
    for r in rows:
        k = out.setdefault(r["kind"], {"tests": 0, "b_won": 0})
        k["tests"] += 1
        k["b_won"] += int(r["winner"] == 1)
    return out
