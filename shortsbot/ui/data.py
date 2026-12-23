"""What each page shows, read from disk in the background thread. No tkinter in here."""

from __future__ import annotations

import datetime as dt
import functools
import io
import json
import time
from pathlib import Path

from .. import brain, community, config, db, figures, profile
from ..llm import PROVIDERS


def has_ai_key(cfg: dict) -> bool:
    llm = cfg.get("llm", {})
    p = llm.get("provider", "gemini")
    return bool((llm.get("providers", {}).get(p, {}).get("api_key") or "").strip() or PROVIDERS.get(p, {}).get("no_key"))


def needs_setup(cfg: dict) -> bool:
    return not has_ai_key(cfg) and not any((config.channel_dir(c["id"]) / "token.json").exists() for c in cfg["channels"])


def _problem(cfg: dict, ch: dict, row: dict) -> tuple[str, str, int | None]:
    """The one thing that stops this channel: (kind, detail, video id)."""
    if not has_ai_key(cfg):
        return "key", "", None
    if not row.get("connected"):
        return ("connect" if config.find_client_secret().exists() else "secret"), "", None
    stock = cfg.get("stock", {})
    if not (stock.get(f"{stock.get('source', 'pixabay')}_api_key") or "").strip():
        return "stock", "", None
    last = db.for_channel(ch["id"]).one("SELECT id, status, error, created_at FROM videos ORDER BY id DESC LIMIT 1")
    if last and last["status"] == "failed" and time.time() - last["created_at"] < 86400:
        return "failed", (last["error"] or "?")[:160], last["id"]
    if row.get("problem"):
        return "other", row["problem"][:200], None
    return "", "", None


def home(cfg: dict, engine, args: dict) -> dict:
    from .. import planner
    rows = {r["id"]: r for r in figures.channels(cfg, 7)}
    today = dt.date.today()
    plan = [p for p in planner.plan(cfg) if dt.date.fromtimestamp(p["at"]) == today or p["at"] > time.time()]
    for p in plan:  # the planner calls these "ready"; they still need a yes
        if p.get("video_id") and p["state"] == "ready":
            v = db.for_channel(p["channel_id"]).one("SELECT status FROM videos WHERE id=?", (p["video_id"],))
            if v and v["status"] == "review":
                p["state"] = "review"
    queued = engine.queued()
    paused = bool(cfg["schedule"].get("paused"))
    out = []
    for ch in cfg["channels"]:
        cid = ch["id"]
        row = rows.get(cid, {})
        mine = [p for p in plan if p["channel_id"] == cid]
        todays = [p for p in mine if dt.date.fromtimestamp(p["at"]) == today]
        nxt = next((p["at"] for p in mine if p["state"] != "done" and p["at"] >= time.time() - 60), None)
        busy = engine.busy(cid)
        out.append({
            "id": cid, "name": ch["name"], "on": bool(ch.get("autopilot", True)), "paused": paused,
            "busy": busy, "status": engine.status.get(cid, "") if busy else "",
            "progress": engine.progress.get(cid) if busy else None,
            "queued": next((j for c, j in queued if c == cid), None),
            "next_at": nxt, "done": sum(p["state"] == "done" for p in todays), "total": len(todays),
            "waiting": row.get("waiting") or 0, "problem": _problem(cfg, ch, row),
        })
    posts = 0
    for ch in cfg["channels"]:
        store = db.for_channel(ch["id"])
        if not community.kids(ch, store):
            posts += sum(community.needs_owner(ch, store, p) for p in community.waiting(store))
    return {"paused": paused, "channels": out, "posts": posts,
            "plan": [p for p in plan if dt.date.fromtimestamp(p["at"]) == today]}


def compare(cfg: dict, engine, args: dict) -> dict:
    rows = figures.channels(cfg, args.get("days", 7))
    cid = args.get("detail") or (cfg["channels"][0]["id"] if cfg["channels"] else "")
    videos = [{k: r.get(k) for k in ("youtube_id", "title", "live_at", "views", "avg_view_pct", "verdict", "times")}
              for r in figures.video_rows(db.for_channel(cid), 90)[:60]] if cid else []
    return {"rows": rows, "detail": cid, "videos": videos}


