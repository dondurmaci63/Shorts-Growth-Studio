"""Comment management: sort, protect, answer and learn from viewer comments.

Only videos published in the last two days are read, only comments not stored yet are fetched, and each
one is sent to the AI once. One compact AI call per batch does all of it (category + reply draft + video
idea). Spam/abuse is flagged or held for review, replies wait for approval unless automatic replies are on.
"""

from __future__ import annotations

import datetime as dt
import logging
import re
import time

from . import brain, originality, quota, safety
from .llm import LLM

log = logging.getLogger("shortsbot")
CATEGORIES = ("question", "praise", "criticism", "spam", "abuse", "suggestion", "other")
_SPAM = re.compile(r"(https?://|www\.|t\.me/|whatsapp|telegram|sub4sub|check my channel|kanalıma bak|"
                   r"free (gift|money|robux)|bitcoin giveaway|\+\d{9,})", re.I)

SCHEMA = {"type": "object", "properties": {"items": {"type": "array", "items": {"type": "object", "properties": {
    "id": {"type": "string"}, "category": {"type": "string", "enum": list(CATEGORIES)},
    "reply": {"type": "string"}, "idea": {"type": "string"}},
    "required": ["id", "category", "reply", "idea"], "additionalProperties": False}}},
    "required": ["items"], "additionalProperties": False}


def local_category(text: str, profanity: bool = True) -> str:
    if _SPAM.search(text or ""):
        return "spam"
    if profanity and not safety.is_clean(text or ""):
        return "abuse"
    return ""


def add_idea(d, text: str, source: str = "comment") -> None:
    text = (text or "").strip()[:200]
    if len(text) < 8:
        return
    for r in d.query("SELECT id, text FROM ideas WHERE used=0 ORDER BY id DESC LIMIT 100"):
        if originality.jaccard(originality.shingles(r["text"], 2), originality.shingles(text, 2)) > 0.4:
            d.execute("UPDATE ideas SET votes=votes+1 WHERE id=?", (r["id"],))
            return
    d.execute("INSERT INTO ideas(text,source,votes,added_at) VALUES(?,?,1,?)", (text, source, time.time()))


def classify(llm: LLM, ch: dict, rows: list[dict], persona: str) -> dict[str, dict]:
    """{comment_id: {category, reply, idea}} in one call (compact table input)."""
    if not rows or not llm.ready():
        return {}
    data = [{"id": r["comment_id"], "video": r.get("title", ""), "comment": r["text"]} for r in rows]
    res = llm.json(
        "You manage viewer comments for a YouTube channel. " + persona
        + " Replies are kind, clean, advertiser-friendly and never argue.",
        f"Niche: {ch.get('niche')}\nComments:\n{brain.table(data, ['id', 'video', 'comment'], {'video': 40, 'comment': 220})}"
        "\n\nFor each id: category (question/praise/criticism/spam/abuse/suggestion/other); reply in the"
        " comment's language, max 25 words, warm and specific (empty for spam/abuse/other that needs no"
        " answer; no links, no promises, no personal data); idea: if the viewer asks for or suggests a video"
        " topic, write it as a short topic in the channel language, else empty.",
        SCHEMA, max_tokens=4000)
    out = {}
    known = {r["comment_id"] for r in rows}
    for it in res.get("items") or []:
        if it.get("id") in known:
            reply = (it.get("reply") or "").strip()
            out[it["id"]] = {"category": it.get("category") if it.get("category") in CATEGORIES else "other",
                             "reply": reply[:500] if safety.is_clean(reply) else "",
                             "idea": (it.get("idea") or "").strip()}
    return out


FRESH = 2 * 86400            # seconds after publishing in which a video's comments are read and answered


