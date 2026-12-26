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

from . import figures, hooks, languages, policy, safety, style, trends, visuals
from .db import DB
from .i18n import LANGUAGE_NAMES_EN, num, t
from .llm import LLM

# ---------------------------------------------------------------- schemas
PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "topic": {"type": "string"},
        "angle": {"type": "string"},
        "format": {"type": "string"},
        "hook": {"type": "string"},
        "script": {"type": "string"},
        "search_terms": {"type": "array", "items": {"type": "string"}},
        "title": {"type": "string"},
        "description": {"type": "string"},
        "hashtags": {"type": "array", "items": {"type": "string"}},
        "tags": {"type": "array", "items": {"type": "string"}},
        "why": {"type": "string"},
        "backup_terms": {"type": "array", "items": {"type": "string"}},
        "comment_question": {"type": "string"},
        "series": {"type": "string"},
        "part": {"type": "integer"},
        "hook_text": {"type": "string"},
        "title_b": {"type": "string"},
        "sensitive": {"type": "string", "enum": ["none", "health", "finance", "legal", "news"]},
        "hooks": {"type": "array", "items": {"type": "string"}},
        "visual_style": {"type": "string", "enum": list(visuals.STYLES)},
        "scenes": visuals.SCENES_SCHEMA,
        "emphasis": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"word": {"type": "string"}, "emoji": {"type": "string"},
                               "sfx": {"type": "string", "enum": ["none", "pop", "ding", "whoosh", "boom", "rise", "click"]}},
                "required": ["word", "emoji", "sfx"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["topic", "angle", "format", "hook", "script", "search_terms", "title",
                 "description", "hashtags", "tags", "why", "backup_terms", "comment_question",
                 "series", "part", "hook_text", "emphasis", "title_b", "sensitive", "hooks", "visual_style", "scenes"],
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
        "success_formula": {"type": "string"},
    },
    "required": ["summary", "hot_themes", "title_patterns", "topic_ideas", "success_formula"],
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
        "category_formula": {"type": "string"},
        "monetization": {"type": "string"},
        "strategy": {
            "type": "object",
            "properties": STRATEGY_PROPS,
            "required": list(STRATEGY_PROPS),
            "additionalProperties": False,
        },
    },
    "required": ["headline", "summary", "wins", "problems", "audience_voice", "actions",
                 "category_formula", "monetization", "strategy"],
    "additionalProperties": False,
}


def _content_lang_name(ch: dict) -> str:
    return languages.for_ai(ch)


# ---------------------------------------------------------------- context
def latest_trends(d: DB, limit: int = 25) -> list[dict]:
    last = d.one("SELECT MAX(scanned_at) AS t FROM trends")
    if not last or not last["t"]:
        return []
    return d.query(
        "SELECT youtube_id, title, channel, views, views_per_hour, age_hours, multiple, score FROM trends "
        "WHERE scanned_at=? ORDER BY COALESCE(score,0) DESC, views_per_hour DESC LIMIT ?", (last["t"], limit))


PUBLIC_SQL = "v.status='uploaded' AND COALESCE(v.yt_state,'public')='public'"


def _ts(iso: str | None) -> float | None:
    if not iso:
        return None
    try:
        return dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def performance_table(d: DB, days: int = 30, kind: str = "short") -> list[dict]:
    """Public videos only (private and still-scheduled ones are not analysed), one query.

    Hours live count from the moment the video went public (the planned time for scheduled uploads).
    """
    since = time.time() - days * 86400
    kinds = ("short", "teaser", "clip", "news") if kind == "short" else (kind,)
    rows = d.query(
        "SELECT v.youtube_id, v.title, v.topic, v.angle, v.hook, v.format, v.uploaded_at, v.yt_publish_at, "
        "v.kind, s.views, s.likes, s.comments, s.avg_view_duration, s.avg_view_pct, s.subs_gained "
        "FROM videos v LEFT JOIN stats s ON s.rowid = (SELECT rowid FROM stats WHERE youtube_id=v.youtube_id "
        "ORDER BY taken_at DESC LIMIT 1) "
        f"WHERE {PUBLIC_SQL} AND v.uploaded_at>=? AND COALESCE(v.kind,'short') IN ({','.join('?' * len(kinds))}) "
        "ORDER BY v.uploaded_at DESC", (since, *kinds))
    now = time.time()
    for r in rows:
        live_at = _ts(r.pop("yt_publish_at", None)) or r["uploaded_at"] or now
        r["live_at"] = live_at
        r["hours_live"] = round(max(0.0, now - live_at) / 3600, 1)
        views = r.get("views") or 0
        r["views_per_hour"] = round(views / max(r["hours_live"], 1), 1)
        r["like_rate_pct"] = round(100 * (r.get("likes") or 0) / views, 2) if views else None
    return rows


def _own_highlights(d: DB) -> dict:
    rows = [r for r in performance_table(d, 30) if r.get("views") is not None and r["hours_live"] >= 24]
    if len(rows) < figures.MIN_GROUP:
        return {}  # too few to call anything a winner or a loser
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


def format_choices(d: DB) -> list[str]:
    """Formats the next video may use: all but the last two."""
    recent = (d.kv_get("recent_formats", []) or [])[-2:]
    return [f for f in FORMATS if f not in recent]