# metric key -> how to show it; higher is better for the ones in _BEST
METRICS = ("subscribers", "subs_gain", "total", "period", "change", "per_video", "watched", "likes", "like_rate",
           "comments", "videos_total", "videos_period", "quality", "best_video", "last_at", "next_at", "updated")
_BEST = set(METRICS) - {"best_video", "last_at", "next_at", "updated"}


def compare_table(rows: list[dict]) -> list[tuple[str, list[str]]]:
    """[(metric, one cell per channel)]; the best known value of a row gets a star."""
    from . import texts
    out = []
    for key in METRICS:
        values = [r.get(key) for r in rows]
        cells = []
        for r, v in zip(rows, values):
            if key == "best_video":
                title = (v["title"] or "") if v else ""
                title = title if len(title) <= 12 else title[:11].rstrip() + "…"
                cell = f"{texts.num(v['views'])}: {title}" if v else texts.tx("not_yet")
            elif key in ("last_at", "next_at", "updated"):
                cell = texts.when(v)
            elif key in ("change", "watched", "like_rate"):
                cell = texts.pct(v, sign=key == "change")
            elif key == "subs_gain" and v is not None and v > 0:
                cell = "+" + texts.num(v)
            elif key in ("quality", "per_video"):
                cell = texts.num(None if v is None else round(v))
            else:
                cell = texts.num(v)
            cells.append(cell)
        known = [(v, i) for i, v in enumerate(values) if v is not None] if key in _BEST else []
        winner = None
        if len(known) > 1:
            i = max(known)[1]
            if sum(cells[j] == cells[i] for _v, j in known) == 1:  # a star only where the eye sees a difference
                winner = i
        if key == "watched":
            for i, r in enumerate(rows):
                if values[i] is not None and not r.get("watched_enough"):
                    cells[i] += " " + texts.tx("few_data")
        if winner is not None:
            cells[winner] = "★ " + cells[winner]
        out.append((key, cells))
    return out


def _channels(cfg: dict, only: str) -> list[dict]:
    return [c for c in cfg["channels"] if not only or c["id"] == only]


def _ts(v: dict) -> float:
    return brain._ts(v.get("yt_publish_at")) or v.get("uploaded_at") or v.get("created_at") or 0


def videos(cfg: dict, engine, args: dict) -> dict:
    groups: dict[str, list] = {"review": [], "upcoming": [], "published": [], "failed": []}
    now = time.time()
    for ch in _channels(cfg, args.get("channel", "")):
        for v in db.for_channel(ch["id"]).query(
                "SELECT id, created_at, title, topic, status, error, file, youtube_id, uploaded_at, yt_state, "
                "yt_publish_at, description, check_notes, script FROM videos WHERE status IN "
                "('review','ready','waiting','generating','uploaded','failed','interrupted') ORDER BY id DESC LIMIT 200"):
            state, at = v["status"], v["created_at"]
            if state == "uploaded":
                state, at = v["yt_state"] or "public", _ts(v)
                if state == "scheduled" and at < now:
                    state = "public"
            group = {"review": "review", "public": "published", "private": "published", "failed": "failed",
                     "interrupted": "failed", "rejected": "failed"}.get(state, "upcoming")
            groups[group].append({
                "key": f"{ch['id']}:{v['id']}", "cid": ch["id"], "vid": v["id"], "channel": ch["name"], "state": state,
                "title": v["title"] or v["topic"] or "", "at": at, "file": v["file"] or "",
                "youtube_id": v["youtube_id"] or "", "error": v["error"] or "", "description": v["description"] or "",
                "notes": _notes(v["check_notes"]), "script": v["script"] or ""})
        for c, job in engine.queued():
            if c == ch["id"] and job.partition(":")[0] == "produce":
                groups["upcoming"].append({"key": f"{c}:job:{job}", "cid": c, "job": job, "channel": ch["name"],
                                           "state": "queued", "title": "", "at": 0})
    groups["upcoming"].sort(key=lambda x: x["at"])
    for k in ("review", "published", "failed"):
        groups[k].sort(key=lambda x: -x["at"])
    groups["published"] = groups["published"][:100]
    groups["failed"] = groups["failed"][:30]
    return groups


