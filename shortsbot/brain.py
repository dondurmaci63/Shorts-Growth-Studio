"""The 'brain': plans each video and learns from results.

* plan_video     -> topic, script, stock-footage terms, title, description, tags
* analyze_trends -> what is growing fastest on YouTube Shorts right now
* daily_report   -> how our videos did, what viewers say, updated strategy

Videos are written in the channel's content language. Reports for the owner
are written in the app's interface language.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import time

from . import languages
from .db import DB
from .i18n import LANGUAGE_NAMES_EN, num, t
from .llm import LLM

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
        "summary": {"type": "string"},
        "hot_themes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "theme": {"type": "string"},
                    "why": {"type": "string"},
                    "example_titles": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["theme", "why", "example_titles"],
                "additionalProperties": False,
            },
        },
        "title_patterns": {"type": "array", "items": {"type": "string"}},
        "topic_ideas": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["summary", "hot_themes", "title_patterns", "topic_ideas"],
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
        "headline": {"type": "string"},
        "summary": {"type": "string"},
        "wins": {"type": "array", "items": {"type": "string"}},
        "problems": {"type": "array", "items": {"type": "string"}},
        "audience_voice": {"type": "string"},
        "actions": {"type": "array", "items": {"type": "string"}},
        "strategy": {
            "type": "object",
            "properties": STRATEGY_PROPS,
            "required": list(STRATEGY_PROPS),
            "additionalProperties": False,
        },
    },
    "required": ["headline", "summary", "wins", "problems", "audience_voice", "actions", "strategy"],
    "additionalProperties": False,
}


def _content_lang_name(ch: dict) -> str:
    return LANGUAGE_NAMES_EN.get(ch.get("content_language", "en"), "English")


# ---------------------------------------------------------------- context
def latest_trends(d: DB, limit: int = 25) -> list[dict]:
    last = d.one("SELECT MAX(scanned_at) AS t FROM trends")
    if not last or not last["t"]:
        return []
    return d.query(
        "SELECT title, channel, views, views_per_hour, age_hours, query FROM trends "
        "WHERE scanned_at=? ORDER BY views_per_hour DESC LIMIT ?", (last["t"], limit))


def performance_table(d: DB, days: int = 30) -> list[dict]:
    since = time.time() - days * 86400
    rows = d.query(
        "SELECT youtube_id, title, topic, angle, hook, uploaded_at FROM videos "
        "WHERE status='uploaded' AND uploaded_at>=? ORDER BY uploaded_at DESC", (since,))
    for r in rows:
        s = d.one("SELECT * FROM stats WHERE youtube_id=? ORDER BY taken_at DESC LIMIT 1",
                  (r["youtube_id"],)) or {}
        r["hours_live"] = round((time.time() - (r["uploaded_at"] or time.time())) / 3600, 1)
        for k in ("views", "likes", "comments", "avg_view_duration", "avg_view_pct", "subs_gained"):
            r[k] = s.get(k)
        views = r.get("views") or 0
        r["views_per_hour"] = round(views / max(r["hours_live"], 1), 1)
        r["like_rate_pct"] = round(100 * (r.get("likes") or 0) / views, 2) if views else None
    return rows


def _own_highlights(d: DB) -> dict:
    rows = [r for r in performance_table(d, 30) if r.get("views") is not None and r["hours_live"] >= 24]
    rows.sort(key=lambda r: r["views"] or 0, reverse=True)

    def pick(rs):
        return [{"title": r["title"], "views": r["views"], "avg_view_pct": r["avg_view_pct"],
                 "hook": r["hook"]} for r in rs]
    return {"best": pick(rows[:5]), "worst": pick(rows[-5:] if len(rows) > 5 else [])}


def _recent_topics(d: DB, n: int = 80) -> list[str]:
    return [r["topic"] for r in d.query("SELECT topic FROM videos ORDER BY id DESC LIMIT ?", (n,))]


# ------------------------------------------------------------------ plan
def plan_video(llm: LLM, ch: dict, d: DB, report_lang: str) -> dict:
    lang_name = _content_lang_name(ch)
    lo, hi, secs = languages.LENGTHS.get(ch.get("video_length", "medium"), languages.LENGTHS["medium"])
    strategy = d.kv_get("strategy", {})
    insights = d.kv_get("trend_insights", {})
    manual = d.one("SELECT * FROM topics_queue WHERE used=0 ORDER BY id LIMIT 1")

    system = (
        f"You are the head of content for a fast-growing YouTube Shorts channel that publishes in "
        f"{lang_name}. The channel ONLY covers this niche: \"{ch['niche']}\". Never plan a video "
        "outside the niche, even if something else is trending. You plan ONE short that maximises "
        "retention, shares and subscriber growth. Facts must be accurate and safe; never invent "
        "statistics. Never copy another creator's title or script; use trends only as inspiration."
    )
    brief = {
        "channel_niche": ch["niche"],
        "target_audience": ch["audience"],
        "content_language": lang_name,
        "fastest_growing_shorts_now": latest_trends(d, 20),
        "trend_insights": {k: insights.get(k) for k in ("hot_themes", "title_patterns", "topic_ideas")},
        "our_strategy_learned_from_data": strategy,
        "our_best_and_worst_videos": _own_highlights(d),
        "topics_already_used_do_not_repeat": _recent_topics(d),
    }
    if manual:
        brief["owner_requested_topic_use_this"] = manual["topic"]

    prompt = (
        "Plan the next YouTube Short.\n\n"
        f"DATA:\n{json.dumps(brief, ensure_ascii=False, default=str)}\n\n"
        "RULES:\n"
        f"- Write topic, angle, hook, script, title, description, hashtags and tags in {lang_name}.\n"
        "- Pick a topic inside the niche that rides a current trend or a proven winner from our"
        " data; prefer viewer requests when available.\n"
        f"- script: spoken narration only, {lo}-{hi} words ({secs} seconds). The first sentence is"
        " the hook and must create curiosity in under 2 seconds. Short punchy sentences. Build to"
        " a payoff. Last line invites a comment. No emojis, hashtags, stage directions or headings.\n"
        "- search_terms: 6-8 short ENGLISH stock-footage search terms (1-3 words each), in the"
        " order the visuals should appear.\n"
        "- title: max 70 characters, curiosity-driven, no clickbait lies, no hashtags.\n"
        "- description: 2-3 engaging lines plus one call to subscribe. No hashtags here.\n"
        "- hashtags: 3-5, the first must be #shorts.\n"
        "- tags: 10-15 search keywords.\n"
        f"- why: one sentence in {LANGUAGE_NAMES_EN.get(report_lang, 'English')} explaining why"
        " this video should grow the channel."
    )
    plan = llm.json(system, prompt, PLAN_SCHEMA)
    plan["source"] = "owner" if manual else ("trend" if brief["fastest_growing_shorts_now"] else "strategy")
    if manual:
        d.execute("UPDATE topics_queue SET used=1 WHERE id=?", (manual["id"],))
    return plan


def finalize_metadata(plan: dict) -> dict:
    """Clean title/description/tags so YouTube accepts them."""
    def clean(text):
        return re.sub(r"[<>]", "", text or "").strip()
    title = re.sub(r"(?i)#shorts", "", clean(plan["title"])).strip()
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
    for tag in list(plan.get("tags", [])) + [h.lstrip("#") for h in hashtags]:
        tag = re.sub(r"[^\w ]", "", tag).strip()
        if tag and tag.lower() not in {x.lower() for x in tags} and total + len(tag) < 450:
            tags.append(tag)
            total += len(tag) + 1
    return {"title": title, "description": description, "tags": tags}


# ---------------------------------------------------------------- trends
def analyze_trends(llm: LLM, ch: dict, d: DB, report_lang: str) -> dict:
    trends = latest_trends(d, 40)
    if not trends:
        raise RuntimeError("No trend data yet. Run a trend scan first.")
    rl = LANGUAGE_NAMES_EN.get(report_lang, "English")
    cl = _content_lang_name(ch)
    system = "You are a YouTube Shorts trend analyst."
    prompt = (
        f"Our niche: {ch['niche']} (we publish in {cl}).\n"
        "These Shorts are growing fastest right now (views_per_hour is the growth speed):\n"
        f"{json.dumps(trends, ensure_ascii=False)}\n\n"
        "Find the patterns that are relevant to OUR niche (ignore off-niche noise).\n"
        f"- summary: 3-4 sentences in {rl}.\n"
        f"- hot_themes: 3-6 themes; theme in {cl}, why in {rl}.\n"
        f"- title_patterns: 3-6 reusable title formulas in {cl}.\n"
        f"- topic_ideas: 10 original video topics in {cl}, inside our niche, riding these trends."
    )
    insights = llm.json(system, prompt, TREND_SCHEMA)
    insights["analyzed_at"] = time.time()
    d.kv_set("trend_insights", insights)
    d.add_report("trend", t("trend_analysis", report_lang), _trend_text(insights, trends, report_lang),
                 insights)
    return insights


def _trend_text(ins: dict, trends: list[dict], lang: str) -> str:
    lines = [ins["summary"], "", t("rep_hot_themes", lang)]
    lines += [f"  • {x['theme']}: {x['why']}" for x in ins["hot_themes"]]
    lines += ["", t("rep_title_patterns", lang)] + [f"  • {p}" for p in ins["title_patterns"]]
    lines += ["", t("rep_topic_ideas", lang)] + [f"  • {p}" for p in ins["topic_ideas"]]
    lines += ["", t("rep_top_trends", lang)]
    for x in trends[:10]:
        lines.append(f"  • {x['title']}  ({num(x['views'], lang)} {t('views', lang)}, "
                     f"{num(x['views_per_hour'], lang)}/{t('hour', lang)})")
    return "\n".join(lines)


# ---------------------------------------------------------------- report
def daily_report(llm: LLM, ch: dict, d: DB, channel_info: dict | None, report_lang: str) -> dict:
    perf = performance_table(d, 30)
    if not perf:
        raise RuntimeError("No uploaded videos to analyse yet.")
    since = time.time() - 3 * 86400
    comments = d.query(
        "SELECT c.text, c.likes, v.title FROM comments c JOIN videos v ON v.youtube_id=c.youtube_id "
        "WHERE c.fetched_at>=? ORDER BY c.likes DESC LIMIT 60", (since,))
    previous = d.kv_get("strategy", {})
    insights = d.kv_get("trend_insights", {})
    rl = LANGUAGE_NAMES_EN.get(report_lang, "English")
    cl = _content_lang_name(ch)

    system = (
        "You are a data-driven YouTube Shorts growth coach. You study the channel's numbers and"
        f" comments, explain them simply to the owner in {rl}, and update the content strategy so"
        " the next videos perform better. Base every claim on the data provided. The strategy must"
        f" stay inside the channel niche: \"{ch['niche']}\"."
    )
    prompt = (
        f"Channel: {json.dumps(channel_info or {}, ensure_ascii=False)}\n"
        f"Niche: {ch['niche']} · content language: {cl}\n\n"
        "Our videos from the last 30 days (avg_view_pct = how much of the video people watch;"
        " for Shorts above 70% is strong; views_per_hour = growth speed):\n"
        f"{json.dumps(perf, ensure_ascii=False, default=str)}\n\n"
        f"Recent viewer comments:\n{json.dumps(comments, ensure_ascii=False)}\n\n"
        f"Current trend insights: {json.dumps(insights.get('hot_themes', []), ensure_ascii=False)}\n\n"
        f"Previous strategy: {json.dumps(previous, ensure_ascii=False)}\n\n"
        f"Write headline, summary, wins, problems, audience_voice and actions in {rl}."
        f" Write the strategy fields in {cl}. Compare winners vs losers (topic, hook, title)."
        " Keep what works, drop what doesn't, and propose one small experiment for tomorrow."
        " viewer_requests: in-niche topics viewers asked for in comments. actions: 3-5 concrete steps."
    )
    rep = llm.json(system, prompt, REPORT_SCHEMA)
    rep["strategy"]["updated_at"] = dt.datetime.now().isoformat(timespec="minutes")
    d.kv_set("strategy", rep["strategy"])
    for req in rep["strategy"].get("viewer_requests", [])[:5]:
        if not d.one("SELECT id FROM topics_queue WHERE lower(topic)=lower(?)", (req,)):
            d.execute("INSERT INTO topics_queue(topic,source,added_at) VALUES(?,?,?)",
                      (req, "comment", time.time()))
    d.add_report("daily", rep["headline"], _report_text(rep, perf, channel_info, report_lang), rep)
    return rep


def _report_text(rep: dict, perf: list[dict], channel: dict | None, lang: str) -> str:
    total_views = sum(r.get("views") or 0 for r in perf)
    lines = []
    if channel:
        lines.append(f"{channel.get('title')} · {num(channel.get('subscribers'), lang)} {t('subscribers', lang)}"
                     f" · {num(channel.get('views'), lang)} {t('views', lang)}")
    lines += [t("rep_last30", lang).format(n=len(perf), views=num(total_views, lang)), "",
              rep["summary"], "", t("rep_wins", lang)]
    lines += [f"  ✓ {w}" for w in rep["wins"]]
    lines += ["", t("rep_problems", lang)] + [f"  ✗ {p}" for p in rep["problems"]]
    lines += ["", t("rep_audience", lang), rep["audience_voice"]]
    lines += ["", t("rep_actions", lang)] + [f"  → {a}" for a in rep["actions"]]
    s = rep["strategy"]
    lines += ["", t("rep_strategy", lang),
              f"  {t('rep_focus', lang)}: " + ", ".join(s["focus_themes"]),
              f"  {t('rep_avoid', lang)}: " + ", ".join(s["avoid_themes"]),
              f"  {t('rep_hooks', lang)}: " + "; ".join(s["hook_styles"]),
              f"  {t('rep_experiment', lang)}: " + s["next_experiment"]]
    return "\n".join(lines)