def _formats_that_worked(d: DB) -> str:
    from . import analytics
    rows = [r for r in analytics.compare(d, "format") if r["enough"]]
    return ", ".join(f"{r['group']} {r['views_48h']}" for r in rows) if len(rows) > 1 else ""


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


def worn_title_words(ch: dict, d: DB, n: int = 10, times: int = 3) -> list[str]:
    """Words that open or fill too many of the last titles ("Secret", "Why"); the niche's own words are fine."""
    niche = {trends.stem(w) for w in trends.words(f"{ch.get('niche', '')} {ch.get('name', '')}")}
    count: dict[str, int] = {}
    for r in d.query("SELECT title FROM videos WHERE title != '' AND status NOT IN ('failed','cancelled') "
                     "ORDER BY id DESC LIMIT ?", (n,)):
        for w in set(_norm(r["title"]).split()):
            telling = w in ("why", "how", "what", "best", "top") or trends.words(w)
            if telling and len(w) > 2 and trends.stem(w) not in niche:
                count[w] = count.get(w, 0) + 1
    return sorted((w for w, c in count.items() if c >= times), key=lambda w: (-count[w], w))


def near_recent(plan: dict, ch: dict, d: DB, n: int = 12) -> str | None:
    """One of the last videos about the same main thing (not a repeat, but too soon for another one)."""
    if plan.get("series"):
        return None
    return trends.near(plan, d.query("SELECT topic, title FROM videos WHERE status NOT IN ('failed','cancelled') "
                                     "ORDER BY id DESC LIMIT ?", (n,)), f"{ch.get('niche', '')} {ch.get('name', '')}")


def too_similar(plan: dict, d: DB, threshold: float = 0.78, skip: int = 0, made_only: bool = False) -> str | None:
    """Return the earlier topic/title this plan repeats, if any."""
    import difflib
    only = "status IN ('uploaded','ready','review')" if made_only else "status NOT IN ('failed','cancelled')"
    if not plan.get("series"):  # a planned follow-up is about the same subject on purpose
        same = trends.repeats(plan, d.query(f"SELECT topic, title FROM videos WHERE {only} AND id != ? "
                                            "ORDER BY id DESC LIMIT 200", (skip,)))
        if same:
            return same
    new = [_norm(plan.get("topic")), _norm(plan.get("title"))]
    for r in d.query(f"SELECT topic, title FROM videos WHERE {only} AND id != ? ORDER BY id DESC LIMIT 200", (skip,)):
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


# ---------------------------------------------------------------- persona
ENERGY_STYLE = {
    "calm": "calm, clear and reassuring; steady pace, no shouting",
    "balanced": "friendly and confident, natural conversational energy",
    "lively": "energetic and excited: punchy lines, rhetorical questions, talks straight to 'you', "
              "real enthusiasm, short exclamations (never cringe or fake)",
}


def persona_text(ch: dict) -> str:
    """How the channel's host sounds. The same in every video, so the channel feels like one person."""
    name = (ch.get("host_name") or "").strip()
    who = f"the channel's host, {name}" if name else "the channel's host"
    gender = {"male": "a man", "female": "a woman"}.get(ch.get("voice_gender"), "a person")
    parts = [f"You write as {who} ({gender}). Personality: {ch.get('host_personality') or 'warm and curious'}.",
             f"Delivery: {ENERGY_STYLE.get(ch.get('voice_energy'), ENERGY_STYLE['lively'])}.",
             "Keep the same voice, humour and catchphrases in every video so viewers recognise the host."]
    if ch.get("host_signoff"):
        parts.append(f"End every script with the host's sign-off: \"{ch['host_signoff']}\".")
    return " ".join(parts)


def host_memory(d: DB, n: int = 6) -> str:
    """Our last videos in one compact table, so the host can refer back to them naturally."""
    rows = d.query("SELECT v.title, v.topic, v.series, v.part, "
                   "(SELECT views FROM stats s WHERE s.youtube_id=v.youtube_id ORDER BY taken_at DESC LIMIT 1) "
                   "AS views FROM videos v WHERE v.status IN ('uploaded','review','ready') "
                   "ORDER BY v.id DESC LIMIT ?", (n,))
    return table(rows, ["topic", "views"], {"topic": 70}) if rows else "-"


def series_candidates(d: DB) -> list[str]:
    """Videos that clearly beat the channel average and have no follow-up yet (for 'Part 2')."""
    last_series = d.one("SELECT id FROM videos WHERE part >= 2 ORDER BY id DESC LIMIT 1")
    newest = d.one("SELECT MAX(id) AS m FROM videos")
    if last_series and newest and (newest["m"] or 0) - last_series["id"] < 4:
        return []  # at most one follow-up every few videos
    perf = [r for r in performance_table(d, 30) if r.get("views") is not None and r["hours_live"] >= 24]
    if len(perf) < 4:
        return []
    avg = sum(r["views"] for r in perf) / len(perf)
    done = {(r["series"] or "").lower() for r in d.query("SELECT series FROM videos WHERE series != ''")}
    return [r["title"] for r in sorted(perf, key=lambda r: -r["views"])
            if r["views"] >= 1.5 * avg and (r["title"] or "").lower() not in done][:3]


