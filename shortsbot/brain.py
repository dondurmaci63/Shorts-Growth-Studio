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
        "SELECT youtube_id, title, topic, angle, hook, format, uploaded_at FROM videos "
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
        return table(rs, ["title", "hook", "views", "avg_view_pct"], {"title": 70, "hook": 70})
    return {"best": pick(rows[:4]), "worst": pick(rows[-4:] if len(rows) > 4 else [])}



# ---------------------------------------------------------------- compact data
# The AI gets small, pre-aggregated tables instead of raw JSON: the same facts in
# a fraction of the tokens (cheaper, faster, fewer quota errors).
def _cut(text, n: int = 90) -> str:
    text = re.sub(r"\s+", " ", str(text or "")).strip().replace("|", "/")
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def _val(v):
    if v is None:
        return "-"
    if isinstance(v, float):
        return f"{v:.0f}" if abs(v) >= 100 else f"{v:.1f}".rstrip("0").rstrip(".")
    return v


def table(rows: list[dict], cols: list[str], widths: dict | None = None) -> str:
    """rows -> 'a|b|c' text table with one header line (no repeated JSON keys)."""
    widths = widths or {}
    out = ["|".join(cols)]
    for r in rows:
        out.append("|".join(_cut(_val(r.get(c)), widths.get(c, 60)) for c in cols))
    return "\n".join(out)


def _avg(vals) -> float | None:
    vals = [v for v in vals if v is not None]
    return round(sum(vals) / len(vals), 1) if vals else None


def perf_digest(perf: list[dict]) -> str:
    """Totals, per-format averages, and the best and worst videos only."""
    if not perf:
        return "no videos"
    rows = [r for r in perf if r.get("views") is not None]
    total = sum(r["views"] or 0 for r in rows)
    lines = [f"videos={len(perf)} with_stats={len(rows)} total_views={total} "
             f"avg_views={_avg([r['views'] for r in rows])} "
             f"avg_watch_pct={_avg([r.get('avg_view_pct') for r in rows])} "
             f"avg_like_rate={_avg([r.get('like_rate_pct') for r in rows])} "
             f"subs_gained={sum(r.get('subs_gained') or 0 for r in rows)}"]
    by_fmt: dict[str, list] = {}
    for r in rows:
        by_fmt.setdefault(r.get("format") or "?", []).append(r)
    if len(by_fmt) > 1:
        lines.append("by_format: " + "; ".join(
            f"{k} n={len(v)} views={_avg([x['views'] for x in v])} watch={_avg([x.get('avg_view_pct') for x in v])}"
            for k, v in sorted(by_fmt.items(), key=lambda kv: -(_avg([x['views'] for x in kv[1]]) or 0))))
    rows.sort(key=lambda r: r.get("views_per_hour") or 0, reverse=True)
    cols = ["title", "hook", "views", "views_per_hour", "avg_view_pct", "like_rate_pct", "hours_live"]
    w = {"title": 70, "hook": 70}
    if len(rows) <= 10:
        lines += ["videos (best first):", table(rows, cols, w)]
    else:
        lines += ["best 5:", table(rows[:5], cols, w), "worst 5:", table(rows[-5:], cols, w)]
    return "\n".join(lines)


def comments_digest(comments: list[dict], limit: int = 30) -> str:
    """Most-liked unique comments, trimmed, grouped by video."""
    seen, by_video = set(), {}
    for c in comments:
        txt = _cut(c.get("text"), 140)
        key = _norm(txt)[:60]
        if len(key) < 3 or key in seen:
            continue
        seen.add(key)
        by_video.setdefault(_cut(c.get("title"), 50), []).append(
            txt + (f" (+{c['likes']})" if c.get("likes") else ""))
        if len(seen) >= limit:
            break
    if not by_video:
        return "no comments yet"
    return "\n".join(f"[{v}] " + " · ".join(items) for v, items in by_video.items())


def _compact_strategy(strategy: dict) -> dict:
    return {k: v for k, v in (strategy or {}).items() if v and k != "updated_at"}

def _recent_topics(d: DB, n: int = 80) -> list[str]:
    return [r["topic"] for r in d.query("SELECT topic FROM videos ORDER BY id DESC LIMIT ?", (n,))]


