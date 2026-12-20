"""Account management (1.5): everything around the videos that keeps a channel healthy and growing.

- channel health: rejected / hidden / age-restricted / blocked videos and YouTube notices by mail
- morning summary: yesterday in one screen, plus what needs the owner today
- playlists: uploads sorted into topic playlists automatically
- refresh: new title, description and tags for old videos that stayed below the channel's normal
- community post drafts (YouTube's API can't post them: the owner copies them in one click)
- loyal fans: who comments again and again, with thank-you reply drafts
- sponsor rate estimate and a media kit PDF
- security: sign-ins, quota and connections of every channel in one table

All of it is careful with the YouTube quota and never changes a video without the owner's approval
unless he switched that on.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import re
import statistics
import time
from pathlib import Path

from . import brain, config, quota
from .i18n import num, t
from .llm import LLM

log = logging.getLogger("shortsbot")
MAX_PLAYLISTS = 8


# ------------------------------------------------------------------ alerts
def alert(d, key: str, level: str, kind: str, title: str, detail: str = "", link: str = "") -> bool:
    """Add an alert once (the same problem is not repeated). Returns True if it is new."""
    if d.one("SELECT id FROM alerts WHERE key=?", (key,)):
        return False
    d.execute("INSERT INTO alerts(key,created_at,level,kind,title,detail,link,done) VALUES(?,?,?,?,?,?,?,0)",
              (key, time.time(), level, kind, title[:200], detail[:1000], link))
    return True


def open_alerts(d) -> list[dict]:
    return d.query("SELECT * FROM alerts WHERE done=0 ORDER BY CASE level WHEN 'high' THEN 0 WHEN 'medium' THEN 1 "
                   "ELSE 2 END, id DESC LIMIT 50")


def inbox_counts(d) -> dict:
    out = {r["category"] or "new": r["n"] for r in d.query(
        "SELECT category, COUNT(*) n FROM mails WHERE status='new' GROUP BY category")}
    out["important"] = d.one("SELECT COUNT(*) n FROM mails WHERE status='new' AND priority>=2")["n"]
    out["risky"] = d.one("SELECT COUNT(*) n FROM mails WHERE status='new' AND risk != '' AND risk IS NOT NULL")["n"]
    return out


# ------------------------------------------------------------------ health
REJECTED = {"copyright": "hc_copyright", "duplicate": "hc_duplicate", "inappropriate": "hc_inappropriate",
            "legal": "hc_legal", "termsOfUse": "hc_terms", "trademark": "hc_trademark",
            "uploaderAccountSuspended": "hc_suspended", "uploaderAccountClosed": "hc_closed"}


def health_check(ch: dict, d, yt, lang: str) -> int:
    """Look at every video of the last 90 days for problems. Returns how many new alerts."""
    rows = d.query("SELECT id, youtube_id, title, yt_state FROM videos WHERE status='uploaded' AND youtube_id IS NOT NULL "
                   "AND uploaded_at > ?", (time.time() - 90 * 86400,))
    if not rows:
        return 0
    info = yt.video_health([r["youtube_id"] for r in rows])
    quota.spend(units=(len(rows) + 49) // 50)
    new = 0
    for r in rows:
        h = info.get(r["youtube_id"])
        url = f"https://studio.youtube.com/video/{r['youtube_id']}/edit"
        title = (r["title"] or "")[:60]
        if h is None:
            new += alert(d, f"gone:{r['youtube_id']}", "high", "gone", t("al_gone", lang).format(title=title),
                         t("al_gone_d", lang), url)
            continue
        if h["upload"] in ("rejected", "failed", "deleted"):
            reason = t(REJECTED.get(h["rejected"], "hc_other"), lang)
            new += alert(d, f"rej:{r['youtube_id']}", "high", "rejected",
                         t("al_rejected", lang).format(title=title, reason=reason), t("al_rejected_d", lang), url)
        if h["age"]:
            new += alert(d, f"age:{r['youtube_id']}", "medium", "age", t("al_age", lang).format(title=title),
                         t("al_age_d", lang), url)
        if h["blocked"]:
            new += alert(d, f"blk:{r['youtube_id']}", "medium", "region",
                         t("al_blocked", lang).format(title=title, n=len(h["blocked"])),
                         ", ".join(h["blocked"][:30]), url)
        if r["yt_state"] == "public" and h["privacy"] in ("private", "unlisted") and not h["publish_at"]:
            new += alert(d, f"hid:{r['youtube_id']}", "medium", "hidden", t("al_hidden", lang).format(title=title),
                         t("al_hidden_d", lang), url)
    # YouTube notices that arrived by mail (copyright claims and strikes are only told by mail)
    for m in d.query("SELECT id, subject, summary, thread_id FROM mails WHERE category='platform' AND priority>=3 "
                     "AND received_at > ?", (time.time() - 14 * 86400,)):
        new += alert(d, f"mail:{m['id']}", "high", "mail", t("al_mail", lang).format(subject=(m["subject"] or "")[:80]),
                     m["summary"] or "", "")
    return new


def security(cfg: dict) -> list[dict]:
    """Sign-ins and connections of every channel (for the security panel)."""
    from . import drive, inbox, platforms
    out = []
    q = quota.used()
    limit = int(cfg["schedule"].get("quota_limit", 10000))
    drive_ok = drive.connected()
    for ch in cfg["channels"]:
        from . import db
        d = db.for_channel(ch["id"])
        tok = config.channel_dir(ch["id"]) / "token.json"
        yt_state, detail = "missing", ""
        if tok.exists():
            try:
                data = json.loads(tok.read_text(encoding="utf-8"))
                yt_state = "ok" if data.get("refresh_token") else "no_refresh"
                age = (time.time() - tok.stat().st_mtime) / 86400
                detail = f"{age:.0f}"
            except (OSError, ValueError):
                yt_state = "broken"
        try:
            from .engine import youtube_for
            err = youtube_for(ch["id"]).refresh_error
            if err and "invalid_grant" in err:
                yt_state = "expired"
        except Exception:  # noqa: BLE001
            pass
        plat = {}
        for name in ch.get("platforms") or []:
            try:
                plat[name] = platforms.publisher(name, cfg, ch).ready()
            except Exception:  # noqa: BLE001
                plat[name] = False
        last = d.one("SELECT MAX(uploaded_at) t FROM videos WHERE status='uploaded'")["t"]
        out.append({"id": ch["id"], "name": ch["name"], "youtube": yt_state, "token_days": detail,
                    "gmail": inbox.connected(ch["id"]), "drive": drive_ok, "platforms": plat,
                    "last_upload": last, "alerts": len(open_alerts(d)),
                    "autopilot": ch.get("autopilot", True)})
    for row in out:
        row["quota"] = (q["units"], limit)
    return out


# ------------------------------------------------------------------ numbers
def daily_views(d, days: int) -> list[tuple[str, int]]:
    """Views gained per day (from the stats snapshots)."""
    rows = d.query("SELECT youtube_id, taken_at, views FROM stats WHERE taken_at>=? ORDER BY taken_at",
                   (time.time() - (days + 1) * 86400,))
    per_day: dict[str, dict[str, int]] = {}
    for r in rows:
        per_day.setdefault(dt.date.fromtimestamp(r["taken_at"]).isoformat(), {})[r["youtube_id"]] = r["views"] or 0
    out, prev = [], {}
    for i in range(days, -1, -1):
        day = (dt.date.today() - dt.timedelta(days=i)).isoformat()
        cur = dict(prev)
        cur.update(per_day.get(day, {}))
        gained = sum(max(cur[k] - prev.get(k, 0), 0) for k in cur)
        if i < days:
            out.append((day, gained))
        prev = cur
    return out


def record_subs(d) -> None:
    """Remember today's subscriber count (for 'new subscribers yesterday')."""
    info = d.kv_get("channel") or {}
    if info.get("subscribers") is None:
        return
    hist = d.kv_get("subs_hist") or {}
    hist[dt.date.today().isoformat()] = info["subscribers"]
    d.kv_set("subs_hist", dict(sorted(hist.items())[-400:]))