# ---------------------------------------------------------------- SEO
def _hashtags_in(text: str) -> list[str]:
    return [h.lower() for h in re.findall(r"#(\w{2,40})", text or "", re.UNICODE)]


def category_hashtags(d: DB, limit: int = 15) -> list[str]:
    """Most used hashtags/tags among the fastest-growing Shorts of our category (last 3 scans)."""
    scans = [r["scanned_at"] for r in d.query(
        "SELECT DISTINCT scanned_at FROM trends ORDER BY scanned_at DESC LIMIT 3")]
    if not scans:
        return []
    counts: dict[str, int] = {}
    marks = ",".join("?" * len(scans))
    for r in d.query(f"SELECT title, tags FROM trends WHERE scanned_at IN ({marks})", scans):
        words = set(_hashtags_in(r["title"])) | {t.strip().lower().replace(" ", "")
                                                 for t in (r["tags"] or "").split(",") if 1 < len(t.strip()) <= 30}
        for w in words:
            if w not in ("shorts", "short", "viral", "fyp", "trending"):
                counts[w] = counts.get(w, 0) + 1
    return [f"#{w}" for w, n in sorted(counts.items(), key=lambda kv: -kv[1]) if n >= 2][:limit]


def hashtag_performance(d: DB, min_uses: int = 2) -> list[dict]:
    """Average views per hashtag on our own videos (which tags actually help)."""
    per: dict[str, list] = {}
    for r in performance_table(d, 90):
        if r.get("views") is None:
            continue
        v = d.one("SELECT hashtags, description FROM videos WHERE youtube_id=?", (r["youtube_id"],)) or {}
        tags = (v.get("hashtags") or "").split(",") if v.get("hashtags") else _hashtags_in(v.get("description"))
        for tg in {t.strip().lstrip("#").lower() for t in tags if t.strip()}:
            if tg != "shorts":
                per.setdefault(tg, []).append(r["views"])
    rows = [{"tag": "#" + k, "uses": len(v), "avg_views": round(sum(v) / len(v))}
            for k, v in per.items() if len(v) >= min_uses]
    return sorted(rows, key=lambda r: -r["avg_views"])


# ---------------------------------------------------------------- analytics
def _median(vals):
    vals = sorted(v for v in vals if v is not None)
    if not vals:
        return None
    m = len(vals) // 2
    return vals[m] if len(vals) % 2 else (vals[m - 1] + vals[m]) / 2


def category_benchmark(d: DB) -> dict:
    """Our growth speed next to the fast-growing Shorts of our category."""
    cat = _median([r["views_per_hour"] for r in latest_trends(d, 40)])
    ours = _median([r["views_per_hour"] for r in performance_table(d, 30)
                    if r.get("views") is not None and r["hours_live"] >= 24])
    ratio = round(100 * ours / cat, 1) if cat and ours is not None else None
    return {"category_median_vph": cat, "our_median_vph": ours, "our_pct_of_category": ratio}


def best_hours(d: DB, min_videos: int = figures.MIN_GROUP) -> list[dict]:
    """Upload hours (this PC's time) ranked by the views in the first 48 hours. Only hours with enough videos."""
    rows = figures.groups(d, lambda r: dt.datetime.fromtimestamp(r["live_at"]).hour, 60)
    return [{"hour": g["group"], "videos": g["videos"], "views_48h": g["views_48h"],
             "avg_vph": round(g["views_48h"] / 48, 1)} for g in rows if g["videos"] >= min_videos]


YPP = {"subs": 1000, "shorts_views": 10_000_000, "subs_lite": 500, "shorts_views_lite": 3_000_000}


def ypp_progress(d: DB) -> dict | None:
    """YouTube Partner Program progress from the last stats refresh."""
    y = d.kv_get("ypp")
    if not y:
        return None
    subs, views = y.get("subs") or 0, y.get("shorts_views") or 0
    return {**y, "subs_pct": round(min(100, 100 * subs / YPP["subs"]), 1),
            "views_pct": round(min(100, 100 * views / YPP["shorts_views"]), 1),
            "lite_subs_pct": round(min(100, 100 * subs / YPP["subs_lite"]), 1),
            "lite_views_pct": round(min(100, 100 * views / YPP["shorts_views_lite"]), 1)}


# ---------------------------------------------------------------- editor
REVIEW_SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["ok", "fixed", "risky"]},
        "issues": {"type": "array", "items": {"type": "string"}},
        "score": {"type": "integer"},
        "advertiser_friendly": {"type": "boolean"},
        "script": {"type": "string"},
        "title": {"type": "string"},
        "hook": {"type": "string"},
    },
    "required": ["verdict", "issues", "score", "advertiser_friendly", "script", "title", "hook"],
    "additionalProperties": False,
}
PASS_SCORE = 75


