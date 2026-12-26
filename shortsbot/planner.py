"""When each channel publishes: one plan for all channels, today and tomorrow, in this PC's own time.

Videos that exist keep their time. The free slots come from the audience's busy hours, staggered so
two channels never publish within 30 minutes and one channel never twice within 2 hours. A slot whose
time has passed without a video is skipped; it is never made up later.
"""

from __future__ import annotations

import datetime as dt
import re
import time

from . import brain, config, db, languages, quota

DAILY_CAP = 24                  # all channels together (shared free AI key and YouTube quota)
SAFE_CAP = 14                   # the day after the free AI key ran out
ANY_GAP = 30 * 60               # between two publishes of any channels
OWN_GAP = 2 * 3600              # between two publishes of one channel
REST = 10 * 60                  # between two productions
LIMIT_HITS = 3                  # this many "AI limit" answers yesterday: one video less today
# Shared services: the same kind of job starts for another channel only after this many seconds.
SPREAD = {"trends": 30 * 60, "analyze": 20 * 60, "stats": 5 * 60, "report": 10 * 60, "upkeep": 10 * 60,
          "backup": 10 * 60, "profile": 10 * 60, "community": 5 * 60}
_TECH = re.compile(r"\btech|technolog|software|gadget|computer|smartphone|\bphone|\bai\b|teknoloji|yazılım", re.I)


def is_tech(ch: dict) -> bool:
    """By name and subject: YouTube's category 28 is "Science & Technology", so biology has it too."""
    return bool(_TECH.search(f"{ch.get('name', '')} {ch.get('niche', '')}"))


def count(ch: dict, d) -> int:
    """Videos per day of one channel. The owner's number wins; otherwise it grows with the channel."""
    chosen = int(ch.get("videos_per_day") or 0)
    if 1 <= chosen <= 5:
        return chosen
    if is_tech(ch):
        return 5
    public = d.one("SELECT COUNT(*) n FROM videos v WHERE youtube_id IS NOT NULL AND " + brain.PUBLIC_SQL)["n"]
    public = max(public, int((d.kv_get("channel") or {}).get("videos") or 0))
    n = 2 if public < 10 else 3 if public < 30 else 5
    return max(1, n - 1) if quota.llm_limits_yesterday() >= LIMIT_HITS else n


def publish_time(row: dict) -> float:
    """When a video went or goes public (its slot); creation time while it has none yet."""
    return (brain._ts(row.get("yt_publish_at")) or brain._ts(row.get("publish_at"))
            or row.get("uploaded_at") or row.get("created_at") or 0.0)