def subs_series(d, days: int = 30) -> list[tuple[str, int | None]]:
    hist = d.kv_get("subs_hist") or {}
    out = []
    for i in range(days - 1, -1, -1):
        day = (dt.date.today() - dt.timedelta(days=i)).isoformat()
        out.append((day, hist.get(day)))
    return out


# ------------------------------------------------------------------ morning summary
def morning(cfg: dict, ch: dict, d, lang: str) -> tuple[str, str]:
    """Yesterday and today in one short text. Returns (title, body)."""
    views = daily_views(d, 2)
    y_views = views[-2][1] if len(views) >= 2 else 0
    hist = d.kv_get("subs_hist") or {}
    today, yday = dt.date.today(), dt.date.today() - dt.timedelta(days=1)
    s_now = hist.get(today.isoformat()) or (d.kv_get("channel") or {}).get("subscribers")
    s_prev = hist.get(yday.isoformat()) or hist.get((yday - dt.timedelta(days=1)).isoformat())
    subs = (s_now - s_prev) if s_now is not None and s_prev is not None else None
    start_y = dt.datetime.combine(yday, dt.time()).timestamp()
    start_t = dt.datetime.combine(today, dt.time()).timestamp()
    uploaded = d.one("SELECT COUNT(*) n FROM videos WHERE status='uploaded' AND uploaded_at>=? AND uploaded_at<?",
                     (start_y, start_t))["n"]
    best = d.one("SELECT v.title, s.views FROM videos v JOIN stats s ON s.youtube_id=v.youtube_id WHERE "
                 "v.uploaded_at > ? ORDER BY s.views DESC LIMIT 1", (time.time() - 7 * 86400,))
    review = d.one("SELECT COUNT(*) n FROM videos WHERE status='review'")["n"]
    drafts = d.one("SELECT COUNT(*) n FROM comments WHERE draft_status='pending'")["n"]
    sugg = d.one("SELECT COUNT(*) n FROM suggestions WHERE status='pending'")["n"]
    ic = inbox_counts(d)
    alerts = open_alerts(d)
    slots = len(ch.get("upload_times") or []) if ch.get("autopilot", True) else 0
    title = t("mo_title", lang).format(name=ch.get("youtube_title") or ch["name"], date=today.strftime("%d.%m"))
    lines = [title, "",
             "📈 " + t("mo_yesterday", lang),
             f"   👁 {t('mo_views', lang)}: {num(y_views, lang)}",
             f"   👥 {t('mo_subs', lang)}: " + ("–" if subs is None else (("+" if subs >= 0 else "") + num(subs, lang))),
             f"   📤 {t('mo_uploaded', lang)}: {uploaded}"]
    if best and best.get("views"):
        lines.append(f"   🏆 {t('mo_best', lang)}: {best['title'][:60]} ({num(best['views'], lang, True)})")
    lines += ["", "✅ " + t("mo_today", lang), f"   🎬 {t('mo_planned', lang)}: {slots}"]
    todo = []
    if alerts:
        todo.append(f"   🚨 {t('mo_alerts', lang)}: {len(alerts)} — {alerts[0]['title'][:70]}")
    if ic.get("important"):
        todo.append(f"   ✉ {t('mo_mails', lang)}: {ic['important']}" +
                    (f" (⚠ {t('mo_risky', lang)}: {ic['risky']})" if ic.get("risky") else ""))
    if review:
        todo.append(f"   ⏳ {t('mo_review', lang)}: {review}")
    if drafts:
        todo.append(f"   💬 {t('mo_drafts', lang)}: {drafts}")
    if sugg:
        todo.append(f"   💡 {t('mo_suggestions', lang)}: {sugg}")
    lines += todo or ["   🎉 " + t("mo_nothing", lang)]
    return title, "\n".join(lines)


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
        from .brain import table
        try:
            res = llm.json(
                "You organise a YouTube channel's videos into a few clear topic playlists that keep viewers "
                "watching. Playlist names are short (2-5 words), catchy and in the channel's language.",
                f"Channel niche: {ch.get('niche')}\nLanguage: {ch.get('content_language')}\n"
                f"Existing playlists: {', '.join(names) or '-'}\nVideos:\n"
                + table([{"id": r["youtube_id"], "title": r["title"]} for r in rows], ["id", "title"], {"title": 90})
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
                    name=ch.get("youtube_title") or ch["name"]))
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