def review_plan(llm: LLM, ch: dict, plan: dict, similar: list[dict] | None = None,
                improve: bool = True) -> dict:
    """The editor: checks facts, YouTube rules, advertiser-friendliness and copyright, scores the
    plan and (if it is weak or wrong) returns a better version. One AI call."""
    lang_name = _content_lang_name(ch)
    system = ("You are the strict editor of a YouTube Shorts channel. You protect it from misinformation,"
              " Community Guidelines strikes, copyright claims and demonetisation, and you make every"
              " Short as gripping as the best ones in its category.")
    ref = table(similar, ["title", "views"], {"title": 90}) if similar else "-"
    prompt = (
        f"Language: {lang_name}. Niche: {ch['niche']}.\nHost: {persona_text(ch)}\n\n"
        f"TITLE: {plan['title']}\nHOOK: {plan.get('hook', '')}\nSCRIPT:\n{plan['script']}\n\n"
        f"Successful similar Shorts (learn what makes them work; never copy):\n{ref}\n\n"
        "1. Check every claim, number and name. 2. Check YouTube rules: no misleading claims, no"
        " medical/financial advice, no dangerous acts, no hate, no profanity, advertiser-friendly"
        " (no shock, sex, drugs, tragedy for clicks). 3. Copyright: no song lyrics, no copied scripts"
        " or catchphrases of other creators. 4. Score 1-10 each: hook (first 2 seconds), clarity,"
        " value (original insight or takeaway, not just a fact list), originality, niche_fit,"
        " retention (keeps people to the end). score = overall 0-100.\n"
        "- verdict 'ok': accurate and safe"
        + (f" and score >= {PASS_SCORE}" if improve else "") + "; return empty script, title and hook.\n"
        "- verdict 'fixed': you corrected claims"
        + (f" or improved a weak Short (score < {PASS_SCORE})" if improve else "")
        + ". Return the better script, title and hook in the same language, same length, same host"
        " voice, short spoken phrases, hook first. The title has at most 60 characters, no hashtags, and names"
        " the exact thing; the first sentence names it too.\n"
        "- verdict 'risky': the core idea is false, unverifiable, against the rules or not"
        " advertiser-friendly and can't be fixed. Return empty script, title and hook.\n"
        "score = the score of the version you hand back (after your fixes). issues: short notes on what"
        " you changed or why (empty if ok)."
    )
    try:
        res = llm.json(system, prompt, REVIEW_SCHEMA, max_tokens=8000, heavy=True)
    except Exception as e:  # never block publishing just because the checker failed
        return {"verdict": "unchecked", "issues": [str(e)[:200]], "script": plan["script"],
                "title": plan["title"], "hook": plan.get("hook", ""), "score": None}
    if res.get("verdict") not in ("ok", "fixed", "risky"):  # odd answer: treat as not checked
        return {"verdict": "unchecked", "issues": ["checker gave no verdict"], "script": plan["script"],
                "title": plan["title"], "hook": plan.get("hook", ""), "score": None}
    res["issues"] = [str(x) for x in res.get("issues") or []]
    if not isinstance(res.get("score"), int):
        res["score"] = None
    for key in ("script", "title", "hook"):  # unchanged parts come back empty
        if res["verdict"] != "fixed" or not str(res.get(key) or "").strip():
            res[key] = plan.get(key, "")
    if res["verdict"] == "fixed":
        words = len((res.get("script") or "").split())
        if words < len(plan["script"].split()) * 0.6:  # a broken rewrite: keep the original
            res["script"] = plan["script"]
    if res.get("advertiser_friendly") is False and res["verdict"] == "ok":
        res["verdict"] = "risky"
        res["issues"].append("not advertiser-friendly")
    return res


def similar_from_trends(d: DB, topic: str, limit: int = 5) -> list[dict]:
    """Similar fast-growing Shorts we already know from trend scans (costs no quota)."""
    def stems(text):  # first 5 letters: "octopus" and "octopuses" match
        return {w[:5] for w in _norm(text).split() if len(w) > 3}
    want = stems(topic)
    if not want:
        return []
    rows = d.query("SELECT DISTINCT title, views, views_per_hour FROM trends "
                   "WHERE scanned_at > ? ORDER BY COALESCE(score,0) DESC, views_per_hour DESC LIMIT 300", (time.time() - 14 * 86400,))
    hits = [r for r in rows if want & stems(r["title"])]
    return hits[:limit]


# ------------------------------------------------------------------ plan
def _recent_looks(d: DB, n: int = 5) -> list[str]:
    out = []
    for r in d.query("SELECT style FROM videos WHERE style != '' ORDER BY id DESC LIMIT ?", (n,)):
        name = r["style"].split("/")[0].split(" ")[0]
        out.append(name if name in visuals.DRAWN else "stock")
    return out


def _looks_that_worked(d: DB) -> str:
    from . import analytics
    rows = [r for r in analytics.compare(d, "look") if r["enough"]]
    return ", ".join(f"{r['group']} {r['views_48h']}" for r in rows) if len(rows) > 1 else ""


def _emphasis_count(ch: dict) -> str:
    return {"minimal": "2-3", "low": "3-4", "balanced": "4-6", "high": "6-8"}[style.fx_level(ch)]


OWNER_SOURCES = ("you", "sen", "followup", "trend")  # picked by the owner; "comment" is the AI's reading of comments


def _next_request(d: DB) -> dict | None:
    """The next waiting topic: the owner's first, then viewer requests we have not made a video about yet."""
    marks = ",".join("?" * len(OWNER_SOURCES))
    for r in d.query(f"SELECT * FROM topics_queue WHERE used=0 ORDER BY source='followup' DESC, "
                     f"source IN ({marks}) DESC, id", OWNER_SOURCES):
        if r["source"] in OWNER_SOURCES or not too_similar({"topic": r["topic"]}, d):
            return r
        d.execute("UPDATE topics_queue SET used=1 WHERE id=?", (r["id"],))
    return None