def _videos(ch: dict, d, since: float, now: float) -> list[dict]:
    iso = dt.datetime.fromtimestamp(since, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = d.query(
        "SELECT id, title, topic, status, created_at, uploaded_at, publish_at, yt_publish_at FROM videos "
        "WHERE status IN ('generating','ready','review','uploaded') "
        "AND (created_at >= ? OR uploaded_at >= ? OR publish_at >= ? OR yt_publish_at >= ?)",
        (since, since, iso, iso))
    out = []
    for r in rows:
        at = publish_time(r)
        if r["status"] == "uploaded":
            state = "done" if at <= now else "ready"
        else:
            state = "making" if r["status"] == "generating" else "ready"
        out.append({"channel_id": ch["id"], "name": ch["name"], "at": at, "state": state, "video_id": r["id"],
                    "title": r["title"] or r["topic"] or ""})
    return out


def _worked_hours(d, day: str) -> list[int]:
    """The hours that did best on this channel; read once a day so the plan stays put."""
    saved = d.kv_get("plan_hours") or {}
    if saved.get("day") != day:
        saved = {"day": day, "hours": [h["hour"] for h in brain.best_hours(d)[:3]]}
        d.kv_set("plan_hours", saved)
    return saved["hours"]


def daily_cap() -> int:
    return SAFE_CAP if quota.llm_limits_yesterday() >= LIMIT_HITS else DAILY_CAP


def _capped(counts: dict[str, int]) -> dict[str, int]:
    """Take one from the busiest channel (the last added first) until the day fits under the cap."""
    counts, cap = dict(counts), daily_cap()
    while sum(counts.values()) > cap:
        counts[max(reversed(list(counts)), key=lambda c: counts[c])] -= 1
    return counts


def free(at: float, cid: str, taken: list[tuple[float, str]], step: int = 1) -> float:
    """The first moment from `at` on (with step -1: before it) that keeps both gaps."""
    moved = True
    while moved:
        moved = False
        for other, who in taken:
            gap = OWN_GAP if who == cid else ANY_GAP
            if abs(at - other) < gap:
                at, moved = other + step * gap, True
    return at


def _fit(at: float, cid: str, taken: list[tuple[float, str]], first: float, last: float) -> float | None:
    """The nearest free moment inside [first, last): later if possible, else earlier, so no video is lost at midnight."""
    later = free(at, cid, taken)
    if later < last:
        return later
    earlier = free(at, cid, taken, -1)
    return earlier if earlier >= first else None


def _midnight(day: dt.date) -> float:
    return time.mktime(day.timetuple())


def plan(cfg: dict, now: float | None = None) -> list[dict]:
    """[{channel_id, name, at, state, video_id, title}] for today and tomorrow, sorted by time."""
    now = now or time.time()
    today = dt.date.fromtimestamp(now)
    days = [today, today + dt.timedelta(days=1)]
    start, end = _midnight(today), _midnight(today + dt.timedelta(days=2))
    fixed: list[dict] = []
    active: list[tuple[dict, object]] = []
    for ch in cfg["channels"]:
        d = db.for_channel(ch["id"])
        fixed += _videos(ch, d, start - 86400, now)
        if (ch.get("autopilot", True) and not cfg["schedule"].get("paused")
                and (config.channel_dir(ch["id"]) / "token.json").exists()):
            active.append((ch, d))
    out = [v for v in fixed if start <= v["at"] < end]
    taken = [(v["at"], v["channel_id"]) for v in fixed]
    counts = _capped({ch["id"]: count(ch, d) for ch, d in active})
    for day in days:
        first, last = _midnight(day), _midnight(day + dt.timedelta(days=1))
        # 1. the day's ideal times, staggered independently of what already happened (so they stay put)
        wanted = []
        for i, (ch, d) in enumerate(active):
            n = counts[ch["id"]]
            if n:
                hours = _worked_hours(d, today.isoformat())
                for hhmm in languages.upload_times(ch.get("region_code") or "US", n, hours):
                    h, m = (int(x) for x in hhmm.split(":"))
                    wanted.append((first + h * 3600 + m * 60, i, ch))
        grid: list[tuple[float, str]] = []
        slots: dict[str, list[float]] = {}
        for at, _i, ch in sorted(wanted, key=lambda x: x[:2]):
            at = _fit(at, ch["id"], grid, first, last)
            if at is None:
                continue
            grid.append((at, ch["id"]))
            slots.setdefault(ch["id"], []).append(at)
        # 2. videos that exist use up the nearest slots; passed slots are skipped
        for ch, _d in active:
            cid, open_ = ch["id"], slots.get(ch["id"], [])
            for v in sorted((v for v in fixed if v["channel_id"] == cid and first <= v["at"] < last),
                            key=lambda v: v["at"]):
                if open_:
                    open_.remove(min(open_, key=lambda a: abs(a - v["at"])))
        for at, cid in sorted((a, c) for c, left in slots.items() for a in left):
            if at < now:
                continue
            at = _fit(at, cid, taken, max(first, now), last)
            if at is not None:
                taken.append((at, cid))
                name = next(ch["name"] for ch, _ in active if ch["id"] == cid)
                out.append({"channel_id": cid, "name": name, "at": at, "state": "waiting", "video_id": None,
                            "title": ""})
    return sorted(out, key=lambda x: x["at"])


def next_for(cfg: dict, channel_id: str, entries: list[dict] | None = None, now: float | None = None) -> dict | None:
    """The channel's next publish that is still to come."""
    now = now or time.time()
    for e in entries if entries is not None else plan(cfg, now):
        if e["channel_id"] == channel_id and e["at"] > now:
            return e
    return None
