"""Daily stats summary to GitHub Issues (label "report"), so the app can be improved from real data.

Only numbers and settings are sent: per-video performance, the style and effects used,
the AI's report headline. Keys, tokens, e-mails, file paths and comment texts never go.
The channel is shown by an anonymous id (a short hash), not by its name.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import logging
import time

from . import __version__, brain, errors, style

log = logging.getLogger("shortsbot")
LABEL = "report"


def channel_tag(ch: dict) -> str:
    return "ch-" + hashlib.sha1(str(ch.get("id", "")).encode()).hexdigest()[:8]


def _fmt(v, nd=1):
    if v is None:
        return "-"
    if isinstance(v, float):
        return f"{v:.{nd}f}"
    return str(v)


def build(ch: dict, d, report: dict | None = None) -> tuple[str, str]:
    """(title, markdown body) of today's summary."""
    today = dt.date.today().isoformat()
    tag = channel_tag(ch)
    st = style.resolve(ch)
    rows = brain.performance_table(d, 14)
    extra = {r["youtube_id"]: r for r in d.query(
        "SELECT youtube_id, score, style, qc, series, part FROM videos WHERE status='uploaded' "
        "AND uploaded_at >= ?", (time.time() - 14 * 86400,))}
    lines = [
        f"<!-- sgs-report:{tag}:{today} -->",
        f"**Daily report** · {today} · app v{__version__} · {tag}",
        "",
        f"- Niche: {errors.sanitize(ch.get('niche', ''))[:120]}",
        f"- Language {ch.get('content_language')} · region {ch.get('region_code')} · category {ch.get('category_id')}"
        f" · time zone {ch.get('timezone') or 'PC'} · times {', '.join(ch.get('upload_times') or [])}",
        f"- Style {st['pack']} · effects {st['fx_level']} · captions {ch.get('captions')} · voice "
        f"{ch.get('voice_gender')}/{ch.get('voice_energy')} · music {ch.get('music')}/{st['music']} · "
        f"sfx {ch.get('sfx_source') if ch.get('sfx', True) else 'off'} · stickers "
        f"{ch.get('sticker_source') if ch.get('stickers', True) else 'off'} · loop {ch.get('loop_end', True)} · "
        f"length {ch.get('video_length')}",
    ]
    if report:
        lines += ["", f"**AI report:** {errors.sanitize(report.get('headline', ''))[:200]}",
                  errors.sanitize(report.get("summary", ""))[:800]]
    y = brain.ypp_progress(d)
    if y:
        lines.append(f"\nYPP: subscribers {y.get('subs')} / 1000 · Shorts views 90d {y.get('shorts_views')}")
    lines += ["", "| Uploaded | Format | Style / effects | Score | QC | Hours | Views | Views/h | Avg % | Likes | Subs+ |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows[:30]:
        e = extra.get(r["youtube_id"], {})
        when = dt.datetime.fromtimestamp(r["uploaded_at"]).strftime("%m-%d %H:%M") if r.get("uploaded_at") else "-"
        lines.append("| " + " | ".join([
            when, _fmt(r.get("format")), errors.sanitize(e.get("style") or "-")[:60], _fmt(e.get("score")),
            (e.get("qc") or "-")[:30], _fmt(r.get("hours_live")), _fmt(r.get("views")),
            _fmt(r.get("views_per_hour")), _fmt(r.get("avg_view_pct")), _fmt(r.get("likes")),
            _fmt(r.get("subs_gained"))]) + " |")
    if not rows:
        lines.append("| - | no uploads in the last 14 days | | | | | | | | | |")
    body = errors.sanitize("\n".join(lines))[:60000]
    return f"[Report] {today} · v{__version__} · {tag}", body


def data(ch: dict, d, report: dict | None = None) -> dict:
    """The same summary as machine-readable JSON (for analysis)."""
    st = style.resolve(ch)
    rows = brain.performance_table(d, 14)
    return {"date": dt.date.today().isoformat(), "app_version": __version__, "channel": channel_tag(ch),
            "settings": {k: ch.get(k) for k in (
                "niche", "content_language", "region_code", "category_id", "timezone", "upload_times",
                "video_length", "captions", "voice_gender", "voice_energy", "music", "sfx_source",
                "sticker_source", "loop_end", "tone", "ab_titles", "longform", "news", "platforms")},
            "style": {"pack": st["pack"], "fx_level": st["fx_level"]},
            "ai_report": {k: (report or {}).get(k) for k in ("headline", "summary")} if report else None,
            "ypp": brain.ypp_progress(d), "videos": rows[:60]}


def send(cfg: dict, ch: dict, d, report: dict | None = None) -> list[str]:
    """Today's summary to Google Drive (private) and, if switched on, GitHub. Once per day per target."""
    import json
    out = []
    u = cfg.get("update", {})
    today = dt.date.today().isoformat()
    if u.get("drive_reports", True) and d.kv_get("report_drive") != today:
        try:
            from . import drive
            if drive.connected():
                title, body = build(ch, d, report)
                name = f"{today}_{channel_tag(ch)}_v{__version__}"
                parts = (ch.get("name") or ch["id"], "İstatistikler")
                link = drive.upload(cfg, name + ".md", body, parts=parts)
                drive.upload(cfg, name + ".json", json.dumps(data(ch, d, report), ensure_ascii=False,
                                                            default=str, indent=1), "application/json", parts=parts)
                d.kv_set("report_drive", today)
                out.append(link)
        except Exception as e:
            log.info("Drive report failed: %s", errors.sanitize(str(e))[:200])
    link = submit(cfg, ch, d, report)
    if link:
        out.append(link)
    return out


def submit(cfg: dict, ch: dict, d, report: dict | None = None) -> str:
    """GitHub copy (public repo!): only when 'send_reports' is on. Returns the link or ''."""
    import requests

    u = cfg.get("update", {})
    token = (u.get("github_token") or "").strip()
    if not token or not u.get("send_reports", False):
        return ""
    today = dt.date.today().isoformat()
    if d.kv_get("report_sent") == today:
        return ""
    title, body = build(ch, d, report)
    api = f"{errors.GITHUB_API}/repos/{u.get('repo')}"
    h = {"Accept": "application/vnd.github+json", "Authorization": f"Bearer {token}",
         "User-Agent": "ShortsGrowthStudio-reporter", "X-GitHub-Api-Version": "2022-11-28"}
    try:
        payload = {"title": title, "body": body, "labels": [LABEL]}
        r = requests.post(f"{api}/issues", headers=h, json=payload, timeout=20)
        if r.status_code == 422:  # the token may not create labels: send without
            payload.pop("labels")
            r = requests.post(f"{api}/issues", headers=h, json=payload, timeout=20)
    except requests.RequestException as e:
        log.info("Report upload failed: %s", type(e).__name__)
        return ""
    if r.status_code in (200, 201):
        d.kv_set("report_sent", today)
        return r.json().get("html_url", "")
    log.info("Report upload failed: GitHub %s", r.status_code)
    return ""