def plan_video(llm: LLM, ch: dict, d: DB, report_lang: str, avoid: str | None = None,
               no_persona: bool = False) -> dict:
    """Plan one Short. no_persona: sensitive topics are told neutrally, without the host character."""
    lang_name = _content_lang_name(ch)
    no_persona = no_persona or (ch.get("sensitive_guard", True)
                                and policy.sensitive_kind(ch.get("niche", "")) in ("health", "finance", "legal"))
    lo, hi, secs = languages.LENGTHS.get(ch.get("video_length", "medium"), languages.LENGTHS["medium"])
    strategy = d.kv_get("strategy", {})
    insights = d.kv_get("trend_insights", {})
    manual = _next_request(d)
    owner = bool(manual) and manual["source"] in OWNER_SOURCES

    system = (
        f"You are the head of content for a fast-growing YouTube Shorts channel that publishes in "
        f"{lang_name}. The channel ONLY covers this niche: \"{ch['niche']}\". Never plan a video "
        "outside the niche, even if something else is trending. You plan ONE short that maximises "
        "retention, shares and subscriber growth. Facts must be accurate and safe; never invent "
        "statistics. Never copy another creator's title or script; use trends only as inspiration. "
        "Everything must be clean (no swearing) and advertiser-friendly.\n"
        + ("Write in a neutral, factual narrator voice: no character, no personal opinions, no claims of being"
           " an expert, doctor or adviser." if no_persona else persona_text(ch))
    )
    brief = {
        "channel_niche": ch["niche"],
        "target_audience": languages.audience(ch),
        "content_language": lang_name,
        "shorts_beating_their_own_channel_now (multiple = times the channel's normal views)": table(
            latest_trends(d, 10), ["title", "multiple", "views"], {"title": 80}),
        "trend_insights": {
            "hot_themes": [x.get("theme") for x in insights.get("hot_themes") or []],
            "title_patterns": insights.get("title_patterns"),
            "topic_ideas": insights.get("topic_ideas"),
            "category_success_formula": insights.get("success_formula"),
        },
        "our_strategy_learned_from_data": _compact_strategy(
            {k: v for k, v in strategy.items() if k != "viewer_requests"}),  # those wait in the queue, once each
        "our_best_and_worst_videos": _own_highlights(d),
        "host_memory_our_last_videos": host_memory(d),
        "topics_already_used_do_not_repeat": [_cut(x, 60) for x in _recent_topics(d, 50)],
        "recent_hooks_do_not_reuse_their_openings": _recent_hooks(d),
        "popular_hashtags_in_our_category": category_hashtags(d),
        "our_hashtags_that_worked": [f"{r['tag']} ({r['avg_views']})" for r in hashtag_performance(d)[:8]],
    }
    brief["video_formats_to_choose_from"] = {f: FORMATS[f] for f in format_choices(d)}
    brief["median_views_48h_per_format"] = _formats_that_worked(d)
    brief["overused_title_words_avoid"] = worn_title_words(ch, d)
    series = series_candidates(d) if ch.get("series", True) and not manual else []
    if series:
        brief["hit_videos_you_may_continue_as_part_2"] = series
    if avoid:
        brief["too_close_to_an_old_video_pick_something_clearly_different_from"] = avoid
    if manual:
        brief["owner_requested_topic_use_this" if owner else "viewers_asked_for_this_topic_use_it"] = manual["topic"]
    # empty sections only cost tokens
    brief["trend_insights"] = {k: v for k, v in brief["trend_insights"].items() if v}
    brief = {k: v for k, v in brief.items() if v not in (None, "", "-", [], {})}
    owner_rules = (ch.get("custom_instructions") or "").strip()

    prompt = (
        "Plan the next YouTube Short.\n\n"
        f"DATA:\n{json.dumps(brief, ensure_ascii=False, default=str, separators=(',', ':'))}\n\n"
        "RULES:\n"
        f"- Write topic, angle, hook, script, title, description, hashtags, tags and comment_question"
        f" in {lang_name}.\n"
        "- Pick a topic inside the niche that rides a current trend or a proven winner from our"
        " data.\n"
        "- format: the name of the one format in video_formats_to_choose_from that tells this topic best."
        " The topic, angle and hook must be clearly different from"
        " our earlier videos: another main object, not only another angle (no re-runs, no template feel). Add original value in the host's own"
        " words: an insight, opinion or practical takeaway, not just a list of facts.\n"
        "- You may refer back to one earlier video from host_memory if it fits naturally (rarely).\n"
        f"- script: spoken narration only, {lo}-{hi} words ({secs} seconds), written as the host."
        " The first sentence is the hook, names the main thing of the title and must create curiosity in under"
        " 2 seconds. Speak in"
        " short phrases: put a comma or full stop every 2-5 words so on-screen captions stay short."
        + (" Build to a payoff. The LAST sentence must flow straight back into the FIRST sentence, so"
           " the video loops seamlessly when it restarts (e.g. end with '...and that is why' when the"
           " script starts with the reason). Ask the comment question only in the description."
           if ch.get("loop_end", True) else
           " Build to a payoff. Last line asks the viewer a question to answer in the comments.")
        + " No emojis, hashtags, stage directions or headings.\n"
        f"- {style.tone_text(ch)}\n"
        "- hook_text: the big on-screen text for the first 2 seconds, 2-5 words in the script"
        " language, bold and curiosity-driven (not the same as the title or the first sentence).\n"
        f"- emphasis: {_emphasis_count(ch)} key words that appear EXACTLY in the script (one word each),"
        " in script order, each with one fitting emoji and sfx: \"none\" for most of them. Name a sound only where"
        " the viewer sees or hears that very thing happen (click = something is pressed or switched, whoosh = something flies past,"
        " boom = an impact, ding = the answer appears, rise = tension before the reveal), at most 3 in a video.\n"
        "- search_terms: one per sentence, in the same order as the script (6-10 terms), in ENGLISH,"
        " 2-4 words each. Each must be something a camera can film that literally shows that"
        " sentence AND fits the niche (e.g. 'metal rod over flame', not 'invisible"
        " power'). Never abstract or mood words like cozy, aesthetic, autumn, lifestyle, vibe,"
        " success, relax.\n"
        "- backup_terms: 4 extra safe, on-topic ENGLISH footage terms in case a term finds no"
        " matching clips.\n"
        "- title: max 60 characters and the point in the first 40 (the rest gets cut off); name the exact thing,"
        " use a number, name or date when the script has one; no clickbait lies, no hashtags, at most 2 words in"
        " capitals, none of the overused_title_words, and not the same sentence pattern as our last titles."
        " hook_text must not repeat the title.\n"
        "- description: 2-3 engaging lines, one call to subscribe that says what the viewer gets here"
        " every day (the channel's subject, in plain words), then the comment_question."
        " No hashtags here.\n"
        "- comment_question: one short question viewers will want to answer.\n"
        "- hashtags: 3-5, the first must be #shorts, the rest specific to the topic; prefer ones"
        " from popular_hashtags_in_our_category and our_hashtags_that_worked when relevant.\n"
        "- tags: 10-15 search keywords.\n"
        "- series/part: if you continue one of hit_videos_you_may_continue_as_part_2, set series to"
        " its exact title and part to 2 (and add 'Part 2' in the title language); otherwise series"
        " is an empty string and part is 0.\n"
        f"- why: one sentence in {LANGUAGE_NAMES_EN.get(report_lang, 'English')} explaining why"
        " this video should grow the channel.\n"
        "- title_b: a second, clearly different title for an A/B test (same rules as title).\n"
        "- sensitive: health / finance / legal / news if the video touches that area, else none.\n"
        "- hooks: 5 clearly different first sentences for this script, 6-12 words each, said in under 3 seconds:"
        " name the exact thing, prefer a number or 'you', say what is at stake, leave a gap. Each must fit in"
        " front of the script's second sentence. No 'did you know', no greeting, no vague words like amazing.\n"
        + visuals.prompt(ch, _recent_looks(d), _looks_that_worked(d))
        + policy.banned_rule(ch)
        + (f"- OWNER'S RULES (follow them):\n{owner_rules}\n" if owner_rules else "")
    )
    plan = llm.json(system, prompt, PLAN_SCHEMA, heavy=True)
    hook, points = hooks.best((plan.get("hooks") or []) + [plan.get("hook") or ""], _recent_hooks(d))
    if hook and hook != plan.get("hook"):
        plan["script"], plan["hook"] = hooks.swap(plan["script"], hook), hook
    plan["hook_score"] = points
    plan["scenes"] = [s for s in plan.get("scenes") or [] if isinstance(s, dict)][:14]
    visuals.settle(ch, plan)
    plan["no_persona"] = no_persona
    plan["title_b"] = clean_title(plan.get("title_b"))[:90]
    plan["sensitive"] = plan.get("sensitive") if plan.get("sensitive") in policy.SENSITIVE else ""
    fmt = re.sub(r"[^a-z]+", "_", str(plan.get("format") or "").lower()).strip("_")
    plan["format"] = fmt if fmt in format_choices(d) else pick_format(d)
    plan.setdefault("backup_terms", [])
    plan.setdefault("comment_question", "")
    plan["hook_text"] = re.sub(r"[#<>]", "", plan.get("hook_text") or "").strip()[:48]
    plan["emphasis"] = [e for e in plan.get("emphasis") or [] if isinstance(e, dict) and e.get("word")][:10]
    plan["series"] = (plan.get("series") or "").strip() if series else ""
    plan["part"] = int(plan.get("part") or 0) if plan["series"] else 0
    plan["source"] = "owner" if owner else "comment" if manual else (
        "trend" if insights or latest_trends(d, 1) else "strategy")
    if manual:
        d.execute("UPDATE topics_queue SET used=1 WHERE id=?", (manual["id"],))
    return plan