# Rotating formats keep the channel from looking mass-produced (YouTube's "repetitive
# content" policy) and let the strategy learn which format works best.
FORMATS = {
    "list": "3 quick, surprising points in a row, each one stronger than the last",
    "myth_vs_fact": "state a popular belief, then reveal what is actually true and why",
    "question": "open with a question viewers can't answer, then answer it step by step",
    "story": "a short true story or real event with a twist at the end",
    "comparison": "compare two things people confuse or argue about, then give a clear winner",
    "how_to": "one practical tip or trick the viewer can try today, shown in steps",
    "did_you_know": "one mind-blowing fact explained so it really sinks in",
    "countdown": "a mini countdown (3, 2, 1) ending on the most surprising item",
}


def pick_format(d: DB) -> str:
    """The format used least recently (new formats first)."""
    recent = d.kv_get("recent_formats", []) or []
    unused = [f for f in FORMATS if f not in recent]
    if unused:
        return unused[0]
    last_use = {f: max(i for i, x in enumerate(recent) if x == f) for f in FORMATS}
    return min(FORMATS, key=lambda f: last_use[f])


def remember_format(d: DB, fmt: str) -> None:
    recent = (d.kv_get("recent_formats", []) or []) + [fmt]
    d.kv_set("recent_formats", recent[-20:])


def _norm(text: str) -> str:
    return re.sub(r"[^\w ]+", " ", (text or "").lower()).strip()


def too_similar(plan: dict, d: DB, threshold: float = 0.78) -> str | None:
    """Return the earlier topic/title this plan repeats, if any."""
    import difflib
    new = [_norm(plan.get("topic")), _norm(plan.get("title"))]
    for r in d.query("SELECT topic, title FROM videos WHERE status != 'failed' ORDER BY id DESC LIMIT 60"):
        for old in (_norm(r["topic"]), _norm(r["title"])):
            if not old:
                continue
            for n in new:
                if n and difflib.SequenceMatcher(None, n, old).ratio() >= threshold:
                    return r["topic"] or r["title"]
    return None


def _recent_hooks(d: DB, n: int = 12) -> list[str]:
    return [r["hook"] for r in d.query("SELECT hook FROM videos WHERE hook IS NOT NULL ORDER BY id DESC LIMIT ?",
                                       (n,)) if r["hook"]]


FACT_SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["ok", "fixed", "risky"]},
        "issues": {"type": "array", "items": {"type": "string"}},
        "script": {"type": "string"},
        "title": {"type": "string"},
    },
    "required": ["verdict", "issues", "script", "title"],
    "additionalProperties": False,
}


def fact_check(llm: LLM, ch: dict, plan: dict) -> dict:
    """Second pass: an editor checks every claim and fixes or flags the script."""
    lang_name = _content_lang_name(ch)
    system = ("You are a strict fact-checking editor for a YouTube Shorts channel. You protect the "
              "channel from misinformation strikes and from content that breaks YouTube's rules.")
    prompt = (
        f"Check this Short (language: {lang_name}).\n\nTITLE: {plan['title']}\n\nSCRIPT:\n{plan['script']}\n\n"
        "Go through every factual claim, number and name.\n"
        "- verdict 'ok': everything is accurate and safe. Return script and title unchanged.\n"
        "- verdict 'fixed': you corrected or softened claims (e.g. 'about', 'scientists think'). Return"
        " the corrected script and title, same language, same length and style, hook kept.\n"
        "- verdict 'risky': the core idea is false, unverifiable, medical/financial advice, dangerous,"
        " or misleading clickbait. Return the original text.\n"
        "issues: short notes on what you changed or why it is risky (empty list if ok)."
    )
    try:
        res = llm.json(system, prompt, FACT_SCHEMA, max_tokens=8000)
    except Exception as e:  # never block publishing just because the checker failed
        return {"verdict": "unchecked", "issues": [str(e)[:200]], "script": plan["script"], "title": plan["title"]}
    if res.get("verdict") not in ("ok", "fixed", "risky"):  # odd answer: treat as not checked
        return {"verdict": "unchecked", "issues": ["checker gave no verdict"], "script": plan["script"],
                "title": plan["title"]}
    res["issues"] = [str(x) for x in res.get("issues") or []]
    if res.get("verdict") == "fixed":
        words = len((res.get("script") or "").split())
        if words < len(plan["script"].split()) * 0.6:  # a broken rewrite: keep the original
            res["script"] = plan["script"]
    return res


