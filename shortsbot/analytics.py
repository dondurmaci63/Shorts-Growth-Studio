"""Analytics 1.4: channel health score, comparisons, A/B tests, competitors and the weekly report.

Only public videos are analysed (private and still-scheduled ones are left out).
Note: YouTube's API does not give thumbnail impressions or click-through rate; the A/B tests therefore
compare views per hour of each variant in its own time window.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import smtplib
import ssl
import statistics
import time
from email.message import EmailMessage

import requests

from . import brain, figures, quota

log = logging.getLogger("shortsbot")


def _median(vals):
    vals = [v for v in vals if v is not None]
    return statistics.median(vals) if vals else None


# ------------------------------------------------------------------ health
def health(d, ch: dict) -> dict:
    """0-100 score with its parts, so the owner sees what to fix. Parts without data are left out."""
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
    planned = max(1, len(ch.get("upload_times") or []) * 7)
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
            return name if name in ("pixel", "vector", "paper", "3d") else "stock"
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
    baseline = _median([r["views_per_hour"] for r in perf.values() if r["hours_live"] >= hours]) or 0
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
        from pathlib import Path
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


# ------------------------------------------------------------------ competitors
def refresh_competitors(cfg: dict, ch: dict, d, yt) -> int:
    refs = [x for x in (ch.get("competitors") or []) if x.strip()][:10]
    if not refs or not quota.can_spend(3 * len(refs), cfg["schedule"].get("quota_limit", 10000)):
        return 0
    n = 0
    for c in yt.public_channels(refs):
        vids = yt.recent_uploads(c["uploads"], 10) if c.get("uploads") else []
        shorts = [v for v in vids if 0 < v["seconds"] <= 180]
        c["recent"] = shorts[:10]
        c["median_views"] = _median([v["views"] for v in shorts]) or 0
        d.execute("INSERT INTO competitors(channel_id,taken_at,data) VALUES(?,?,?)",
                  (c["id"], time.time(), json.dumps(c, ensure_ascii=False)))
        n += 1
    quota.spend(units=3 * len(refs))
    d.execute("DELETE FROM competitors WHERE taken_at < ?", (time.time() - 120 * 86400,))
    return n


def competitors(d) -> list[dict]:
    rows = d.query("SELECT c.data FROM competitors c JOIN (SELECT channel_id, MAX(taken_at) t FROM competitors "
                   "GROUP BY channel_id) m ON m.channel_id=c.channel_id AND m.t=c.taken_at")
    out = []
    for r in rows:
        x = json.loads(r["data"])
        top = max(x.get("recent") or [{}], key=lambda v: v.get("views", 0))
        out.append({"title": x["title"], "subscribers": x["subscribers"], "median_views": x.get("median_views", 0),
                    "top_video": top.get("title", ""), "top_views": top.get("views", 0)})
    return sorted(out, key=lambda x: -x["subscribers"])


# ------------------------------------------------------------------ weekly report
def weekly_text(ch: dict, d, lang: str = "tr") -> str:
    h = health(d, ch)
    rows = [r for r in brain.performance_table(d, 7) if r.get("views") is not None]
    best = max(rows, key=lambda r: r["views"] or 0) if rows else None
    fmt = [x for x in compare(d, "format") if x["enough"]][:1]
    hours = brain.best_hours(d)[:2]
    days = brain.best_days(d)[:2]
    ideas = [r["text"] for r in d.query("SELECT text FROM ideas WHERE used=0 ORDER BY votes DESC, id DESC LIMIT 3")]
    comp = competitors(d)[:3]
    tr = lang == "tr"
    lines = [f"📊 {ch.get('name')} · {'Haftalık rapor' if tr else 'Weekly report'} ({dt.date.today():%d.%m.%Y})",
             f"❤️ {'Kanal sağlığı' if tr else 'Channel health'}: {h['score'] if h['score'] is not None else '–'}/100 "
             + " · ".join(f"{k} {v}" for k, v in h["parts"].items()),
             f"👀 {'Bu hafta izlenme' if tr else 'Views this week'}: {h['week_views']:,} "
             + (f"({h['change']:+d}%) " if h["change"] is not None else "") + f"· {h['videos_week']} video"]
    if best:
        lines.append(f"🏆 {'En iyi video' if tr else 'Best video'}: {best['title'][:70]} ({best['views'] or 0:,})")
    if fmt:
        lines.append(f"🧩 {'En iyi format' if tr else 'Best format'}: {fmt[0]['group']} ({fmt[0]['views_48h']:,} / 48h)")
    if hours:
        lines.append(f"🕒 {'En iyi saatler' if tr else 'Best hours'}: " + ", ".join(f"{x['hour']:02d}:00" for x in hours))
    if days:
        names = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"] if tr else ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        lines.append(f"📅 {'En iyi günler' if tr else 'Best days'}: " + ", ".join(names[x["day"]] for x in days))
    ab = ab_summary(d)
    if ab:
        lines.append("🔬 A/B: " + ", ".join(f"{k} {v['b_won']}/{v['tests']} B" for k, v in ab.items()))
    if ideas:
        lines.append(f"💡 {'İzleyici fikirleri' if tr else 'Viewer ideas'}: " + " · ".join(i[:60] for i in ideas))
    for c in comp:
        lines.append(f"👥 {c['title'][:30]}: {c['subscribers']:,} {'abone' if tr else 'subs'}, "
                     f"{'medyan' if tr else 'median'} {int(c['median_views']):,}")
    return "\n".join(lines)


def send_weekly(cfg: dict, text: str) -> list[str]:
    """Telegram and/or e-mail. Returns where it went."""
    n = cfg.get("notify") or {}
    sent = []
    if n.get("telegram_token") and n.get("telegram_chat"):
        try:
            r = requests.post(f"https://api.telegram.org/bot{n['telegram_token']}/sendMessage", timeout=20,
                              json={"chat_id": n["telegram_chat"], "text": text[:4000], "disable_web_page_preview": True})
            if r.status_code == 200:
                sent.append("telegram")
            else:
                log.info("Telegram report failed: %s", r.status_code)
        except requests.RequestException as e:
            log.info("Telegram report failed: %s", type(e).__name__)
    if n.get("smtp_host") and n.get("email_to") and n.get("smtp_user"):
        try:
            msg = EmailMessage()
            msg["Subject"] = text.splitlines()[0][:120]
            msg["From"], msg["To"] = n["smtp_user"], n["email_to"]
            msg.set_content(text)
            with smtplib.SMTP(n["smtp_host"], int(n.get("smtp_port") or 587), timeout=30) as s:
                s.starttls(context=ssl.create_default_context())
                s.login(n["smtp_user"], n.get("smtp_password") or "")
                s.send_message(msg)
            sent.append("email")
        except (OSError, smtplib.SMTPException) as e:
            log.info("E-mail report failed: %s", type(e).__name__)
    return sent