def clean_plan(plan: dict) -> list[str]:
    """Profanity safety net on everything viewers see or hear. Returns what was removed."""
    found = sorted(set(safety.find(plan.get("script", "")) + safety.find(plan.get("title", ""))
                       + safety.find(plan.get("description", "")) + safety.find(plan.get("hook", ""))
                       + safety.find(plan.get("hook_text", ""))
                       + safety.find(" ".join(e.get("word", "") for e in plan.get("emphasis") or []))))
    if found:
        plan["script"] = safety.remove(plan.get("script", ""))
        plan["hook"] = safety.remove(plan.get("hook", ""))
        plan["hook_text"] = safety.remove(plan.get("hook_text", ""))
        plan["emphasis"] = [e for e in plan.get("emphasis") or [] if safety.is_clean(e.get("word", ""))]
        plan["title"] = safety.mask(plan.get("title", ""))
        plan["description"] = safety.mask(plan.get("description", ""))
    return found


def clean_title(text: str) -> str:
    """A title without hashtags: they take room and do nothing there (YouTube knows a Short by its shape)."""
    text = re.sub(r"[<>]", "", text or "")
    bare = re.sub(r"(?<!\w)#(?=[^\W\d])\w+", "", text)  # "#1" and "C#" stay
    return re.sub(r"\s+", " ", bare if bare.strip() else text.replace("#", "")).strip()