def fresh_videos(d, now: float | None = None) -> list[str]:
    """YouTube ids of the videos that went public in the last two days (publish time, not creation)."""
    now = now or time.time()
    iso = dt.datetime.fromtimestamp(now - 4 * FRESH, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = d.query("SELECT youtube_id, uploaded_at, yt_publish_at FROM videos WHERE status='uploaded' AND "
                   "youtube_id IS NOT NULL AND (uploaded_at > ? OR yt_publish_at > ?) "
                   "AND COALESCE(yt_state,'') IN ('','public','scheduled')", (now - 4 * FRESH, iso))
    return [r["youtube_id"] for r in rows
            if 0 <= now - (brain._ts(r["yt_publish_at"]) or r["uploaded_at"] or 0) <= FRESH]


def fetch(cfg: dict, d, yt, counts: dict[str, int]) -> int:
    """Store comments not seen before. `counts` is YouTube's comment count per video (from the statistics
    refresh): a video whose count did not change is not asked again. Returns how many were new."""
    seen = d.kv_get("comment_counts") or {}
    fresh = fresh_videos(d)
    added = 0
    for vid in fresh:
        n = counts.get(vid)
        if n == 0 or (n is not None and n == seen.get(vid)):
            continue
        if not quota.can_spend(1, cfg["schedule"].get("quota_limit", 10000)):
            break
        known = {r["comment_id"] for r in d.query("SELECT comment_id FROM comments WHERE youtube_id=?", (vid,))}
        rows = yt.new_comments(vid, known)
        quota.spend(units=1)
        rows = [c for c in rows if c["comment_id"] not in known]
        d.executemany("INSERT OR IGNORE INTO comments(comment_id,youtube_id,author,text,likes,published_at,"
                      "fetched_at) VALUES(?,?,?,?,?,?,?)",
                      [(c["comment_id"], vid, c["author"], c["text"], c["likes"], c["published_at"], time.time())
                       for c in rows])
        added += len(rows)
        if n is not None:
            seen[vid] = n
    d.kv_set("comment_counts", {k: v for k, v in seen.items() if k in fresh})
    return added


def _in(ids: list[str]) -> str:
    return ",".join("?" * len(ids))


def manage(cfg: dict, ch: dict, d, yt, llm: LLM, persona: str, max_batch: int = 40) -> dict:
    """Sort the new comments, draft (or send) replies. Returns counts per action."""
    counts = {"sorted": 0, "flagged": 0, "held": 0, "drafts": 0, "ideas": 0}
    fresh = fresh_videos(d)
    if not fresh:
        return counts
    brain.mark_own(d)
    me = (ch.get("youtube_title") or "").strip().lower()
    rows = d.query(
        "SELECT c.comment_id, c.text, c.author, v.title FROM comments c LEFT JOIN videos v ON v.youtube_id=c.youtube_id "
        f"WHERE c.category IS NULL AND c.replied IS NULL AND c.youtube_id IN ({_in(fresh)}) "
        "ORDER BY c.likes DESC, c.fetched_at DESC LIMIT ?", (*fresh, max_batch))
    todo, bad = [], []
    for r in rows:
        if me and (r["author"] or "").strip().lower() == me:
            d.execute("UPDATE comments SET category='own', replied='-' WHERE comment_id=?", (r["comment_id"],))
            continue
        cat = local_category(r["text"], ch.get("profanity_filter", True))
        if cat:
            d.execute("UPDATE comments SET category=?, replied='-' WHERE comment_id=?", (cat, r["comment_id"]))
            bad.append(r["comment_id"])
            counts["sorted"] += 1
            continue
        todo.append(r)
    failed = None
    if todo:
        try:
            res = classify(llm, ch, todo, persona)
        except Exception as e:  # spam found locally is still handled below
            res, failed = {}, e
        for r in todo:
            x = res.get(r["comment_id"])
            if not x:
                continue
            counts["sorted"] += 1
            if x["category"] in ("spam", "abuse"):
                bad.append(r["comment_id"])
                x["reply"] = ""
            draft = x["reply"] if ch.get("reply_drafts", True) or ch.get("auto_reply") else ""
            d.execute("UPDATE comments SET category=?, draft=?, draft_status=? WHERE comment_id=?",
                      (x["category"], draft or None, "pending" if draft else None, r["comment_id"]))
            if draft:
                counts["drafts"] += 1
            if x["idea"]:
                add_idea(d, x["idea"])
                counts["ideas"] += 1
    mode = ch.get("comment_moderation", "flag")
    if bad and mode in ("flag", "hold"):
        held = False
        if mode == "hold" and quota.can_spend(50, cfg["schedule"].get("quota_limit", 10000)):
            try:
                yt.moderate(bad, "heldForReview")
                quota.spend(units=50 * ((len(bad) + 49) // 50))
                held = True
            except Exception as e:  # e.g. not the owner of the video, or comment gone
                log.info("Comment moderation failed: %s", e)
        d.executemany("UPDATE comments SET moderation=? WHERE comment_id=?",
                      [("held" if held else "flagged", c) for c in bad])
        counts["held" if held else "flagged"] += len(bad)
    if failed:
        raise failed
    if ch.get("auto_reply"):
        counts["sent"] = send_pending(cfg, ch, d, yt, limit=int(ch.get("auto_reply_per_day", 10) or 0))
    return counts


def send_reply(cfg: dict, d, yt, comment_id: str, text: str) -> bool:
    if not quota.can_spend(50, cfg["schedule"].get("quota_limit", 10000)):
        return False
    yt.reply_comment(comment_id, text)
    quota.spend(units=50)
    d.execute("UPDATE comments SET replied=?, draft=?, draft_status='sent' WHERE comment_id=?",
              (text, text, comment_id))
    return True


def send_pending(cfg: dict, ch: dict, d, yt, limit: int = 10) -> int:
    """Automatic replies (when switched on): drafts on fresh videos, within the daily limit."""
    today = dt.date.today().isoformat()
    sent_today = (d.kv_get("replies_day") or {}).get(today, 0)
    left, fresh = max(0, limit - sent_today), fresh_videos(d)
    if not left or not fresh:
        return 0
    sent = 0
    for r in d.query("SELECT comment_id, draft FROM comments WHERE draft_status IN ('approved','pending') "
                     f"AND draft IS NOT NULL AND youtube_id IN ({_in(fresh)}) "
                     "ORDER BY draft_status='approved' DESC, likes DESC LIMIT ?", (*fresh, left)):
        try:
            if not send_reply(cfg, d, yt, r["comment_id"], r["draft"]):
                break
            sent += 1
        except Exception as e:
            log.warning("Reply failed: %s", e)
    d.kv_set("replies_day", {today: sent_today + sent})
    return sent


def reject(d, comment_id: str) -> None:
    d.execute("UPDATE comments SET draft_status='rejected', replied='-' WHERE comment_id=?", (comment_id,))