def _notes(raw) -> str:
    try:
        v = json.loads(raw) if raw else ""
    except ValueError:
        v = raw
    if isinstance(v, dict):
        v = v.get("issues") or ""
    return "; ".join(str(x) for x in v) if isinstance(v, list) else str(v or "")


def ideas(cfg: dict, engine, args: dict) -> dict:
    cid = args.get("channel") or cfg["channels"][0]["id"]
    d = db.for_channel(cid)
    done = set(d.kv_get("followups") or [])
    hits = [r for r in figures.video_rows(d, 30) if r["verdict"] == "hit" and r["youtube_id"] not in done]
    hit = max(hits, key=lambda r: r["first48"], default=None)
    return {
        "channel": cid,
        "queue": d.query("SELECT id, topic, source FROM topics_queue WHERE used=0 ORDER BY id LIMIT 100"),
        "trends": d.query("SELECT youtube_id, title, views_per_hour FROM trends WHERE scanned_at="
                          "(SELECT MAX(scanned_at) FROM trends) ORDER BY score DESC, views_per_hour DESC LIMIT 30"),
        "ideas": d.query("SELECT id, text, votes FROM ideas WHERE used=0 ORDER BY votes DESC, id DESC LIMIT 30"),
        "hit": {"youtube_id": hit["youtube_id"], "title": hit["title"]} if hit else None,
    }


def comments(cfg: dict, engine, args: dict) -> list[dict]:
    """Open items of all channels: drafts to approve, flagged ones and comments of the last two days."""
    out = []
    since = time.time() - 2 * 86400
    for ch in cfg["channels"]:
        for r in db.for_channel(ch["id"]).query(
                "SELECT c.comment_id, c.author, c.text, c.draft, c.draft_status, c.moderation, c.fetched_at, "
                "v.title FROM comments c LEFT JOIN videos v ON v.youtube_id=c.youtube_id "
                "WHERE COALESCE(c.category,'')<>'own' AND (c.draft_status='pending' OR "
                "(c.draft_status IS NULL AND c.replied IS NULL AND (c.moderation IS NOT NULL OR c.fetched_at>?))) "
                "ORDER BY c.fetched_at DESC LIMIT 100", (since,)):
            state = ("held" if r["moderation"] == "held" else "flagged" if r["moderation"] == "flagged"
                     else "pending" if r["draft_status"] == "pending" else "new")
            out.append({"key": f"{ch['id']}:{r['comment_id']}", "cid": ch["id"], "id": r["comment_id"],
                        "channel": ch["name"], "author": r["author"] or "", "text": r["text"] or "",
                        "draft": r["draft"] or "", "state": state, "video": r["title"] or "", "at": r["fetched_at"] or 0})
    out.sort(key=lambda x: (x["state"] != "pending", -x["at"]))
    return out


def settings(cfg: dict, engine, args: dict) -> dict:
    from .. import drive
    cid = args.get("channel") or cfg["channels"][0]["id"]
    ch = config.get_channel(cfg, cid)
    return {"connected": bool(args["is_connected"](cid)), "title": ch.get("youtube_title") or ch["name"],
            "secret": config.find_client_secret().exists(), "drive": bool(drive.connected()),
            "drive_name": cfg.get("storage", {}).get("account_email", "")}


# ---------------------------------------------------------------- channel page and community
# (width, height) on screen at normal text size, the part of the picture shown, round like YouTube's logo
_PICTURES = {"banner": ((440, 121), (507, 508, 2053, 932), False),  # what every screen shows of the banner
             "logo": ((96, 96), None, True), "watermark": ((56, 56), None, False), "post": ((150, 150), None, False)}