def finalize_metadata(plan: dict) -> dict:
    """Clean title/description/tags so YouTube accepts them."""
    def clean(text):
        return re.sub(r"[<>]", "", text or "").strip()
    title = clean_title(plan["title"])[:100]

    tags_raw = [re.sub(r"[^\w #]", "", h).strip() for h in plan.get("hashtags", [])]
    hashtags = ["#" + h.lstrip("#").replace(" ", "") for h in tags_raw if h.lstrip("#")]
    if "#shorts" not in [h.lower() for h in hashtags]:
        hashtags.insert(0, "#shorts")
    body = clean(plan.get("description"))
    question = clean(plan.get("comment_question"))
    if question and question.lower() not in body.lower():
        body = f"{body}\n\n{question}" if body else question
    description = "\n\n".join(p for p in [body, " ".join(hashtags[:5])] if p)
    description = description[:4900]

    tags, total = [], 0
    for tag in list(plan.get("tags", [])) + [h.lstrip("#") for h in hashtags]:
        tag = re.sub(r"[^\w ]", "", tag).strip()
        if tag and tag.lower() not in {x.lower() for x in tags} and total + len(tag) < 450:
            tags.append(tag)
            total += len(tag) + 1
    return {"title": title, "description": description, "tags": tags,
            "hashtags": [h.lower() for h in hashtags[:5]]}


# ---------------------------------------------------------------- trends
def analyze_trends(llm: LLM, ch: dict, d: DB, report_lang: str) -> dict:
    rows = latest_trends(d, 15)
    if not rows:
        raise RuntimeError("No trend data yet. Run a trend scan first.")
    rl = LANGUAGE_NAMES_EN.get(report_lang, "English")
    cl = _content_lang_name(ch)
    system = "You are a YouTube Shorts trend analyst."
    prompt = (
        f"Our niche: {ch['niche']} (we publish in {cl}).\n"
        "These Shorts beat their OWN channel right now (multiple = times that channel's normal views), best first:\n"
        f"{table(rows, ['title', 'multiple', 'views'], {'title': 90})}\n"
        f"Subjects that did it on more than one channel: "
        f"{', '.join(x['theme'] for x in (d.kv_get('trend_themes') or {}).get('rows') or []) or '-'}\n"
        f"Topics we already used (no repeats): {'; '.join(_cut(x, 50) for x in _recent_topics(d, 25))}\n\n"
        "Find the patterns that are relevant to OUR niche (ignore off-niche noise).\n"
        "Be brief: short phrases, no filler.\n"
        f"- summary: 2-3 short sentences in {rl}.\n"
        f"- hot_themes: 3-5 themes; theme in {cl}, why in {rl} (one short sentence).\n"
        f"- title_patterns: 3-5 reusable title formulas in {cl}.\n"
        f"- topic_ideas: 8 original video topics in {cl}, inside our niche, riding these trends.\n"
        f"- success_formula: in {rl}, one or two sentences on what the winners in this category have"
        " in common (hook type, length, topic angle, title style)."
    )
    insights = llm.json(system, prompt, TREND_SCHEMA)
    insights["analyzed_at"] = time.time()
    insights["from"] = [r["youtube_id"] for r in rows[:12]]
    insights["topic_ideas"] = [x for x in insights.get("topic_ideas") or [] if not too_similar({"topic": x}, d)]
    d.kv_set("trend_insights", insights)
    d.add_report("trend", t("trend_analysis", report_lang), _trend_text(insights, rows, report_lang),
                 insights)
    return insights


def _trend_text(ins: dict, trends: list[dict], lang: str) -> str:
    lines = [ins["summary"], "", t("rep_hot_themes", lang)]
    lines += [f"  • {x['theme']}: {x['why']}" for x in ins["hot_themes"]]
    if ins.get("success_formula"):
        lines += ["", t("rep_formula", lang), "  " + ins["success_formula"]]
    lines += ["", t("rep_title_patterns", lang)] + [f"  • {p}" for p in ins["title_patterns"]]
    lines += ["", t("rep_topic_ideas", lang)] + [f"  • {p}" for p in ins["topic_ideas"]]
    lines += ["", t("rep_top_trends", lang)]
    for x in trends[:10]:
        lines.append(f"  • {x['title']}  ({num(x['views'], lang)} {t('views', lang)}"
                     + (f", {num(x['multiple'], lang)}×)" if x.get("multiple") else ")"))
    return "\n".join(lines)


