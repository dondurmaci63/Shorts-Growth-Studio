"""1.4 jobs and hooks of the Engine: originality/policy, licences, A/B tests, clips, news, comment management, competitors, weekly report, dry-run.

Kept apart from engine.py so each file stays readable; Engine inherits this class.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import secrets
import time
from pathlib import Path

from . import analytics, clipcut, comments, config, db, edit, media, news, originality, policy, quota, stock
from .i18n import t
from .llm import LLM

log = logging.getLogger("shortsbot")


class FakeYouTube:
    """Dry-run: behaves like YouTube but publishes nothing (writes what it would do to dry_run.jsonl)."""

    def __init__(self, ch: dict):
        self.ch = ch
        self.log = config.channel_dir(ch["id"]) / "dry_run.jsonl"
        self.refresh_error = ""

    def _note(self, **kw):
        with self.log.open("a", encoding="utf-8") as f:
            f.write(json.dumps(dict(kw, at=time.time()), ensure_ascii=False) + "\n")

    def _credentials(self, interactive: bool = False):
        return None

    def is_connected(self) -> bool:
        return True

    def upload(self, video_path, title, description, tags, ycfg, on_progress=None) -> str:
        self._note(action="upload", file=str(video_path), title=title, publish_at=ycfg.get("publish_at", ""))
        if on_progress:
            on_progress(100)
        return f"dry{secrets.token_hex(6)}"

    def __getattr__(self, name):  # every other call (stats, comments, thumbnails ...) does nothing
        def noop(*a, **k):
            self._note(action=name)
            return {} if name in ("video_stats", "video_status", "analytics_per_video", "channel_info",
                                  "shorts_views") else []
        return noop


class Engine14:
    # ------------------------------------------------------------ basics
    def _yt(self, ch: dict):
        if getattr(self, "dry_run", False):
            return FakeYouTube(ch)
        from .engine import youtube_for
        return youtube_for(ch["id"])

    def migrate20(self) -> None:
        """Slots that were already made keep their mark when the upload times become local times."""
        for ch in self.cfg["channels"]:
            z = config.zone(ch.pop("zone_before_20", ""))
            if not z:
                continue
            d = db.for_channel(ch["id"])

            def local(key):
                try:
                    when = dt.datetime.strptime(key, "%Y-%m-%d %H:%M").replace(tzinfo=z)
                except ValueError:
                    return key
                return when.astimezone().strftime("%Y-%m-%d %H:%M")
            for name in ("slots_done", "slots_delay"):
                d.kv_set(name, {local(k): v for k, v in (d.kv_get(name) or {}).items()})
            d.kv_set("slots_skipped", sorted(local(k) for k in d.kv_get("slots_skipped") or []))
            config.save(self.cfg)

    def migrate14(self) -> None:
        """Once per channel after updating to 1.4, and after every start for cut-off jobs."""
        for ch in self.cfg["channels"]:
            d = db.for_channel(ch["id"])
            # jobs cut off by a crash / power loss continue from their saved plan
            d.execute("UPDATE videos SET status='interrupted' WHERE status='generating' AND created_at < ?",
                      (time.time() - 60,))
            if not d.kv_get("migrated_14"):
                d.kv_set("migrated_14", time.time())
                d.kv_set("thumb_off", 0)  # a channel verified since then gets its thumbnails now
                if d.one("SELECT id FROM videos WHERE status='uploaded' AND thumb IS NOT NULL AND thumb != '' "
                         "AND COALESCE(thumb_set,0)=0 AND uploaded_at > ?", (time.time() - 30 * 86400,)):
                    d.kv_set("thumbs_retry", time.time())

    def _tick14(self, ch: dict, d, now: dt.datetime) -> None:
        sch = self.cfg["schedule"]
        lv = quota.warn_once(sch.get("quota_limit", 10000))
        if lv:
            log.warning(t("warn_quota_" + lv, self.lang))
        if d.kv_get("thumbs_retry"):
            d.kv_set("thumbs_retry", None)
            self.submit(ch["id"], "thumbs")
        # news: read feeds every 2 hours, a hot story is made at once
        if ch.get("news") and self._due(d, "news_fetch", 2 * 3600):
            d.kv_set("news_fetch", time.time())
            self.submit(ch["id"], "news")
        # weekly report (Monday morning in local time)
        if ch.get("weekly_report", True) and now.weekday() == 0 and now.hour >= 9:
            week = now.strftime("%G-%V")
            if d.kv_get("weekly_week") != week:
                d.kv_set("weekly_week", week)
                self.submit(ch["id"], "weekly")

    # ------------------------------------------------------------ policy and originality
    def _policy_text(self, ch: dict, plan: dict, md: dict, check: dict) -> None:
        lang = ch.get("content_language", "en")
        extra = []
        story = plan.get("news")
        if story:
            if news.copied(plan.get("script", ""), story):
                check.setdefault("issues", []).append("news script copies source sentences")
                plan["_copied"] = True
            extra.append(news.sources_block(story, lang))
        kind = plan.get("sensitive") or ""
        if kind and ch.get("sensitive_guard", True):
            text = policy.disclaimer(kind, lang)
            if text:
                extra.insert(0, "ℹ️ " + text)
                plan["disclaimer_added"] = True
        if extra:
            md["description"] = (md["description"] + "\n\n" + "\n\n".join(extra))[:4900]

    def _needs_review(self, ch: dict, d, vid: int, plan: dict, md: dict, check: dict, qc: list) -> bool:
        lic = d.query("SELECT kind FROM licenses WHERE video_id=?", (vid,))
        media_check = (getattr(self, "_media_checks", {}) or {}).pop(vid, None)
        orig = plan.get("_originality") or {}
        if media_check and not media_check.get("ok", True):
            orig = {"ok": False, "note": "; ".join(x for x in (orig.get("note"), media_check["note"]) if x)}
        items = policy.checklist(ch, plan, md, check, qc, orig, lic, plan.get("sensitive") or "")
        d.execute("UPDATE videos SET policy=? WHERE id=?", (policy.dumps(items), vid))
        reasons = policy.blocking(items)
        if ch.get("review_before_publish"):
            reasons.append("owner")
        if check.get("verdict") == "risky":
            reasons.append("facts")
        if qc:
            reasons.append("quality")
        if plan.get("news") or plan.get("_copied"):
            reasons.append("news")  # news always waits for the owner (misinformation risk)
        if plan.get("sensitive") in ("health", "finance", "legal") and ch.get("sensitive_guard", True):
            reasons.append("sensitive")
        first = int(ch.get("approve_first", 5) or 0)
        if first and d.one("SELECT COUNT(*) AS n FROM videos WHERE status='uploaded'")["n"] < first:
            reasons.append("first_videos")
        if plan.get("_repeat"):
            reasons.append("repeated topic: " + str(plan["_repeat"])[:60])
        if reasons:
            log.info("Waiting for approval: %s", ", ".join(dict.fromkeys(reasons)))
        return bool(reasons)

    def _clips_for(self, ch: dict, d, vid: int, terms: list[str], landscape: bool = False) -> list[str]:
        """Download one clip per search term (not used in the last 30 days) and log their licences."""
        try:
            got = stock.fetch_clips(self.cfg, terms, landscape, used=originality.recent_clip_ids(d))
        except Exception as e:  # the engine then searches clips itself
            log.info("Own clip download skipped: %s", e)
            got = []
        if not got:
            d.execute("INSERT INTO licenses(video_id,kind,source,item,url,author,license,added_at) VALUES(?,?,?,?,?,?,?,?)",
                      (vid, "stock", self.cfg["stock"].get("source", "pixabay"), "", "", "",
                       "searched by the video engine: " + ", ".join(terms)[:300], time.time()))
            return []
        d.executemany("INSERT INTO licenses(video_id,kind,source,item,url,author,license,added_at) VALUES(?,?,?,?,?,?,?,?)",
                      [(vid, "stock", c["source"], c["item"], c["url"], c["author"], c["license"], time.time())
                       for c in got])
        return [c["path"] for c in got]

    def _after_render(self, ch: dict, d, vid: int, path: Path, music: Path | None, clips: list[str]) -> None:
        if music:
            credit = media.credit_for(music)
            mode = ch.get("music", "none")
            lic = credit or {"own": "owner's own licensed music", "engine": "engine music (licence unclear)"}.get(
                mode, "CC0 / public domain")
            d.execute("INSERT INTO licenses(video_id,kind,source,item,url,author,license,added_at) VALUES(?,?,?,?,?,?,?,?)",
                      (vid, "music", mode, music.name, "", "", lic, time.time()))
        if not ch.get("originality", True):
            return
        ffmpeg = edit.brand.find_ffmpeg(self.cfg)
        fp = {"frames": originality.frames(ffmpeg, path, edit.duration(ffmpeg, path)) if ffmpeg else [],
              "music": music.name if music else "", "clips": [Path(c).stem for c in clips]}
        res = originality.check_media(d, fp)
        d.execute("UPDATE videos SET fingerprint=? WHERE id=?", (json.dumps(fp), vid))
        if not hasattr(self, "_media_checks"):
            self._media_checks = {}
        self._media_checks[vid] = res
        if not res["ok"]:
            log.warning("Originality: %s", res["note"])

    def _after_upload(self, ch: dict, d, vid: int, yt_id: str, path: Path, md: dict, publish_at: str) -> None:
        row = d.one("SELECT plan_json, thumb FROM videos WHERE id=?", (vid,)) or {}
        try:
            plan = json.loads(row.get("plan_json") or "{}")
        except ValueError:
            plan = {}
        if ch.get("ab_titles", True) and plan.get("title_b"):
            title_b = plan["title_b"]
            if "#shorts" not in title_b.lower() and len(title_b) + 8 <= 100:
                title_b += " #Shorts"
            analytics.start_ab(d, vid, yt_id, "title", [md["title"], title_b])
        if ch.get("ab_thumbnails", True) and row.get("thumb") and Path(row["thumb"]).exists():
            b = Path(row["thumb"]).with_name(Path(row["thumb"]).stem + "_b.jpg")
            if b.exists():
                analytics.start_ab(d, vid, yt_id, "thumbnail", [row["thumb"], str(b)])

    # ------------------------------------------------------------ after stats
    def _after_stats(self, ch: dict, d, yt) -> None:
        try:
            for line in analytics.run_ab(self.cfg, ch, d, yt):
                log.info("[%s] %s", ch["name"], line)
        except Exception as e:
            log.info("A/B tests skipped: %s", e)
        if ch.get("comment_classify", True):
            try:
                from .brain import persona_text
                c = comments.manage(self.cfg, ch, d, yt, LLM(self.cfg), persona_text(ch))
                if any(c.values()):
                    log.info("[%s] comments: %s", ch["name"], ", ".join(f"{k} {v}" for k, v in c.items() if v))
            except Exception as e:
                log.info("Comment management postponed: %s", e)
        if ch.get("competitors") and self._due(d, "competitors_at", 24 * 3600):
            d.kv_set("competitors_at", time.time())
            try:
                analytics.refresh_competitors(self.cfg, ch, d, yt)
            except Exception as e:
                log.info("Competitor refresh skipped: %s", e)

    # ------------------------------------------------------------ jobs
    def thumbs(self, ch: dict) -> None:
        """Upload thumbnails that failed before (e.g. the channel was verified later)."""
        d, yt = db.for_channel(ch["id"]), self._yt(ch)
        n = 0
        for v in d.query("SELECT id, youtube_id FROM videos WHERE status='uploaded' AND thumb IS NOT NULL AND thumb != '' "
                         "AND COALESCE(thumb_set,0)=0 AND uploaded_at > ? ORDER BY id DESC LIMIT 10",
                         (time.time() - 30 * 86400,)):
            self._thumbnail(ch, d, yt, v["id"], v["youtube_id"])
            n += 1
            if d.kv_get("thumb_off"):
                break
        self._set(ch, t("st_thumbs_done", self.lang).format(n=n), 100)

    def weekly(self, ch: dict) -> None:
        d = db.for_channel(ch["id"])
        text = analytics.weekly_text(ch, d, self.lang)
        d.add_report("weekly", text.splitlines()[0], text)
        sent = analytics.send_weekly(self.cfg, text)
        log.info("[%s] weekly report: %s", ch["name"], ", ".join(sent) or "saved in Reports")

    def news(self, ch: dict, cluster: str = "") -> None:
        """Read the news feeds; a hot, confirmed story is produced right away (needs approval)."""
        d = db.for_channel(ch["id"])
        self._set(ch, t("st_news", self.lang), 10)
        n = news.fetch(ch, d)
        found = news.stories(d)
        log.info("[%s] news: %d new items, %d confirmed stories", ch["name"], n, len(found))
        hot = next((s for s in found if (cluster and s["cluster"] == cluster) or
                    (not cluster and ch.get("news_hot", True) and news.is_hot(s))), None)
        if hot and self._news_today(d) < max(1, int(ch.get("news_per_day", 1) or 1)) + 1:
            self._set(ch, f"🔥 {hot['title'][:60]}", 20)
            self.produce(ch, news_story=hot)
            return
        self._set(ch, t("st_news_done", self.lang).format(n=len(found)), 100)

    def _news_today(self, d) -> int:
        start = dt.datetime.combine(dt.date.today(), dt.time()).timestamp()
        return d.one("SELECT COUNT(*) AS n FROM videos WHERE kind='news' AND created_at >= ?", (start,))["n"]

    def _news_for_slot(self, ch: dict, d) -> dict | None:
        """A regular slot uses a confirmed story while today's news quota isn't used up."""
        if self._news_today(d) >= int(ch.get("news_per_day", 1) or 0):
            return None
        found = news.stories(d)
        return found[0] if found else None

    def rerender(self, ch: dict, video_id: str) -> None:
        """Make a video again with the owner's edits (script, title, voice, music, length, clips)."""
        d = db.for_channel(ch["id"])
        v = d.one("SELECT * FROM videos WHERE id=?", (int(video_id),))
        if not v or v["status"] not in ("review", "ready", "failed", "interrupted"):
            return
        plan = json.loads(v["plan_json"] or "{}") or {"topic": v["topic"], "angle": v["angle"], "hook": v["hook"],
                                                       "format": v["format"], "source": v["source"]}
        edits = json.loads(d.kv_get(f"edit_{v['id']}") or "{}") if isinstance(d.kv_get(f"edit_{v['id']}"), str) \
            else (d.kv_get(f"edit_{v['id']}") or {})
        plan.update({k: edits[k] for k in ("script", "title", "hook_text") if edits.get(k)})
        if edits.get("search_terms"):
            plan["_terms"] = [x.strip() for x in edits["search_terms"] if x.strip()]
        ch2 = dict(ch)
        for k in ("visual_style", "voice_name", "voice_rate", "music", "video_length", "captions", "style_pack", "fx_level"):
            if edits.get(k) not in (None, ""):
                ch2[k] = edits[k]
        md = {"title": edits.get("title") or v["title"], "description": edits.get("description") or v["description"],
              "tags": [x for x in (v["tags"] or "").split(",") if x]}
        if v["file"]:
            Path(v["file"]).unlink(missing_ok=True)
        d.execute("UPDATE videos SET script=?, title=?, description=?, status='generating', file='', error=NULL, "
                  "plan_json=? WHERE id=?", (plan.get("script", v["script"]), md["title"], md["description"],
                                             json.dumps(plan, ensure_ascii=False, default=str), v["id"]))
        self.mpt.ensure_up()
        try:
            path, qc = self._render(ch2, d, self._yt(ch), v["id"], plan, plan.get("_terms") or plan.get("search_terms") or [], md)
        except Exception as e:
            d.execute("UPDATE videos SET status='failed', error=? WHERE id=?", (str(e)[:500], v["id"]))
            raise
        d.execute("UPDATE videos SET status='review', file=? WHERE id=?", (str(path), v["id"]))
        d.kv_set(f"edit_{v['id']}", None)
        self._set(ch, f"👀 {t('st_waiting_review', self.lang)}: {md['title']}", 100)

    def clips(self, ch: dict, path: str) -> None:
        """Cut Shorts from any long video file the owner picked (they always wait for approval)."""
        L, d = self.lang, db.for_channel(ch["id"])
        src = Path(path)
        if not src.is_file():
            raise RuntimeError(f"file not found: {src.name}")
        self._set(ch, t("st_clips_find", L), 5)
        n = 3
        segs = clipcut.transcribe(src, ch.get("content_language", ""))
        wins = clipcut.best_windows(LLM(self.cfg), segs, n, 45, ch.get("content_language", "en")) if segs else []
        if not wins:
            wins = [{"start": s, "dur": dd, "title": f"{src.stem[:60]} #{k + 1}", "hook_text": ""}
                    for k, (s, dd) in enumerate(clipcut.highlights(self.cfg, src, n, 45))]
        vdir = config.channel_dir(ch["id"]) / "videos"
        made = 0
        for k, w in enumerate(wins):
            self._set(ch, f"{t('st_clips_cut', L)} {k + 1}/{len(wins)}", 20 + int(70 * k / max(1, len(wins))))
            out = vdir / f"clip-{dt.datetime.now():%Y%m%d-%H%M%S}-{k}.mp4"
            if not clipcut.reframe(self.cfg, src, w["start"], w["dur"], out, "track"):
                continue
            script = " ".join(s["text"] for s in segs if w["start"] <= s["start"] < w["start"] + w["dur"])
            d.execute("INSERT INTO videos(created_at,topic,angle,hook,script,title,description,tags,status,source,file,"
                      "kind,plan_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (time.time(), w["title"], "clip", w.get("hook_text", ""), script, w["title"] if "#shorts" in w["title"].lower() else (w["title"][:88] + " #Shorts"),
                       "", "", "review", "clip", str(out), "clip",
                       json.dumps({"srt": clipcut.srt_window(segs, w["start"], w["dur"])}, ensure_ascii=False)))
            made += 1
        self._set(ch, t("st_clips_done", L).format(n=made), 100)

