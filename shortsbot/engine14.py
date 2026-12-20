"""1.4 jobs and hooks of the Engine: originality/policy, licences, A/B tests, cross-posting, long videos,
teasers and clips, news, comment management, competitors, weekly report, dry-run.

Kept apart from engine.py so each file stays readable; Engine inherits this class.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import shutil
import time
from pathlib import Path

from . import analytics, comments, config, db, edit, longform, media, news, originality, policy, quota, stock
from .i18n import t
from .llm import LLM

log = logging.getLogger("shortsbot")
WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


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
        return f"dry{int(time.time() * 1000) % 10**9}"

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
        # weekly long video
        if ch.get("longform") and ch.get("longform_day", "sat") in WEEKDAYS:
            h, m = (int(x) for x in (ch.get("longform_time") or "14:00").split(":"))
            week = now.strftime("%G-%V")
            if (WEEKDAYS[now.weekday()] == ch["longform_day"] and now.hour * 60 + now.minute >= h * 60 + m
                    and d.kv_get("longform_week") != week):
                d.kv_set("longform_week", week)
                self.submit(ch["id"], "longform")
        # news: read feeds every 2 hours, a hot story is made at once
        if ch.get("news") and self._due(d, "news_fetch", 2 * 3600):
            d.kv_set("news_fetch", time.time())
            self.submit(ch["id"], "news")
        # other platforms: posts that are due, and status checks of running posts
        if ch.get("platforms") and (d.one("SELECT id FROM publications WHERE status IN ('queued') AND due_at <= ? LIMIT 1",
                                          (time.time(),))
                                    or (self._due(d, "pub_check", 600) and d.one(
                                        "SELECT id FROM publications WHERE status='processing' LIMIT 1"))):
            d.kv_set("pub_check", time.time())
            self.submit(ch["id"], "publish")
        # weekly report (Monday morning in the audience's time zone)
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
        row = d.one("SELECT plan_json, thumb, kind FROM videos WHERE id=?", (vid,)) or {}
        try:
            plan = json.loads(row.get("plan_json") or "{}")
        except ValueError:
            plan = {}
        if ch.get("ab_titles", True) and plan.get("title_b"):
            title_b = plan["title_b"]
            if row.get("kind", "short") != "long" and "#shorts" not in title_b.lower() and len(title_b) + 8 <= 100:
                title_b += " #Shorts"
            analytics.start_ab(d, vid, yt_id, "title", [md["title"], title_b])
        if ch.get("ab_thumbnails", True) and row.get("thumb") and Path(row["thumb"]).exists():
            b = Path(row["thumb"]).with_name(Path(row["thumb"]).stem + "_b.jpg")
            if b.exists():
                analytics.start_ab(d, vid, yt_id, "thumbnail", [row["thumb"], str(b)])
        self._queue_posts(ch, d, vid, plan, md, publish_at)
        if row.get("kind") == "long":  # teaser and clips are released now, with a link to the long video
            link = {"tr": "Videonun tamamı", "es": "Video completo", "de": "Ganzes Video", "fr": "Vidéo complète",
                    "pt": "Vídeo completo"}.get(ch.get("content_language", "en"), "Full video")
            for c in d.query("SELECT id, description, kind FROM videos WHERE parent_id=? AND status='waiting'", (vid,)):
                desc = f"{(c['description'] or '').strip()}\n\n▶ {link}: https://youtu.be/{yt_id}".strip()
                d.execute("UPDATE videos SET description=?, status=?, priority=? WHERE id=?",
                          (desc[:4900], "review" if ch.get("review_before_publish") else "ready",
                           2 if c["kind"] == "teaser" else 1, c["id"]))

    # ------------------------------------------------------------ other platforms
    def _queue_posts(self, ch: dict, d, vid: int, plan: dict, md: dict, publish_at: str) -> None:
        targets = [p for p in ch.get("platforms") or [] if p in ("tiktok", "instagram")]
        kind = (d.one("SELECT kind FROM videos WHERE id=?", (vid,)) or {}).get("kind") or "short"
        if not targets or kind == "long":  # Reels / TikTok take vertical videos only
            return
        base = time.time()
        if publish_at:
            try:
                base = dt.datetime.fromisoformat(publish_at.replace("Z", "+00:00")).timestamp()
            except ValueError:
                pass
        delays = ch.get("platform_delay_minutes") or {}
        for p in targets:
            meta = {"title": md["title"].replace("#Shorts", "").strip(), "caption": plan.get("platform_caption") or "",
                    "description": md["description"], "hashtags": md.get("hashtags") or [], "cover_ms": 1200}
            d.execute("INSERT OR IGNORE INTO publications(video_id,platform,status,due_at,meta,updated_at) "
                      "VALUES(?,?,?,?,?,?)", (vid, p, "queued", base + 60 * int(delays.get(p, 60) or 0),
                                              json.dumps(meta, ensure_ascii=False), time.time()))

    def _pending_posts(self, d, vid: int) -> bool:
        return bool(d.one("SELECT id FROM publications WHERE video_id=? AND status IN ('queued','uploading') LIMIT 1",
                          (vid,)))

    def publish(self, ch: dict) -> None:
        """Post due videos to TikTok / Instagram and check running posts."""
        from . import platforms
        d = db.for_channel(ch["id"])
        for pub in d.query("SELECT p.*, v.file, v.title FROM publications p JOIN videos v ON v.id=p.video_id "
                           "WHERE p.status='queued' AND p.due_at <= ? ORDER BY p.due_at LIMIT 5", (time.time(),)):
            pl = platforms.publisher(pub["platform"], self.cfg, ch)
            missing = [] if getattr(self, "dry_run", False) else pl.missing()
            if missing:
                d.execute("UPDATE publications SET detail=?, updated_at=? WHERE id=?",
                          ("setup needed: " + ", ".join(missing), time.time(), pub["id"]))
                continue
            f = Path(pub["file"] or "")
            if not f.exists():
                d.execute("UPDATE publications SET status='failed', detail='video file missing', updated_at=? WHERE id=?",
                          (time.time(), pub["id"]))
                continue
            mark = policy.platform_mark(_tags(self.cfg, f))
            if mark:
                d.execute("UPDATE publications SET status='rejected', detail=?, updated_at=? WHERE id=?",
                          (f"carries a {mark} mark, not reposted", time.time(), pub["id"]))
                continue
            self._set(ch, f"⬆ {pub['platform']}: {pub['title'][:50]}", 50)
            d.execute("UPDATE publications SET status='uploading', updated_at=? WHERE id=?", (time.time(), pub["id"]))
            try:
                if getattr(self, "dry_run", False):
                    rid = "dry"
                else:
                    rid = pl.publish(f, json.loads(pub["meta"] or "{}"))
                d.execute("UPDATE publications SET status='processing', remote_id=?, detail='', updated_at=? WHERE id=?",
                          (rid, time.time(), pub["id"]))
            except Exception as e:
                d.execute("UPDATE publications SET status='failed', detail=?, updated_at=? WHERE id=?",
                          (str(e)[:300], time.time(), pub["id"]))
                log.warning("%s post failed: %s", pub["platform"], e)
        for pub in d.query("SELECT * FROM publications WHERE status='processing' LIMIT 20"):
            try:
                state, detail = ("live", "") if pub["remote_id"] == "dry" else \
                    platforms.publisher(pub["platform"], self.cfg, ch).status(pub["remote_id"])
            except Exception as e:
                state, detail = "processing", str(e)[:200]
            if pub["platform"] == "instagram" and detail.startswith("media:"):
                d.execute("UPDATE publications SET remote_id=? WHERE id=?", (detail, pub["id"]))
                detail = ""
            d.execute("UPDATE publications SET status=?, detail=?, updated_at=? WHERE id=?",
                      (state, detail, time.time(), pub["id"]))
        if ch.get("delete_after_upload"):
            for v in d.query("SELECT id, file FROM videos WHERE status='uploaded' AND file != '' AND id NOT IN "
                             "(SELECT video_id FROM publications WHERE status IN ('queued','uploading','processing'))"):
                if d.one("SELECT id FROM publications WHERE video_id=? LIMIT 1", (v["id"],)):
                    Path(v["file"]).unlink(missing_ok=True)
                    d.execute("UPDATE videos SET file='' WHERE id=?", (v["id"],))
        self._set(ch, t("st_posts_done", self.lang), 100)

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
        for k in ("voice_name", "voice_rate", "music", "video_length", "captions", "style_pack", "fx_level"):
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

    # ------------------------------------------------------------ long videos, teasers, clips
    def longform(self, ch: dict) -> None:
        L, d, yt = self.lang, db.for_channel(ch["id"]), self._yt(ch)
        llm = LLM(self.cfg)
        if not llm.ready():
            from .engine import SetupError
            raise SetupError(t("err_no_ai", L))
        self.mpt.ensure_up()
        self._set(ch, t("st_long_plan", L), 3)
        plan = longform.plan_long(llm, ch, d, L, int(ch.get("longform_minutes", 6) or 6))
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        vdir = config.channel_dir(ch["id"]) / "videos"
        work = vdir / f"{stamp}.long"
        work.mkdir(parents=True, exist_ok=True)
        vid = d.execute("INSERT INTO videos(created_at,topic,angle,hook,script,title,description,tags,status,source,"
                        "format,kind,sensitive,plan_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (time.time(), plan["topic"], "", plan["chapters"][0]["script"][:200],
                         "\n\n".join(c["script"] for c in plan["chapters"]), plan["title"][:100], plan["description"],
                         ",".join(plan.get("tags") or []), "generating", "longform", "long", "long",
                         plan.get("sensitive") or "", json.dumps(plan, ensure_ascii=False))).lastrowid
        parts, titles = [], []
        try:
            n = len(plan["chapters"])
            for i, c in enumerate(plan["chapters"]):
                self._set(ch, f"{t('st_long_render', L)} {i + 1}/{n}: {c['title'][:40]}", 5 + int(80 * i / n))
                clips = self._clips_for(ch, d, vid, c["search_terms"], landscape=True)
                task = self.mpt.make_video(c["title"], c["script"], c["search_terms"], ch,
                                           self.cfg["stock"]["source"],
                                           self.cfg["moneyprinter"].get("max_generation_minutes", 30) * 2,
                                           music=self._music_for(ch), materials=clips, aspect="16:9")
                p = self.mpt.download(task["videos"][0], work / f"ch{i}.mp4")
                parts.append(p)
                titles.append(c["title"])
            self._set(ch, t("st_long_join", L), 86)
            out = vdir / f"{stamp}.long.mp4"
            durs = longform.join_chapters(self.cfg, ch, parts, titles, out)
            info = self._channel_brand(d, yt) if (ch.get("watermark", True) or ch.get("outro", True)) else {}
            if ch.get("watermark", True) or ch.get("outro", True):
                edit.brand.apply(self.cfg, ch, out, info.get("title") or ch.get("youtube_title", ""), info.get("thumbnail", ""))
            edit.wrap_clips(self.cfg, ch, out, landscape=True)
            chapters = longform.chapter_lines(titles, durs)
            desc = plan["description"].strip()
            if chapters:
                desc += "\n\n" + chapters
            tags = " ".join("#" + h.lstrip("#").replace(" ", "") for h in (plan.get("hashtags") or [])[:3])
            if tags:
                desc += "\n\n" + tags
            md = {"title": plan["title"][:100], "description": desc[:4900], "tags": plan.get("tags") or []}
            if plan.get("sensitive") in ("health", "finance", "legal") and ch.get("sensitive_guard", True):
                md["description"] = ("ℹ️ " + policy.disclaimer(plan["sensitive"], ch.get("content_language", "en"))
                                     + "\n\n" + md["description"])[:4900]
            thumb = longform.thumbnail_long(self.cfg, ch, out, plan.get("thumbnail_text") or plan["title"],
                                            vdir / f"{stamp}.long.jpg", at=min(30.0, sum(durs) / 3))
            d.execute("UPDATE videos SET status='ready', file=?, title=?, description=?, thumb=?, chapters=? WHERE id=?",
                      (str(out), md["title"], md["description"], str(thumb or ""), chapters, vid))
            self._make_children(ch, d, vid, plan, out, durs)
        except Exception as e:
            d.execute("UPDATE videos SET status='failed', error=? WHERE id=?", (str(e)[:500], vid))
            raise
        finally:
            shutil.rmtree(work, ignore_errors=True)
        check = {"verdict": "off", "issues": [], "score": None}
        if self._needs_review(ch, d, vid, dict(plan, script=""), md, check, []):
            d.execute("UPDATE videos SET status='review' WHERE id=?", (vid,))
            self._set(ch, f"👀 {t('st_waiting_review', L)}: {md['title']}", 100)
            return
        self._upload(ch, d, yt, vid, out, md)

    def _make_children(self, ch: dict, d, parent: int, plan: dict, video: Path, durs: list[float]) -> None:
        """Teaser + extra clips from a long video; they wait for the long video, then post like Shorts."""
        starts = [sum(durs[:i]) for i in range(len(durs))]
        picks = []
        if ch.get("teaser", True) and plan.get("teaser"):
            tz = plan["teaser"]
            i = max(1, min(len(durs) - 1, int(tz.get("chapter") or 1)))
            picks.append(("teaser", i, tz.get("title") or plan["title"], tz.get("hook_text") or "",
                          tz.get("description") or ""))
        for i in (plan.get("clip_chapters") or [])[: int(ch.get("clips_per_long", 2) or 0)]:
            if 0 < int(i) < len(durs) and all(int(i) != p[1] for p in picks):
                c = plan["chapters"][int(i)]
                picks.append(("clip", int(i), c["title"], "", plan["description"][:200]))
        vdir = video.parent
        for kind, i, title, hook, desc in picks:
            dur = max(20.0, min(58.0, durs[i] - 1.0))
            out = vdir / f"{video.stem}.{kind}{i}.mp4"
            if not longform.reframe(self.cfg, video, starts[i] + 0.5, dur, out, "track"):
                continue
            md_title = title if "#shorts" in title.lower() else (title[:88] + " #Shorts")[:100]
            d.execute("INSERT INTO videos(created_at,topic,angle,hook,script,title,description,tags,status,source,file,"
                      "kind,parent_id,plan_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (time.time(), plan["topic"], kind, hook, plan["chapters"][i]["script"], md_title, desc,
                       ",".join(plan.get("tags") or []), "waiting", "longform", str(out), kind, parent,
                       json.dumps({"hook_text": hook, "title_b": ""}, ensure_ascii=False)))

    def clips(self, ch: dict, path: str) -> None:
        """Cut Shorts from any long video file the owner picked (they always wait for approval)."""
        L, d = self.lang, db.for_channel(ch["id"])
        src = Path(path)
        if not src.is_file():
            raise RuntimeError(f"file not found: {src.name}")
        self._set(ch, t("st_clips_find", L), 5)
        n = max(1, int(ch.get("clips_per_long", 2) or 2) + 1)
        segs = longform.transcribe(src, ch.get("content_language", ""))
        wins = longform.best_windows(LLM(self.cfg), segs, n, 45, ch.get("content_language", "en")) if segs else []
        if not wins:
            wins = [{"start": s, "dur": dd, "title": f"{src.stem[:60]} #{k + 1}", "hook_text": ""}
                    for k, (s, dd) in enumerate(longform.highlights(self.cfg, src, n, 45))]
        vdir = config.channel_dir(ch["id"]) / "videos"
        made = 0
        for k, w in enumerate(wins):
            self._set(ch, f"{t('st_clips_cut', L)} {k + 1}/{len(wins)}", 20 + int(70 * k / max(1, len(wins))))
            out = vdir / f"clip-{dt.datetime.now():%Y%m%d-%H%M%S}-{k}.mp4"
            if not longform.reframe(self.cfg, src, w["start"], w["dur"], out, "track"):
                continue
            script = " ".join(s["text"] for s in segs if w["start"] <= s["start"] < w["start"] + w["dur"])
            d.execute("INSERT INTO videos(created_at,topic,angle,hook,script,title,description,tags,status,source,file,"
                      "kind,plan_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (time.time(), w["title"], "clip", w.get("hook_text", ""), script, w["title"] if "#shorts" in w["title"].lower() else (w["title"][:88] + " #Shorts"),
                       "", "", "review", "clip", str(out), "clip",
                       json.dumps({"srt": longform.srt_window(segs, w["start"], w["dur"])}, ensure_ascii=False)))
            made += 1
        self._set(ch, t("st_clips_done", L).format(n=made), 100)


def _tags(cfg: dict, video: Path) -> dict:
    """Container / stream tags of a file (to spot other platforms' marks)."""
    import subprocess
    import sys
    ffmpeg = edit.brand.find_ffmpeg(cfg)
    if not ffmpeg:
        return {}
    probe = str(Path(ffmpeg).with_name(Path(ffmpeg).name.replace("ffmpeg", "ffprobe")))
    try:
        out = subprocess.run([probe, "-v", "quiet", "-print_format", "json", "-show_format", str(video)],
                             capture_output=True, text=True, timeout=30,
                             creationflags=0x08000000 if sys.platform == "win32" else 0).stdout
        return (json.loads(out or "{}").get("format") or {}).get("tags") or {}
    except (OSError, ValueError, subprocess.SubprocessError):
        p = edit.run([ffmpeg, "-hide_banner", "-i", str(video)], timeout=30)
        return {"raw": (p.stderr or "")[:2000]}