# ---------------------------------------------------------------- report
def mark_own(d) -> None:
    """Our own first comments are not viewers. YouTube names their author by @handle, so the text tells."""
    d.execute("UPDATE comments SET category='own', replied='-' WHERE COALESCE(category,'') != 'own' AND EXISTS "
              "(SELECT 1 FROM videos v WHERE v.youtube_id=comments.youtube_id AND LENGTH(v.first_comment) > 1 "
              "AND TRIM(LTRIM(v.first_comment, '✓')) = TRIM(comments.text))")


def daily_report(llm: LLM, ch: dict, d: DB, channel_info: dict | None, report_lang: str) -> dict:
    perf = performance_table(d, 30)
    if not perf:
        raise RuntimeError("No uploaded videos to analyse yet.")
    since = time.time() - 3 * 86400
    mark_own(d)
    comments = d.query(
        "SELECT c.text, c.likes, v.title FROM comments c JOIN videos v ON v.youtube_id=c.youtube_id "
        "WHERE c.fetched_at>=? AND COALESCE(c.category,'') NOT IN ('own','spam','abuse') "
        "ORDER BY c.likes DESC LIMIT 80", (since,))
    previous = d.kv_get("strategy", {})
    insights = d.kv_get("trend_insights", {})
    rl = LANGUAGE_NAMES_EN.get(report_lang, "English")
    cl = _content_lang_name(ch)

    measured = sum(1 for r in perf if r.get("views") is not None and r["hours_live"] >= 24)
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
        f"Previous strategy: {json.dumps(_compact_strategy(previous), ensure_ascii=False, separators=(',', ':'))}\n\n"
        f"Category benchmark (views per hour, median): {_kv_line(category_benchmark(d))}\n"
        f"Category success formula: {insights.get('success_formula') or '-'}\n"
        f"Upload hours in the owner's time zone (best first): {_hours_line(best_hours(d))}\n"
        f"Our hashtags (avg views): {_tags_line(hashtag_performance(d))}\n"
        f"YouTube Partner Program: {_ypp_line(ypp_progress(d))}\n\n"
        f"Write headline, summary, wins, problems, audience_voice and actions in {rl}."
        f" Write the strategy fields in {cl}. Compare winners vs losers (topic, hook, title, format)."
        " Keep what works, drop what doesn't, and propose one small experiment for tomorrow."
        " Be concise: headline under 10 words, summary 2-3 short sentences, wins and problems"
        " at most 3 short items each, audience_voice 1-2 sentences, actions exactly 3 short steps,"
        " each strategy list at most 4 short items."
        " viewer_requests: in-niche topics viewers asked for in comments (empty when no comment asks for one)."
        f" category_formula: in {rl}, 1-2 sentences comparing us with the category and what to copy"
        " from its winners (style, not content)."
        f" monetization: in {rl}, 1-2 sentences on progress to the YouTube Partner Program and how"
        " original and advertiser-friendly our videos are."
        + (f" Only {measured} videos are measured: too few for conclusions. Say so, and leave avoid_themes"
           " empty." if measured < figures.MIN_GROUP else "")
    )
    rep = llm.json(system, prompt, REPORT_SCHEMA)
    if measured < figures.MIN_GROUP:
        rep["strategy"]["avoid_themes"] = []
    rep["strategy"]["updated_at"] = dt.datetime.now().isoformat(timespec="minutes")
    d.kv_set("strategy", rep["strategy"])
    for req in rep["strategy"].get("viewer_requests", [])[:5]:
        if (not d.one("SELECT id FROM topics_queue WHERE lower(topic)=lower(?)", (req,))
                and not too_similar({"topic": req}, d)):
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
    if rep.get("category_formula"):
        lines += ["", t("rep_formula", lang), "  " + rep["category_formula"]]
    if rep.get("monetization"):
        lines += ["", t("rep_money", lang), "  " + rep["monetization"]]
    s = rep["strategy"]
    lines += ["", t("rep_strategy", lang),
              f"  {t('rep_focus', lang)}: " + ", ".join(s["focus_themes"]),
              f"  {t('rep_avoid', lang)}: " + ", ".join(s["avoid_themes"]),
              f"  {t('rep_hooks', lang)}: " + "; ".join(s["hook_styles"]),
              f"  {t('rep_experiment', lang)}: " + s["next_experiment"]]
    return "\n".join(lines)


def _kv_line(d: dict) -> str:
    return " ".join(f"{k}={_val(v)}" for k, v in d.items()) or "-"


def _hours_line(rows: list[dict]) -> str:
    return "; ".join(f"{r['hour']:02d}:00 vph={r['avg_vph']} n={r['videos']}" for r in rows[:5]) or "not enough data"


def _tags_line(rows: list[dict]) -> str:
    return ", ".join(f"{r['tag']} {r['avg_views']}" for r in rows[:8]) or "not enough data"


def _ypp_line(y: dict | None) -> str:
    if not y:
        return "unknown"
    return (f"subscribers {y.get('subs')}/1000 ({y['subs_pct']}%), Shorts views 90d "
            f"{y.get('shorts_views')}/10M ({y['views_pct']}%)")