# ------------------------------------------------------------------ refresh old videos
REFRESH_SCHEMA = {"type": "object", "properties": {"title": {"type": "string"}, "description": {"type": "string"},
                                                    "tags": {"type": "array", "items": {"type": "string"}},
                                                    "why": {"type": "string"}},
                  "required": ["title", "description", "tags", "why"], "additionalProperties": False}


def refresh_candidates(d, min_age_days: int = 14) -> list[dict]:
    rows = [r for r in brain.performance_table(d, 120) if r.get("views") is not None]
    if len(rows) < 6:
        return []
    med = statistics.median(r["views"] or 0 for r in rows)
    tried = set(d.kv_get("refreshed") or [])
    old = [r for r in rows if r["hours_live"] >= min_age_days * 24 and (r["views"] or 0) < 0.4 * med
           and r["youtube_id"] not in tried]
    return sorted(old, key=lambda r: r["views"] or 0)


def suggest_refresh(cfg: dict, ch: dict, d, lang_name: str, n: int = 3) -> int:
    """Write new metadata for the weakest old videos; they wait for approval. Returns how many."""
    llm = LLM(cfg)
    if not llm.ready():
        return 0
    made = 0
    tried = set(d.kv_get("refreshed") or [])
    for r in refresh_candidates(d)[:n]:
        v = d.one("SELECT id, description, tags, hook FROM videos WHERE youtube_id=?", (r["youtube_id"],)) or {}
        try:
            res = llm.json(
                "You are a YouTube SEO expert. You rewrite the title, description and tags of an older Short that got "
                "few views, so search and suggestions pick it up again. Honest (no clickbait lies), "
                "advertiser-friendly, in the video's language.",
                f"Niche: {ch.get('niche')}\nTitle: {r['title']}\nHook: {v.get('hook') or ''}\n"
                f"Description: {(v.get('description') or '')[:600]}\nTags: {(v.get('tags') or '')[:300]}\n"
                f"Views: {r['views']} (channel normal is much higher)\n\nReturn: title (max 70 chars, curiosity, "
                "the main keyword early), description (2-3 short lines + 3 hashtags, keep any credit lines), "
                f"tags (8-15 search phrases), why: one sentence in {lang_name}.",
                REFRESH_SCHEMA, max_tokens=1500)
        except Exception as e:  # noqa: BLE001
            log.info("Refresh suggestion skipped: %s", e)
            break
        keep = [ln for ln in (v.get("description") or "").splitlines() if re.search(r"(music|müzik|credit|license|"
                                                                                   r"cc-by|source|kaynak)", ln, re.I)]
        desc = res["description"].strip() + ("\n\n" + "\n".join(keep) if keep else "")
        d.execute("INSERT INTO suggestions(created_at,kind,video_id,youtube_id,data,status) VALUES(?,?,?,?,?,'pending')",
                  (time.time(), "refresh", v.get("id"), r["youtube_id"], json.dumps({
                      "old_title": r["title"], "title": res["title"].strip()[:100], "description": desc[:4500],
                      "tags": [x.strip() for x in res["tags"] if x.strip()][:15], "why": res["why"].strip()[:200],
                      "views": r["views"]}, ensure_ascii=False)))
        tried.add(r["youtube_id"])
        made += 1
    d.kv_set("refreshed", sorted(tried)[-2000:])
    return made


