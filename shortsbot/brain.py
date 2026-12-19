"""The 'brain': plans each video and learns from results.

* plan_video   -> topic, script, stock-footage terms, title, description, tags
* analyze_trends -> what is growing fastest on YouTube Shorts right now
* daily_report -> how our videos did, what viewers say, updated strategy

Videos are written in English. Reports for the channel owner are in Turkish.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import time

from . import db
from .llm import LLM

def _tr(n) -> str:
    """Turkish thousands separator: 12.345"""
    return f"{int(n or 0):,}".replace(",", ".")


# ---------------------------------------------------------------- schemas
PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "topic": {"type": "string"},
        "angle": {"type": "string"},
        "hook": {"type": "string"},
        "script": {"type": "string"},
        "search_terms": {"type": "array", "items": {"type": "string"}},
        "title": {"type": "string"},
        "description": {"type": "string"},
        "hashtags": {"type": "array", "items": {"type": "string"}},
        "tags": {"type": "array", "items": {"type": "string"}},
        "why": {"type": "string"},
    },
    "required": ["topic", "angle", "hook", "script", "search_terms", "title",
                 "description", "hashtags", "tags", "why"],
    "additionalProperties": False,
}

TREND_SCHEMA = {
    "type": "object",
    "properties": {
        "summary_tr": {"type": "string"},
        "hot_themes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "theme": {"type": "string"},
                    "why_tr": {"type": "string"},
                    "example_titles": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["theme", "why_tr", "example_titles"],
                "additionalProperties": False,
            },
        },
        "title_patterns": {"type": "array", "items": {"type": "string"}},
        "topic_ideas": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["summary_tr", "hot_themes", "title_patterns", "topic_ideas"],
    "additionalProperties": False,
}

STRATEGY_PROPS = {
    "focus_themes": {"type": "array", "items": {"type": "string"}},
    "avoid_themes": {"type": "array", "items": {"type": "string"}},
    "hook_styles": {"type": "array", "items": {"type": "string"}},
    "title_formulas": {"type": "array", "items": {"type": "string"}},
    "script_tips": {"type": "array", "items": {"type": "string"}},
    "viewer_requests": {"type": "array", "items": {"type": "string"}},
    "next_experiment": {"type": "string"},
}

REPORT_SCHEMA = {
    "type": "object",
    "properties": {
        "headline_tr": {"type": "string"},
        "summary_tr": {"type": "string"},
        "wins_tr": {"type": "array", "items": {"type": "string"}},
        "problems_tr": {"type": "array", "items": {"type": "string"}},
        "audience_voice_tr": {"type": "string"},
        "actions_tr": {"type": "array", "items": {"type": "string"}},
        "strategy": {
            "type": "object",
            "properties": STRATEGY_PROPS,
            "required": list(STRATEGY_PROPS),
            "additionalProperties": False,
        },
    },
    "required": ["headline_tr", "summary_tr", "wins_tr", "problems_tr",
                 "audience_voice_tr", "actions_tr", "strategy"],
    "additionalProperties": False,
}


# ---------------------------------------------------------------- context
def _latest_trends(limit: int = 25) -> list[dict]:
    last = db.one("SELECT MAX(scanned_at) AS t FROM trends")
    if not last or not last["t"]:
        return []
    return db.query(
        "SELECT title, channel, views, views_per_hour, age_hours, query FROM trends "
        "WHERE scanned_at=? ORDER BY views_per_hour DESC LIMIT ?", (last["t"], limit))


def performance_table(days: int = 30) -> list[dict]:
    since = time.time() - days * 86400
    rows = db.query(
        "SELECT v.youtube_id, v.title, v.topic, v.angle, v.hook, v.uploaded_at FROM videos v "
        "WHERE v.status='uploaded' AND v.uploaded_at>=? ORDER BY v.uploaded_at DESC", (since,))
    for r in rows:
        s = db.one("SELECT * FROM stats WHERE youtube_id=? ORDER BY taken_at DESC LIMIT 1",
                   (r["youtube_id"],)) or {}
        r["hours_live"] = round((time.time() - (r["uploaded_at"] or time.time())) / 3600, 1)
        for k in ("views", "likes", "comments", "avg_view_duration", "avg_view_pct", "subs_gained"):
            r[k] = s.get(k)
        views = r.get("views") or 0
        r["views_per_hour"] = round(views / max(r["hours_live"], 1), 1)
        r["like_rate_pct"] = round(100 * (r.get("likes") or 0) / views, 2) if views else None
    return rows


def _own_highlights() -> dict:
    rows = [r for r in performance_table(30) if r.get("views") is not None and r["hours_live"] >= 24]
    rows.sort(key=lambda r: r["views"] or 0, reverse=True)
    pick = lambda rs: [{"title": r["title"], "views": r["views"], "avg_view_pct": r["avg_view_pct"],
                        "hook": r["hook"]} for r in rs]
    return {"best": pick(rows[:5]), "worst": pick(rows[-5:] if len(rows) > 5 else [])}


def _recent_topics(n: int = 80) -> list[str]:
    return [r["topic"] for r in db.query(
        "SELECT topic FROM videos ORDER BY id DESC LIMIT ?", (n,))]


def _next_manual_topic() -> dict | None:
    return db.one("SELECT * FROM topics_queue WHERE used=0 ORDER BY id LIMIT 1")


# ------------------------------------------------------------------ plan
def plan_video(llm: LLM, cfg: dict) -> dict:
    ch = cfg["channel"]
    strategy = db.kv_get("strategy", {})
    insights = db.kv_get("trend_insights", {})
    manual = _next_manual_topic()

    system = (
        "You are the head of content for a fast-growing English YouTube Shorts channel. "
        "You plan ONE short that maximises retention, shares and subscriber growth. "
        "Facts must be accurate and safe; never invent statistics. Never copy another "
        "creator's title or script; use trends only as inspiration for original videos."
    )
    brief = {
        "channel_niche": ch["niche"],
        "target_audience": ch["audience"],
        "fastest_growing_shorts_now": _latest_trends(20),
        "trend_insights": {k: insights.get(k) for k in ("hot_themes", "title_patterns", "topic_ideas")},
        "our_strategy_learned_from_data": strategy,
        "our_best_and_worst_videos": _own_highlights(),
        "topics_already_used_do_not_repeat": _recent_topics(),
    }
    if manual:
        brief["owner_requested_topic_use_this"] = manual["topic"]

    prompt = (
        "Plan the next YouTube Short.\n\n"
        f"DATA:\n{json.dumps(brief, ensure_ascii=False, default=str)}\n\n"
        "RULES:\n"
        "- Pick a topic that fits the niche and rides a current trend or a proven winner"
        " from our data; prefer viewer requests when available.\n"
        "- script: spoken narration only, 110-140 words (35-50 seconds). The first sentence"
        " is the hook and must create curiosity in under 2 seconds. Short punchy sentences."
        " Build to a payoff. Last line invites a comment. No emojis, hashtags, stage directions"
        " or headings.\n"
        "- search_terms: 6-8 short English stock-footage search terms (1-3 words each), in"
        " the order the visuals should appear.\n"
        "- title: max 70 characters, curiosity-driven, no clickbait lies, no hashtags.\n"
        "- description: 2-3 engaging lines plus one call to subscribe. No hashtags here.\n"
        "- hashtags: 3-5, the first must be #shorts.\n"
        "- tags: 10-15 search keywords.\n"
        "- why: one sentence in Turkish explaining why this video should grow the channel."
    )
    plan = llm.json(system, prompt, PLAN_SCHEMA)
    plan["source"] = "owner" if manual else ("trend" if brief["fastest_growing_shorts_now"] else "strategy")
    if manual:
        db.execute("UPDATE topics_queue SET used=1 WHERE id=?", (manual["id"],))
    return plan


def finalize_metadata(plan: dict) -> dict:
    """Clean title/description/tags so YouTube accepts them."""
    clean = lambda t: re.sub(r"[<>]", "", t or "").strip()
    title = clean(plan["title"]).replace("#shorts", "").replace("#Shorts", "").strip()
    if len(title) + 8 <= 100:
        title = f"{title} #Shorts"
    title = title[:100]

    tags_raw = [re.sub(r"[^\w #]", "", h).strip() for h in plan.get("hashtags", [])]
    hashtags = ["#" + h.lstrip("#").replace(" ", "") for h in tags_raw if h.lstrip("#")]
    if "#shorts" not in [h.lower() for h in hashtags]:
        hashtags.insert(0, "#shorts")
    description = "\n\n".join(p for p in [clean(plan.get("description")), " ".join(hashtags[:5])] if p)
    description = description[:4900]

    tags, total = [], 0
    for t in list(plan.get("tags", [])) + [h.lstrip("#") for h in hashtags]:
        t = re.sub(r"[^\w ]", "", t).strip()
        if t and t.lower() not in {x.lower() for x in tags} and total + len(t) < 450:
            tags.append(t)
            total += len(t) + 1
    return {"title": title, "description": description, "tags": tags}


# ---------------------------------------------------------------- trends
def analyze_trends(llm: LLM, cfg: dict) -> dict:
    trends = _latest_trends(40)
    if not trends:
        raise RuntimeError("No trend data yet. Run a trend scan first.")
    system = "You are a YouTube Shorts trend analyst. Write the Turkish fields in Turkish."
    prompt = (
        f"Our niche: {cfg['channel']['niche']}\n"
        "These Shorts are growing fastest right now (views_per_hour is the growth speed):\n"
        f"{json.dumps(trends, ensure_ascii=False)}\n\n"
        "Find the patterns. hot_themes: 3-6 themes (theme name in English). title_patterns:"
        " 3-6 reusable English title formulas. topic_ideas: 10 original English video topics"
        " for OUR niche that ride these trends. summary_tr: 3-4 sentences in Turkish."
    )
    insights = llm.json(system, prompt, TREND_SCHEMA)
    insights["analyzed_at"] = time.time()
    db.kv_set("trend_insights", insights)
    body = _trend_markdown(insights, trends)
    db.add_report("trend", "Trend analizi", body, insights)
    return insights


def _trend_markdown(ins: dict, trends: list[dict]) -> str:
    lines = [ins["summary_tr"], "", "Yükselen temalar:"]
    for t in ins["hot_themes"]:
        lines.append(f"  • {t['theme']}: {t['why_tr']}")
    lines += ["", "Başlık kalıpları:"] + [f"  • {p}" for p in ins["title_patterns"]]
    lines += ["", "Bizim için video fikirleri:"] + [f"  • {p}" for p in ins["topic_ideas"]]
    lines += ["", "En hızlı büyüyen 10 Short:"]
    for t in trends[:10]:
        lines.append(f"  • {t['title']}  ({_tr(t['views'])} izlenme, saatte {_tr(t['views_per_hour'])})")
    return "\n".join(lines)


# ---------------------------------------------------------------- report
def daily_report(llm: LLM, cfg: dict, channel: dict | None) -> dict:
    perf = performance_table(30)
    if not perf:
        raise RuntimeError("No uploaded videos to analyse yet.")
    since = time.time() - 3 * 86400
    comments = db.query(
        "SELECT c.text, c.likes, v.title FROM comments c JOIN videos v ON v.youtube_id=c.youtube_id "
        "WHERE c.fetched_at>=? ORDER BY c.likes DESC LIMIT 60", (since,))
    previous = db.kv_get("strategy", {})
    insights = db.kv_get("trend_insights", {})

    system = (
        "You are a data-driven YouTube Shorts growth coach. You study the channel's numbers"
        " and comments, explain them simply to the owner in Turkish, and update the content"
        " strategy (strategy fields in English) so the next videos perform better."
        " Base every claim on the data provided."
    )
    prompt = (
        f"Channel: {json.dumps(channel or {}, ensure_ascii=False)}\n"
        f"Niche: {cfg['channel']['niche']}\n\n"
        "Our videos from the last 30 days (avg_view_pct = how much of the video people watch;"
        " for Shorts above 70% is strong; views_per_hour = growth speed):\n"
        f"{json.dumps(perf, ensure_ascii=False, default=str)}\n\n"
        f"Recent viewer comments:\n{json.dumps(comments, ensure_ascii=False)}\n\n"
        f"Current trend insights: {json.dumps(insights.get('hot_themes', []), ensure_ascii=False)}\n\n"
        f"Previous strategy: {json.dumps(previous, ensure_ascii=False)}\n\n"
        "Write the report. Compare winners vs losers (topic, hook, title). Keep what works,"
        " drop what doesn't, and propose one small experiment for tomorrow. viewer_requests:"
        " topics viewers asked for in comments (English). actions_tr: 3-5 concrete steps."
    )
    rep = llm.json(system, prompt, REPORT_SCHEMA)
    rep["strategy"]["updated_at"] = dt.datetime.now().isoformat(timespec="minutes")
    db.kv_set("strategy", rep["strategy"])
    for req in rep["strategy"].get("viewer_requests", [])[:5]:
        if not db.one("SELECT id FROM topics_queue WHERE lower(topic)=lower(?)", (req,)):
            db.execute("INSERT INTO topics_queue(topic,source,added_at) VALUES(?,?,?)",
                       (req, "comment", time.time()))
    db.add_report("daily", rep["headline_tr"], _report_markdown(rep, perf, channel), rep)
    return rep


def _report_markdown(rep: dict, perf: list[dict], channel: dict | None) -> str:
    total_views = sum(r.get("views") or 0 for r in perf)
    lines = []
    if channel:
        lines.append(f"Kanal: {channel.get('title')} · {_tr(channel.get('subscribers'))} abone · "
                     f"{_tr(channel.get('views'))} toplam izlenme")
    lines += [f"Son 30 gün: {len(perf)} video, {_tr(total_views)} izlenme", "",
              rep["summary_tr"], "", "İyi gidenler:"]
    lines += [f"  ✓ {w}" for w in rep["wins_tr"]]
    lines += ["", "Sorunlar:"] + [f"  ✗ {p}" for p in rep["problems_tr"]]
    lines += ["", "İzleyiciler ne diyor:", rep["audience_voice_tr"]]
    lines += ["", "Yapılacaklar:"] + [f"  → {a}" for a in rep["actions_tr"]]
    s = rep["strategy"]
    lines += ["", "Güncellenen strateji (bundan sonraki videolar buna göre üretilecek):",
              "  Odak: " + ", ".join(s["focus_themes"]),
              "  Kaçın: " + ", ".join(s["avoid_themes"]),
              "  Kanca tarzı: " + "; ".join(s["hook_styles"]),
              "  Deney: " + s["next_experiment"]]
    return "\n".join(lines)
