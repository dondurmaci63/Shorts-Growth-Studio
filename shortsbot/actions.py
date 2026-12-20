"""Owner actions shared by the window and the web panel: queue, calendar, approve, cancel, delay, priority."""

from __future__ import annotations

import datetime as dt
import json
import time

from . import config, db

DONE_STATES = ("uploaded", "cancelled")


def _parse(iso: str | None) -> dt.datetime | None:
    if not iso:
        return None
    try:
        return dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return None


def countdown(seconds: float) -> str:
    """'2 g 3 sa' style short countdown (language-neutral numbers)."""
    if seconds <= 0:
        return "0"
    m = int(seconds // 60)
    dd, rem = divmod(m, 1440)
    h, mm = divmod(rem, 60)
    if dd:
        return f"{dd}d {h}h"
    if h:
        return f"{h}h {mm:02d}m"
    return f"{mm}m"


def publish_times(ch: dict, iso: str) -> dict:
    """A planned YouTube time in this PC's clock and the audience's time zone, plus the countdown."""
    when = _parse(iso)
    if not when:
        return {}
    z = config.zone(ch.get("timezone"))
    local = when.astimezone()
    aud = when.astimezone(z) if z else local
    return {"local": local.strftime("%d.%m %H:%M"), "audience": aud.strftime("%d.%m %H:%M"),
            "zone": ch.get("timezone") or "", "in": countdown(when.timestamp() - time.time()),
            "ts": when.timestamp()}


def video_groups(ch: dict, d) -> dict[str, list[dict]]:
    """Videos split for the Videos tab: public / scheduled / private / waiting (review) / other."""
    out = {"public": [], "scheduled": [], "private": [], "review": [], "other": []}
    for v in d.query("SELECT * FROM videos ORDER BY id DESC LIMIT 400"):
        if v["status"] == "uploaded":
            state = v.get("yt_state") or "public"
            if state == "scheduled":
                v["times"] = publish_times(ch, v.get("yt_publish_at") or v.get("publish_at") or "")
                if v["times"] and v["times"]["ts"] < time.time():  # time has passed: public now
                    state = "public"
            key = state if state in ("public", "scheduled") else "private"
            out[key].append(v)
        elif v["status"] == "review":
            out["review"].append(v)
        else:
            out["other"].append(v)
    out["scheduled"].sort(key=lambda v: (v.get("times") or {}).get("ts", 0))
    return out


def calendar(engine, ch: dict, days: int = 7) -> list[dict]:
    """Upcoming items: planned slots, scheduled videos, waiting videos, other-platform posts, long video day."""
    d = db.for_channel(ch["id"])
    now = config.channel_now(ch)
    items = []
    done = d.kv_get("slots_done") or {}
    skipped = set(d.kv_get("slots_skipped") or [])
    delays = d.kv_get("slots_delay") or {}
    for k in range(days):
        day = now + dt.timedelta(days=k)
        for st in ch.get("upload_times") or []:
            h, m = (int(x) for x in st.split(":"))
            slot = day.replace(hour=h, minute=m, second=0, microsecond=0)
            key = f"{slot:%Y-%m-%d} {st}"
            if slot < now - dt.timedelta(hours=3) or key in done:
                continue
            slot += dt.timedelta(minutes=int(delays.get(key) or 0))
            z = config.zone(ch.get("timezone"))
            ts = slot.replace(tzinfo=z).timestamp() if z else time.mktime(slot.timetuple())
            items.append({"kind": "slot", "key": key, "when": slot.strftime("%d.%m %H:%M"),
                          "local": dt.datetime.fromtimestamp(ts).strftime("%d.%m %H:%M"),
                          "in": countdown(ts - time.time()), "sort": ts,
                          "state": "skipped" if key in skipped else ("delayed" if delays.get(key) else "planned"),
                          "title": ""})
    for v in video_groups(ch, d)["scheduled"]:
        t = v.get("times") or {}
        items.append({"kind": "scheduled", "id": v["id"], "when": t.get("audience", ""), "local": t.get("local", ""),
                      "in": t.get("in", ""), "sort": t.get("ts", 0), "state": "scheduled", "title": v["title"]})
    for v in d.query("SELECT id, title, created_at, priority FROM videos WHERE status IN ('review','ready','waiting') "
                     "ORDER BY priority DESC, id"):
        items.append({"kind": "waiting", "id": v["id"], "when": "", "sort": v["created_at"], "state": "review",
                      "title": v["title"], "priority": v["priority"] or 0})
    for p in d.query("SELECT p.*, v.title FROM publications p JOIN videos v ON v.id=p.video_id "
                     "WHERE p.status NOT IN ('live','cancelled') ORDER BY p.due_at LIMIT 50"):
        items.append({"kind": p["platform"], "id": p["id"], "local": dt.datetime.fromtimestamp(p["due_at"] or 0)
                      .strftime("%d.%m %H:%M"), "when": "", "in": countdown((p["due_at"] or 0) - time.time()), "sort": p["due_at"] or 0, "state": p["status"],
                      "title": p["title"], "detail": p["detail"] or ""})
    if engine is not None:
        for cid, name in engine.queued():
            if cid == ch["id"]:
                items.append({"kind": "job", "key": name, "when": "", "sort": 0, "state": "queued", "title": name})
    return sorted(items, key=lambda x: x["sort"])


# ------------------------------------------------------------------ actions
def approve(engine, ch: dict, vid: int) -> None:
    engine.submit(ch["id"], f"approve:{vid}")


def reject(ch: dict, vid: int) -> None:
    d = db.for_channel(ch["id"])
    d.execute("UPDATE videos SET status='rejected' WHERE id=? AND status IN ('review','ready','waiting')", (vid,))


def retry(engine, ch: dict, vid: int) -> bool:
    """A failed / cancelled / rejected video is made again from its saved plan (no new AI plan)."""
    d = db.for_channel(ch["id"])
    v = d.one("SELECT status, plan_json FROM videos WHERE id=?", (vid,))
    if not v or v["status"] not in ("failed", "cancelled", "rejected", "interrupted"):
        return False
    if v["plan_json"]:
        d.execute("UPDATE videos SET status='interrupted', created_at=?, error=NULL WHERE id=?", (time.time(), vid))
        engine.submit(ch["id"], "produce")
    else:
        engine.submit(ch["id"], f"rerender:{vid}")
    return True


def cancel(engine, ch: dict, vid: int) -> str:
    """Stop a video: waiting ones are cancelled, a scheduled YouTube video goes back to private."""
    d = db.for_channel(ch["id"])
    v = d.one("SELECT * FROM videos WHERE id=?", (vid,))
    if not v:
        return "missing"
    if v["status"] == "uploaded" and (v.get("yt_state") == "scheduled") and v.get("youtube_id"):
        engine._yt(ch).update_video(v["youtube_id"], privacy="private")
        d.execute("UPDATE videos SET yt_state='private', yt_publish_at=NULL WHERE id=?", (vid,))
        d.execute("UPDATE publications SET status='cancelled' WHERE video_id=? AND status='queued'", (vid,))
        return "private"
    if v["status"] in ("review", "ready", "waiting", "interrupted"):
        d.execute("UPDATE videos SET status='cancelled' WHERE id=?", (vid,))
        d.execute("UPDATE publications SET status='cancelled' WHERE video_id=? AND status='queued'", (vid,))
        return "cancelled"
    return "not_possible"


def delay(engine, ch: dict, vid: int, minutes: int) -> str:
    """Move a scheduled video's YouTube time (or a waiting video's planned time) by minutes."""
    d = db.for_channel(ch["id"])
    v = d.one("SELECT * FROM videos WHERE id=?", (vid,))
    if not v:
        return "missing"
    base = _parse(v.get("yt_publish_at") or v.get("publish_at")) or dt.datetime.now(dt.timezone.utc)
    new = max(base, dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=20)) + dt.timedelta(minutes=minutes)
    iso = new.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if v["status"] == "uploaded" and v.get("youtube_id") and v.get("yt_state") in ("scheduled", "private"):
        engine._yt(ch).update_video(v["youtube_id"], publish_at=iso)
        d.execute("UPDATE videos SET yt_state='scheduled', yt_publish_at=?, publish_at=? WHERE id=?", (iso, iso, vid))
        shift = minutes * 60
        d.execute("UPDATE publications SET due_at=due_at+? WHERE video_id=? AND status='queued'", (shift, vid))
        return "moved"
    if v["status"] in ("review", "ready", "waiting"):
        d.execute("UPDATE videos SET publish_at=? WHERE id=?", (iso, vid))
        return "planned"
    return "not_possible"