def apply_refresh(cfg: dict, d, yt, sid: int) -> None:
    s = d.one("SELECT * FROM suggestions WHERE id=?", (sid,))
    if not s or s["status"] != "pending":
        return
    data = json.loads(s["data"])
    yt.update_video(s["youtube_id"], title=data["title"], description=data["description"], tags=data["tags"])
    quota.spend(units=51)
    d.execute("UPDATE suggestions SET status='applied' WHERE id=?", (sid,))
    if s.get("video_id"):
        d.execute("UPDATE videos SET title=?, description=?, tags=? WHERE id=?",
                  (data["title"], data["description"], ", ".join(data["tags"]), s["video_id"]))


# ------------------------------------------------------------------ community posts
COMMUNITY_SCHEMA = {"type": "object", "properties": {"posts": {"type": "array", "items": {"type": "object", "properties": {
    "type": {"type": "string", "enum": ["poll", "text", "teaser", "question"]}, "text": {"type": "string"},
    "options": {"type": "array", "items": {"type": "string"}}}, "required": ["type", "text", "options"],
    "additionalProperties": False}}}, "required": ["posts"], "additionalProperties": False}


def community_drafts(cfg: dict, ch: dict, d) -> int:
    llm = LLM(cfg)
    if not llm.ready():
        return 0
    titles = [r["title"] for r in d.query("SELECT title FROM videos WHERE status='uploaded' ORDER BY id DESC LIMIT 8")]
    ideas = [r["text"] for r in d.query("SELECT text FROM ideas WHERE used=0 ORDER BY votes DESC LIMIT 5")]
    try:
        res = llm.json(
            "You write YouTube community posts that get likes and comments: short, friendly, one emoji or two, "
            "in the channel's language, advertiser-friendly.",
            f"Channel: {ch.get('youtube_title') or ch['name']} ({ch.get('niche')})\nLanguage: {ch.get('content_language')}\n"
            f"Recent videos: {' | '.join(x[:70] for x in titles)}\nViewer ideas: {' | '.join(x[:70] for x in ideas)}\n\n"
            "Write 3 posts: a poll about the next video topic (2-4 options), a question that starts a discussion, "
            "and a teaser for the next video. options empty unless poll.",
            COMMUNITY_SCHEMA, max_tokens=1500)
    except Exception as e:  # noqa: BLE001
        log.info("Community drafts skipped: %s", e)
        return 0
    n = 0
    for p in res.get("posts") or []:
        d.execute("INSERT INTO suggestions(created_at,kind,data,status) VALUES(?,?,?,'pending')",
                  (time.time(), "community", json.dumps(p, ensure_ascii=False)))
        n += 1
    return n