@functools.lru_cache(maxsize=64)
def _scaled(path: str, stamp: int, name: str, scale: float) -> bytes | None:
    """A small PNG of a picture, made in the reader thread and kept until the file changes."""
    from PIL import Image, ImageDraw
    (w, h), part, round_ = _PICTURES[name]
    try:
        with Image.open(path) as source:
            img = source.convert("RGBA")
        if part:  # given for a 2560x1440 banner
            fx, fy = img.width / 2560, img.height / 1440
            img = img.crop((round(part[0] * fx), round(part[1] * fy), round(part[2] * fx), round(part[3] * fy)))
        img.thumbnail((int(w * scale), int(h * scale)), Image.LANCZOS)
        if round_:
            mask = Image.new("L", img.size, 0)
            ImageDraw.Draw(mask).ellipse((0, 0, img.width - 1, img.height - 1), fill=255)
            img.putalpha(mask)
        out = io.BytesIO()
        img.save(out, "PNG")
        return out.getvalue()
    except (OSError, ValueError):
        return None


def picture(path, name: str, scale: float = 1.0) -> bytes | None:
    try:
        stamp = Path(path).stat().st_mtime_ns
    except (OSError, TypeError):
        return None
    return _scaled(str(path), stamp, name, scale)


def channel_page(cfg: dict, engine, args: dict) -> dict:
    cid = args["channel"]
    ch, d = config.get_channel(cfg, cid), db.for_channel(cid)
    current, plan = d.kv_get("profile") or {}, (d.kv_get("profile_plan") or {}).get("values") or {}
    values, suggested = {}, []
    for field in profile.FIELDS:
        if field == "made_for_kids":
            values[field] = "1" if (current.get(field) if field in current else ch.get(field)) else ""
            continue
        now, idea = str(current.get(field) or ""), str(plan.get(field) or "")
        if not now and idea and field not in (ch.get("profile_locked") or []):
            now = idea
            suggested.append(field)
        values[field] = now.replace("\r\n", "\n")
    videos = [(v["youtube_id"], (v["title"] or v["youtube_id"])[:70]) for v in profile.public_videos(d, 30)]
    applied = d.kv_get("profile_applied") or {}
    return {"channel": cid, "connected": bool(args["is_connected"](cid)), "auto": bool(ch.get("profile_auto", True)),
            "values": values, "suggested": suggested, "locked": list(ch.get("profile_locked") or []),
            "videos": videos, "last": max(applied.values(), default=None),
            "backup": bool(d.kv_get("profile_backup")),
            "youtube_id": current.get("id") or (d.kv_get("channel") or {}).get("id"),
            "pictures": {k: picture(p, k, args.get("scale", 1.0)) for k, p in profile.files(ch).items()}}


def community_page(cfg: dict, engine, args: dict) -> dict:
    only = args.get("channel", "")
    posts, past, offline, kids, chosen = [], [], [], [], _channels(cfg, only)
    for ch in chosen:
        cid, d = ch["id"], db.for_channel(ch["id"])
        if not args["is_connected"](cid):
            offline.append((cid, ch["name"]))
        if community.kids(ch, d):
            kids.append(ch["name"])
        else:
            for p in community.waiting(d):
                if p.get("error") == community._SENDING:  # on its way to YouTube right now
                    continue
                posts.append({**p, "key": f"{cid}:{p['id']}", "cid": cid, "channel": ch["name"],
                              "needs": community.needs_owner(ch, d, p), "image": p["image"] or "",
                              "picture": picture(p["image"], "post", args.get("scale", 1.0)) if p["image"] else None})
        for p in community.history(d, 20):
            state = "unclear" if p["status"] == "skipped" and p["error"] else p["status"]
            past.append({"key": f"{cid}:{p['id']}", "channel": ch["name"], "kind": p["kind"], "text": p["text"],
                         "state": state, "at": p["done_at"] or p["created_at"]})
    posts.sort(key=lambda p: (not p["needs"], p["due_at"]))
    past.sort(key=lambda p: -p["at"])
    autos = {bool(c.get("community_auto", True)) for c in chosen}
    weeks = {int(c.get("community_per_week", 3)) for c in chosen}
    return {"channel": only, "posts": posts, "history": past[:20], "offline": offline, "kids": kids,
            "auto": autos.pop() if len(autos) == 1 else None, "per_week": weeks.pop() if len(weeks) == 1 else None}