def set_priority(ch: dict, vid: int, priority: int) -> None:
    db.for_channel(ch["id"]).execute("UPDATE videos SET priority=? WHERE id=?", (int(priority), vid))


def skip_slot(ch: dict, key: str, skip: bool = True) -> None:
    d = db.for_channel(ch["id"])
    cur = set(d.kv_get("slots_skipped") or [])
    cur = cur | {key} if skip else cur - {key}
    today = config.channel_now(ch).strftime("%Y-%m-%d")
    d.kv_set("slots_skipped", sorted(k for k in cur if k[:10] >= today))


def delay_slot(ch: dict, key: str, minutes: int) -> None:
    d = db.for_channel(ch["id"])
    cur = d.kv_get("slots_delay") or {}
    if minutes:
        cur[key] = int(cur.get(key, 0)) + int(minutes)
    else:
        cur.pop(key, None)
    today = config.channel_now(ch).strftime("%Y-%m-%d")
    d.kv_set("slots_delay", {k: v for k, v in cur.items() if k[:10] >= today})


def save_edit(ch: dict, vid: int, edits: dict) -> None:
    """Owner's changes for a re-render (script, title, description, voice, music, length, clips)."""
    db.for_channel(ch["id"]).kv_set(f"edit_{vid}", {k: v for k, v in edits.items() if v not in (None, "")})