def community_text(data: dict) -> str:
    text = data.get("text", "")
    if data.get("options"):
        text += "\n" + "\n".join(f"• {o}" for o in data["options"])
    return text


# ------------------------------------------------------------------ fans
def top_fans(d, days: int = 90, limit: int = 30) -> list[dict]:
    since = (dt.datetime.utcnow() - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S")
    return d.query(
        "SELECT author, COUNT(*) AS comments, COUNT(DISTINCT youtube_id) AS videos, SUM(COALESCE(likes,0)) AS likes, "
        "MAX(published_at) AS last FROM comments WHERE author != '' AND COALESCE(category,'') NOT IN ('spam','abuse') "
        "AND published_at >= ? GROUP BY author HAVING COUNT(*) >= 2 ORDER BY comments DESC, likes DESC LIMIT ?",
        (since, limit))


THANKS = {"en": "Thank you for always being here, {name}! Your comments mean a lot ❤️",
          "tr": "Her videoda yanımızda olduğun için çok teşekkürler {name}! Yorumların bizim için çok değerli ❤️",
          "de": "Danke, dass du immer dabei bist, {name}! ❤️", "es": "¡Gracias por estar siempre aquí, {name}! ❤️",
          "fr": "Merci d'être toujours là, {name} ! ❤️", "pt": "Obrigado por estar sempre aqui, {name}! ❤️"}


def thank_fan(ch: dict, d, author: str) -> bool:
    """A thank-you reply draft on the fan's newest comment (waits in Comments for approval)."""
    c = d.one("SELECT comment_id FROM comments WHERE author=? ORDER BY published_at DESC LIMIT 1", (author,))
    if not c:
        return False
    name = author.lstrip("@").split()[0][:30]
    text = THANKS.get(ch.get("content_language", "en"), THANKS["en"]).format(name=name)
    d.execute("UPDATE comments SET draft=?, draft_status='pending' WHERE comment_id=?", (text, c["comment_id"]))
    return True


# ------------------------------------------------------------------ sponsors
# Typical sponsor pay per 1000 average views of a Short, in USD (low, high), by niche.
RATES = [(r"financ|money|invest|crypto|borsa|para|business|iş", (12, 30)),
         (r"tech|ai\b|software|gadget|phone|computer|teknoloji|yazılım", (10, 25)),
         (r"educat|science|history|space|bilim|tarih|eğitim", (8, 18)),
         (r"beauty|fashion|makeup|güzellik|moda", (8, 20)),
         (r"gaming|game|oyun", (5, 12)),
         (r"fun|comedy|meme|prank|eğlence|komedi", (4, 10))]


def sponsor_rates(ch: dict, d) -> dict:
    rows = [r for r in brain.performance_table(d, 30) if r.get("views") is not None and r["hours_live"] >= 48]
    avg = statistics.median([r["views"] or 0 for r in rows]) if rows else 0
    niche = f"{ch.get('niche', '')} {ch.get('description', '')}".lower()
    lo, hi = next((v for pat, v in RATES if re.search(pat, niche)), (6, 15))
    info = d.kv_get("channel") or {}
    base = max(avg, 1) / 1000
    mid = (lo + hi) / 2

    def band(mult: float, floor: float) -> tuple[int, int, int]:
        return tuple(int(max(floor, round(base * x * mult, -1 if base * x * mult > 100 else 0))) for x in (lo, mid, hi))
    return {"avg_views": int(avg), "videos": len(rows), "subs": info.get("subscribers"), "cpm": (lo, hi),
            "integration": band(1.0, 25), "dedicated": band(1.7, 50), "bundle3": band(2.6, 70),
            "long_mention": band(2.5, 60)}


def media_kit(ch: dict, d, lang: str, contact: str = "") -> Path:
    """A one-page PDF about the channel for brands (made with Pillow, no extra programs)."""
    from PIL import Image, ImageDraw
    from .channelart import font, gradient, palette
    W, H = 1240, 1754
    a, b = palette(ch)
    img = Image.new("RGB", (W, H), "#0F1222")
    img.paste(gradient((W, 520), a, b), (0, 0))
    dr = ImageDraw.Draw(img)
    info = d.kv_get("channel") or {}
    name = info.get("title") or ch.get("youtube_title") or ch["name"]
    dr.text((80, 120), name, font=font(84, True), fill="white")
    dr.text((84, 230), (ch.get("niche") or "")[:70], font=font(34), fill="#F1F1F7")
    dr.text((84, 290), t("mk_subtitle", lang), font=font(30), fill="#E8E8F0")
    r = sponsor_rates(ch, d)
    tiles = [(t("kpi_subs", lang), num(info.get("subscribers"), lang, True)),
             (t("mk_avg_views", lang), num(r["avg_views"], lang, True)),
             (t("kpi_total", lang), num(info.get("views"), lang, True)),
             (t("mk_videos", lang), num(info.get("videos"), lang))]
    tw = (W - 160 - 3 * 30) // 4
    for i, (label, value) in enumerate(tiles):
        x = 80 + i * (tw + 30)
        dr.rounded_rectangle((x, 600, x + tw, 800), 28, fill="#1A1F38")
        dr.text((x + 28, 630), label, font=font(26), fill="#A9B0D0")
        dr.text((x + 28, 690), value, font=font(64, True), fill=a)
    y = 880
    dr.text((80, y), t("mk_audience", lang), font=font(40, True), fill="white")
    y += 70
    for line in (f"{t('f_content_lang', lang)}: {ch.get('content_language', '').upper()}",
                 f"{t('f_region', lang)}: {ch.get('region_code', '')}",
                 f"{t('f_audience', lang)}: {ch.get('audience', '')[:60]}"):
        dr.text((90, y), "• " + line, font=font(30), fill="#D7DBF0")
        y += 50
    y += 40
    dr.text((80, y), t("mk_top", lang), font=font(40, True), fill="white")
    y += 70
    top = sorted([x for x in brain.performance_table(d, 90) if x.get("views")], key=lambda x: -(x["views"] or 0))[:3]
    for v in top:
        dr.text((90, y), f"▶ {v['title'][:52]}", font=font(30), fill="#D7DBF0")
        dr.text((W - 300, y), num(v["views"], lang, True), font=font(30, True), fill=b)
        y += 52
    if not top:
        dr.text((90, y), "–", font=font(30), fill="#D7DBF0")
        y += 52
    y += 40
    dr.text((80, y), t("mk_packages", lang), font=font(40, True), fill="white")
    y += 70
    for key in ("integration", "dedicated", "bundle3"):
        lo, mid, hi = r[key]
        dr.rounded_rectangle((80, y, W - 80, y + 90), 22, fill="#1A1F38")
        dr.text((110, y + 26), t("sp_" + key, lang), font=font(32), fill="white")
        dr.text((W - 420, y + 26), f"${num(lo, 'en')} – ${num(hi, 'en')}", font=font(34, True), fill=a)
        y += 110
    dr.text((80, H - 170), t("mk_contact", lang) + ": " + (contact or "-"), font=font(32, True), fill="white")
    dr.text((80, H - 110), t("mk_note", lang), font=font(24), fill="#8C93B5")
    out = config.channel_dir(ch["id"]) / "brand" / "media_kit.pdf"
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PDF", resolution=150.0)
    return out
