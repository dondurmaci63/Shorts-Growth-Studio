"""Comment management: sort, protect, answer and learn from viewer comments.

One compact AI call per batch does all of it (category + reply draft + video idea), and comments
that match the channel's ready answers (FAQ) need no AI at all. Spam/abuse is flagged or held for
review, replies wait for approval unless automatic replies are on.
"""

from __future__ import annotations

import logging
import re
import time

from . import originality, quota, safety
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


def faq_match(d, text: str, limit: float = 0.55) -> dict | None:
    words = {w for w in originality.words(text) if len(w) > 2}
    best, best_row = 0.0, None
    for r in d.query("SELECT id, question, answer FROM faq"):
        q = {w for w in originality.words(r["question"]) if len(w) > 2}
        if not q or not words:
            continue
        s = len(words & q) / len(q)
        if s > best:
            best, best_row = s, r
    return best_row if best >= limit else None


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
    from .brain import table
    if not rows or not llm.ready():
        return {}
    data = [{"id": r["comment_id"], "video": r.get("title", ""), "comment": r["text"]} for r in rows]
    res = llm.json(
        "You manage viewer comments for a YouTube channel. " + persona
        + " Replies are kind, clean, advertiser-friendly and never argue.",
        f"Niche: {ch.get('niche')}\nComments:\n{table(data, ['id', 'video', 'comment'], {'video': 40, 'comment': 220})}"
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


def manage(cfg: dict, ch: dict, d, yt, llm: LLM, persona: str, max_batch: int = 40) -> dict:
    """Handle new comments. Returns counts per action."""
    me = (ch.get("youtube_title") or "").strip().lower()
    rows = d.query(
        "SELECT c.comment_id, c.text, c.author, v.title FROM comments c LEFT JOIN videos v ON v.youtube_id=c.youtube_id "
        "WHERE c.category IS NULL AND c.fetched_at > ? ORDER BY c.likes DESC, c.fetched_at DESC LIMIT ?",
        (time.time() - 7 * 86400, max_batch))
    counts = {"sorted": 0, "faq": 0, "flagged": 0, "held": 0, "drafts": 0, "ideas": 0}
    todo, bad = [], []
    for r in rows:
        if (r["author"] or "").strip().lower() == me and me:
            d.execute("UPDATE comments SET category='own', replied='-' WHERE comment_id=?", (r["comment_id"],))
            continue
        cat = local_category(r["text"], ch.get("profanity_filter", True))
        if cat:
            d.execute("UPDATE comments SET category=?, replied='-' WHERE comment_id=?", (cat, r["comment_id"]))
            bad.append(r["comment_id"])
            counts["sorted"] += 1
            continue
        hit = faq_match(d, r["text"])
        if hit:
            d.execute("UPDATE comments SET category='question', draft=?, draft_status='pending' WHERE comment_id=?",
                      (hit["answer"][:500], r["comment_id"]))
            d.execute("UPDATE faq SET uses=uses+1 WHERE id=?", (hit["id"],))
            counts["faq"] += 1
            counts["drafts"] += 1
            continue
        todo.append(r)
    if todo:
        res = classify(llm, ch, todo, persona)
        for r in todo:
            x = res.get(r["comment_id"])
            if not x:
                continue
            counts["sorted"] += 1
            if x["category"] in ("spam", "abuse"):
                bad.append(r["comment_id"])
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
    """Automatic replies (when switched on): approved or pending drafts, within the daily limit."""
    import datetime as dt
    today = dt.date.today().isoformat()
    sent_today = (d.kv_get("replies_day") or {}).get(today, 0)
    left = max(0, limit - sent_today)
    sent = 0
    for r in d.query("SELECT comment_id, draft FROM comments WHERE draft_status IN ('approved','pending') "
                     "AND draft IS NOT NULL ORDER BY draft_status='approved' DESC, likes DESC LIMIT ?", (left,)):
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