# ------------------------------------------------------------------ plan
def plan_video(llm: LLM, ch: dict, d: DB, report_lang: str, avoid: str | None = None) -> dict:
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
        "fastest_growing_shorts_now": table(latest_trends(d, 12), ["title", "views_per_hour"],
                                            {"title": 80}),
        "trend_insights": {
            "hot_themes": [x.get("theme") for x in insights.get("hot_themes") or []],
            "title_patterns": insights.get("title_patterns"),
            "topic_ideas": insights.get("topic_ideas"),
        },
        "our_strategy_learned_from_data": _compact_strategy(strategy),
        "our_best_and_worst_videos": _own_highlights(d),
        "topics_already_used_do_not_repeat": [_cut(x, 60) for x in _recent_topics(d, 50)],
        "recent_hooks_do_not_reuse_their_openings": _recent_hooks(d),
    }
    fmt = pick_format(d)
    brief["video_format_for_this_short"] = f"{fmt}: {FORMATS[fmt]}"
    if avoid:
        brief["too_close_to_an_old_video_pick_something_clearly_different_from"] = avoid
    if manual:
        brief["owner_requested_topic_use_this"] = manual["topic"]

    prompt = (
        "Plan the next YouTube Short.\n\n"
        f"DATA:\n{json.dumps(brief, ensure_ascii=False, default=str, separators=(",", ":"))}\n\n"
        "RULES:\n"
        f"- Write topic, angle, hook, script, title, description, hashtags and tags in {lang_name}.\n"
        "- Pick a topic inside the niche that rides a current trend or a proven winner from our"
        " data; prefer viewer requests when available.\n"
        "- Use the given video_format. The topic, angle and hook must be clearly different from"
        " our earlier videos (no re-runs, no template feel): original value in every Short.\n"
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
    plan["format"] = fmt
    plan["source"] = "owner" if manual else ("trend" if insights or latest_trends(d, 1) else "strategy")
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
        "These Shorts are growing fastest right now (vph = views per hour, the growth speed):\n"
        f"{table([dict(x, vph=x['views_per_hour']) for x in trends], ['title', 'vph', 'views'], {'title': 90})}\n\n"
        "Find the patterns that are relevant to OUR niche (ignore off-niche noise).\n"
        "Be brief: short phrases, no filler.\n"
        f"- summary: 2-3 short sentences in {rl}.\n"
        f"- hot_themes: 3-5 themes; theme in {cl}, why in {rl} (one short sentence).\n"
        f"- title_patterns: 3-5 reusable title formulas in {cl}.\n"
        f"- topic_ideas: 8 original video topics in {cl}, inside our niche, riding these trends."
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
        "WHERE c.fetched_at>=? ORDER BY c.likes DESC LIMIT 80", (since,))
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
        f"Channel: {_channel_line(channel_info)}\n"
        f"Niche: {ch['niche']} · content language: {cl}\n\n"
        "Our last 30 days (avg_view_pct = share of the video watched, above 70 is strong for"
        " Shorts; views_per_hour = growth speed):\n"
        f"{perf_digest(perf)}\n\n"
        f"Top viewer comments:\n{comments_digest(comments)}\n\n"
        "Current hot themes: "
        f"{', '.join(x.get('theme', '') for x in insights.get('hot_themes') or []) or '-'}\n\n"
        f"Previous strategy: {json.dumps(_compact_strategy(previous), ensure_ascii=False, separators=(",", ":"))}\n\n"
        f"Write headline, summary, wins, problems, audience_voice and actions in {rl}."
        f" Write the strategy fields in {cl}. Compare winners vs losers (topic, hook, title, format)."
        " Keep what works, drop what doesn't, and propose one small experiment for tomorrow."
        " Be concise: headline under 10 words, summary 2-3 short sentences, wins and problems"
        " at most 3 short items each, audience_voice 1-2 sentences, actions exactly 3 short steps,"
        " each strategy list at most 4 short items."
        " viewer_requests: in-niche topics viewers asked for in comments (may be empty)."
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


def _channel_line(info: dict | None) -> str:
    if not info:
        return "-"
    return (f"{_cut(info.get('title'), 60)} · subscribers={info.get('subscribers')} · "
            f"views={info.get('views')} · videos={info.get('videos')}")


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