def approve_reply(engine, ch: dict, comment_id: str, text: str) -> bool:
    from . import comments
    d = db.for_channel(ch["id"])
    return comments.send_reply(engine.cfg, d, engine._yt(ch), comment_id, text.strip()[:500])


def reject_reply(ch: dict, comment_id: str) -> None:
    from . import comments
    comments.reject(db.for_channel(ch["id"]), comment_id)


def add_faq(ch: dict, q: str, a: str) -> None:
    db.for_channel(ch["id"]).execute("INSERT INTO faq(question,answer) VALUES(?,?)", (q.strip()[:300], a.strip()[:500]))


def idea_to_topic(ch: dict, idea_id: int) -> None:
    d = db.for_channel(ch["id"])
    r = d.one("SELECT text FROM ideas WHERE id=?", (idea_id,))
    if r:
        d.execute("INSERT INTO topics_queue(topic,source,added_at) VALUES(?,?,?)", (r["text"], "comment", time.time()))
        d.execute("UPDATE ideas SET used=1 WHERE id=?", (idea_id,))


def snapshot(engine, ch: dict) -> dict:
    """Everything the web panel's home page shows, in one JSON-friendly dict."""
    from . import analytics, quota
    d = db.for_channel(ch["id"])
    groups = video_groups(ch, d)
    slim = lambda v: {k: v.get(k) for k in ("id", "title", "status", "yt_state", "youtube_id", "kind", "times",  # noqa: E731
                                              "created_at", "error", "qc", "policy", "priority")}
    return {
        "channel": {"id": ch["id"], "name": ch["name"], "timezone": ch.get("timezone")},
        "status": engine.status if engine else "", "progress": engine.progress if engine else 0,
        "busy": bool(engine and engine.busy),
        "health": analytics.health(d, ch),
        "quota": quota.used(),
        "videos": {k: [slim(v) for v in vs[:60]] for k, vs in groups.items()},
        "calendar": calendar(engine, ch, 7),
        "comments": d.query("SELECT comment_id, author, text, category, draft, draft_status, moderation FROM comments "
                            "WHERE draft_status='pending' OR moderation IS NOT NULL ORDER BY fetched_at DESC LIMIT 60"),
        "ideas": d.query("SELECT id, text, votes FROM ideas WHERE used=0 ORDER BY votes DESC, id DESC LIMIT 20"),
        "compare": {k: analytics.compare(d, k) for k in ("format", "kind", "source", "weekday")},
        "competitors": analytics.competitors(d),
        "publications": d.query("SELECT p.id, p.platform, p.status, p.detail, p.due_at, v.title FROM publications p "
                                "JOIN videos v ON v.id=p.video_id ORDER BY p.id DESC LIMIT 40"),
        "news": d.query("SELECT title, source, trust, published_at FROM news ORDER BY published_at DESC LIMIT 20"),
    }


def as_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, default=str)
