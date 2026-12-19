"""Runs the jobs (produce, trends, stats, report) for every channel, one at a time."""

from __future__ import annotations

import datetime as dt
import logging
import queue
import threading
import time
import traceback
from pathlib import Path
from typing import Callable

from . import brain, config, db, errors, languages, power, quota, updater
from .i18n import pct
from .i18n import t
from .llm import LLM, LLMBusy
from .mpt import MoneyPrinter
from .youtube import YouTube, YouTubeError

log = logging.getLogger("shortsbot")

JOBS = ("produce", "trends", "analyze", "stats", "report", "approve")


MUSIC_TYPES = (".mp3", ".m4a", ".aac", ".wav", ".flac", ".ogg", ".opus")


class SetupError(RuntimeError):
    """Something the user must set up (not a bug): not connected, no AI key..."""


def is_temporary(e: Exception) -> bool:
    import requests
    return isinstance(e, (LLMBusy, requests.ConnectionError, requests.Timeout))


def youtube_for(channel_id: str) -> YouTube:
    return YouTube(config.channel_dir(channel_id) / "token.json")


_connected_cache: dict[str, tuple[float, bool]] = {}


def is_connected(channel_id: str, max_age: float = 600) -> bool:
    """Cached check (reading the token from disk every 30 s wastes energy)."""
    hit = _connected_cache.get(channel_id)
    if hit and time.time() - hit[0] < max_age:
        return hit[1]
    ok = youtube_for(channel_id).is_connected()
    _connected_cache[channel_id] = (time.time(), ok)
    return ok


def forget_connection(channel_id: str) -> None:
    _connected_cache.pop(channel_id, None)


class Engine:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.jobs: queue.Queue = queue.Queue()
        self.busy: tuple[str, str] | None = None
        self.status = ""
        self.progress = 0
        self.listeners: list[Callable[[], None]] = []
        self._stop = threading.Event()
        self._queued: set[tuple[str, str]] = set()
        self.mpt = MoneyPrinter(cfg)

    @property
    def lang(self) -> str:
        return self.cfg["ui"]["language"]

    # ----------------------------------------------------------- plumbing
    def reload(self, cfg: dict) -> None:
        proc = self.mpt._proc
        self.cfg = cfg
        self.mpt = MoneyPrinter(cfg)
        self.mpt._proc = proc

    def _notify(self) -> None:
        for fn in list(self.listeners):
            try:
                fn()
            except Exception:
                pass

    def _set(self, ch: dict, status: str, progress: int | None = None) -> None:
        self.status = f"[{ch['name']}] {status}"
        if progress is not None:
            self.progress = progress
        log.info(self.status)
        self._notify()

    def submit(self, channel_id: str, name: str) -> bool:
        key = (channel_id, name)
        if key in self._queued:
            return False
        self._queued.add(key)
        self.jobs.put(key)
        self._notify()
        return True

    def start(self) -> None:
        threading.Thread(target=self._worker, daemon=True, name="worker").start()
        threading.Thread(target=self._scheduler, daemon=True, name="scheduler").start()
        m = self.cfg["moneyprinter"]
        # Always-on mode only when idle stop is off; otherwise the engine starts when a video is made.
        if m.get("auto_start") and not int(m.get("idle_stop_minutes", 10) or 0):
            threading.Thread(target=self.mpt.start_server, daemon=True).start()

    def stop(self) -> None:
        self._stop.set()
        self.mpt.stop_server()

    def _channel(self, channel_id: str) -> dict | None:
        return next((c for c in self.cfg["channels"] if c["id"] == channel_id), None)

    def _worker(self) -> None:
        while not self._stop.is_set():
            try:
                cid, name = self.jobs.get(timeout=1)
            except queue.Empty:
                continue
            self._queued.discard((cid, name))
            ch = self._channel(cid)
            if not ch:
                continue
            self.busy = (cid, name)
            self._notify()
            d = db.for_channel(cid)
            if self.cfg["schedule"].get("keep_awake", True):
                power.keep_awake(True)
            base, _, arg = name.partition(":")
            try:
                getattr(self, base)(ch, *([arg] if arg else []))
                if base in ("produce", "trends", "analyze"):
                    d.kv_set(f"{base}_retry", None)
                    if base == "trends":
                        d.kv_set("analyze_retry", None)
            except Exception as e:
                temporary = is_temporary(e)
                log.error("[%s] %s failed: %s\n%s", ch["name"], name, e, traceback.format_exc())
                if not temporary and not isinstance(e, SetupError):  # only real bugs go to the bug report
                    errors.record(f"job:{base}", e)
                reason = t("err_ai_busy", self.lang) if isinstance(e, LLMBusy) else e
                msg = f"{t('error', self.lang)} ({t('job_' + base, self.lang)}): {reason}"
                if temporary and base in ("produce", "trends", "analyze"):
                    if base == "trends" and d.kv_get("last_trends", 0) > time.time() - 600:
                        base = "analyze"  # trends were saved, only the AI analysis needs a retry
                    retry = d.kv_get(f"{base}_retry") or {"n": 0}
                    if retry["n"] < 3:  # a busy AI service or a network blip: try again in 20 minutes
                        d.kv_set(f"{base}_retry", {"n": retry["n"] + 1, "at": time.time() + 1200})
                        msg += "  " + t("will_retry", self.lang)
                self._set(ch, msg, 0)
                d.add_report("error", f"{t('error', self.lang)}: {t('job_' + base, self.lang)}",
                             f"{e}\n\n{traceback.format_exc()}")
            finally:
                power.keep_awake(False)
                self.busy = None
                self._notify()

    # ---------------------------------------------------------- schedule
    def _scheduler(self) -> None:
        while not self._stop.wait(45):
            for ch in list(self.cfg["channels"]):
                try:
                    self._tick(ch, dt.datetime.now())
                except Exception as e:
                    log.error("scheduler [%s]: %s", ch.get("name"), e)
            try:
                self._housekeeping()
            except Exception as e:
                log.error("housekeeping: %s", e)

    def _housekeeping(self) -> None:
        # Stop the video engine when it has been idle for a while (saves RAM, CPU and power).
        idle = int(self.cfg["moneyprinter"].get("idle_stop_minutes", 10) or 0)
        if (idle and self.mpt.started_by_us and not self.busy and self.jobs.empty()
                and time.time() - self.mpt.last_used > idle * 60):
            self.mpt.stop_server()

    def _cleanup(self, ch: dict, d) -> None:
        """Daily: remove old local video files and very old stats rows."""
        days = int(self.cfg["schedule"].get("keep_videos_days", 14) or 0)
        if days:
            for r in d.query("SELECT id, file FROM videos WHERE status='uploaded' AND file IS NOT NULL "
                             "AND file != '' AND uploaded_at < ?", (time.time() - days * 86400,)):
                try:
                    Path(r["file"]).unlink(missing_ok=True)
                except OSError:
                    continue
                d.execute("UPDATE videos SET file='' WHERE id=?", (r["id"],))
        d.execute("DELETE FROM stats WHERE taken_at < ?", (time.time() - 120 * 86400,))

    def _tick(self, ch: dict, now: dt.datetime) -> None:
        d = db.for_channel(ch["id"])
        today = now.strftime("%Y-%m-%d")
        if d.kv_get("last_backup_day") != today:  # daily safety copy + cleanup, last 7 kept
            d.kv_set("last_backup_day", today)
            try:
                updater.backup_database(d.path, ch["id"], keep=7)
                self._cleanup(ch, d)
            except Exception as e:
                log.warning("backup [%s]: %s", ch["name"], e)
        if not ch.get("autopilot", True) or self.cfg["schedule"].get("paused"):
            return
        waiting_for_power = self.cfg["schedule"].get("pause_on_battery", True) and power.on_battery()
        connected = is_connected(ch["id"])
        for job in ("produce", "trends", "analyze"):
            retry = d.kv_get(f"{job}_retry")
            if retry and retry.get("at") and time.time() >= retry["at"] and connected and not waiting_for_power:
                d.kv_set(f"{job}_retry", {"n": retry["n"], "at": None})
                self.submit(ch["id"], job)
        done = d.kv_get("slots_done", {})
        for slot_time in ch.get("upload_times", []):
            key = f"{today} {slot_time}"
            h, m = (int(x) for x in slot_time.split(":"))
            slot = now.replace(hour=h, minute=m, second=0, microsecond=0)
            # Run each slot once; catch up if the PC was asleep (< 3 hours late).
            if key not in done and slot <= now <= slot + dt.timedelta(hours=3):
                if waiting_for_power or not connected:  # try again later (charger / YouTube login)
                    continue
                done[key] = time.time()
                d.kv_set("slots_done", {k: v for k, v in done.items() if k.startswith(today)})
                self.submit(ch["id"], "produce")
        if not connected:
            return
        sch = self.cfg["schedule"]
        cost = 100 * len(ch.get("trend_queries") or [1]) + 2
        if (self._due(d, "try_trends", sch.get("trend_scan_hours", 8) * 3600)
                and quota.can_spend(cost, sch.get("quota_limit", 10000))):
            d.kv_set("try_trends", time.time())
            self.submit(ch["id"], "trends")
        if self._due(d, "try_stats", sch.get("stats_refresh_hours", 2) * 3600):
            d.kv_set("try_stats", time.time())
            self.submit(ch["id"], "stats")
        h, m = (int(x) for x in ch.get("daily_report_time", "23:30").split(":"))
        has_videos = d.one("SELECT 1 AS x FROM videos WHERE status='uploaded' LIMIT 1")
        if (has_videos and now >= now.replace(hour=h, minute=m, second=0, microsecond=0)
                and d.kv_get("last_report_day") != today):
            d.kv_set("last_report_day", today)
            self.submit(ch["id"], "report")

    @staticmethod
    def _due(d, key: str, every_seconds: float) -> bool:
        return time.time() - (d.kv_get(key, 0) or 0) >= every_seconds

    # -------------------------------------------------------------- jobs
    def produce(self, ch: dict) -> None:
        L, d, yt = self.lang, db.for_channel(ch["id"]), youtube_for(ch["id"])
        llm = LLM(self.cfg)
        self._set(ch, t("st_checking", L), 2)
        try:
            yt._credentials()  # fail early if this channel is not connected
        except YouTubeError as e:
            raise SetupError(t("err_not_connected", L)) from e
        # A video that rendered but failed to upload is uploaded first (no wasted render).
        pending = d.one("SELECT * FROM videos WHERE status='ready' AND youtube_id IS NULL AND file != '' "
                        "AND created_at > ? ORDER BY id LIMIT 1", (time.time() - 3 * 86400,))
        if pending and Path(pending["file"]).exists():
            md = {"title": pending["title"], "description": pending["description"],
                  "tags": [x for x in (pending["tags"] or "").split(",") if x]}
            self._upload(ch, d, yt, pending["id"], Path(pending["file"]), md)
            return
        if not llm.ready():
            raise SetupError(t("err_no_ai", L))
        self.mpt.ensure_up()

        self._set(ch, t("st_planning", L), 5)
        try:
            plan, check = self._plan_checked(ch, d, llm)
        finally:
            config.save(self.cfg)  # keeps an auto-selected AI model
        md = brain.finalize_metadata(plan)
        notes = check["verdict"] + (": " + "; ".join(check["issues"]) if check.get("issues") else "")
        vid = d.execute(
            "INSERT INTO videos(created_at,topic,angle,hook,script,title,description,tags,status,source,"
            "format,check_notes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (time.time(), plan["topic"], plan["angle"], plan["hook"], plan["script"], md["title"],
             md["description"], ",".join(md["tags"]), "generating", plan["source"], plan.get("format"),
             notes[:1000])).lastrowid
        brain.remember_format(d, plan.get("format", ""))
        log.info("Plan [%s, check %s]: %s | %s | %s", plan.get("format"), check["verdict"], plan["topic"],
                 md["title"], plan.get("why"))

        try:
            self._set(ch, f"{t('st_rendering', L)}: {plan['topic']}", 10)
            task = self.mpt.make_video(
                plan["topic"], plan["script"], plan["search_terms"], ch,
                self.cfg["stock"]["source"], self.cfg["moneyprinter"].get("max_generation_minutes", 30),
                music=self._music_for(ch),
                on_progress=lambda p: self._set(ch, f"{t('st_rendering', L)}: {pct(p, L)}", 10 + int(p * 0.6)))
            stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
            path = self.mpt.download(task["videos"][0], config.channel_dir(ch["id"]) / "videos" / f"{stamp}.mp4")
            if not path.exists() or path.stat().st_size < 10_000:
                raise RuntimeError("The rendered video file is empty or broken.")
            d.execute("UPDATE videos SET status='ready', file=? WHERE id=?", (str(path), vid))
            self.mpt.last_used = time.time()
        except Exception as e:
            d.execute("UPDATE videos SET status='failed', error=? WHERE id=?", (str(e)[:500], vid))
            raise
        if ch.get("review_before_publish") or check["verdict"] == "risky":
            d.execute("UPDATE videos SET status='review' WHERE id=?", (vid,))
            self._set(ch, f"👀 {t('st_waiting_review', L)}: {md['title']}", 100)
            return
        self._upload(ch, d, yt, vid, path, md)

    def approve(self, ch: dict, video_id: str) -> None:
        """Upload a video the owner approved on the Videos tab."""
        d, yt = db.for_channel(ch["id"]), youtube_for(ch["id"])
        v = d.one("SELECT * FROM videos WHERE id=? AND status='review'", (int(video_id),))
        if not v:
            return
        if not v["file"] or not Path(v["file"]).exists():
            d.execute("UPDATE videos SET status='failed', error=? WHERE id=?", ("video file missing", v["id"]))
            raise RuntimeError("The video file is missing, it can't be uploaded.")
        try:
            yt._credentials()
        except YouTubeError as e:
            raise SetupError(t("err_not_connected", self.lang)) from e
        md = {"title": v["title"], "description": v["description"],
              "tags": [x for x in (v["tags"] or "").split(",") if x]}
        self._upload(ch, d, yt, v["id"], Path(v["file"]), md)

    def _plan_checked(self, ch: dict, d, llm) -> tuple[dict, dict]:
        """Plan, make sure it isn't a repeat, then fact-check (fixes applied, risky plans re-planned once)."""
        L = self.lang
        avoid = None
        for attempt in range(2):
            plan = brain.plan_video(llm, ch, d, L, avoid=avoid)
            repeat = brain.too_similar(plan, d)
            if repeat and attempt == 0 and plan.get("source") != "owner":
                log.info("Plan too close to an old video (%s), planning again", repeat)
                avoid = repeat
                continue
            if not ch.get("fact_check", True):
                return plan, {"verdict": "off", "issues": []}
            self._set(ch, t("st_fact_check", L), 8)
            check = brain.fact_check(llm, ch, plan)
            if check["verdict"] == "fixed":
                plan["script"] = check.get("script") or plan["script"]
                plan["title"] = check.get("title") or plan["title"]
            if check["verdict"] == "risky" and attempt == 0 and plan.get("source") != "owner":
                log.info("Fact check flagged the plan as risky (%s), planning again", check.get("issues"))
                avoid = plan["topic"]
                continue
            return plan, check
        return plan, check

    def _music_for(self, ch: dict) -> dict:
        """Background music that can't cause copyright claims."""
        mode = ch.get("music", "none")
        if mode == "engine":
            return {"bgm_type": "random"}
        if mode == "own":
            folder = Path(self.cfg["stock"].get("music_folder") or "")
            files = [p for p in folder.glob("*") if p.suffix.lower() in MUSIC_TYPES] \
                if folder.is_dir() else []
            if files:
                import random
                f = self.mpt.import_music(random.choice(files))
                if f:
                    return {"bgm_type": "random", "bgm_file": f}
            log.warning("No music files found in the music folder, making the video without music")
        return {"bgm_type": ""}

    def _upload(self, ch: dict, d, yt, vid: int, path: Path, md: dict) -> None:
        L = self.lang
        self._set(ch, t("st_uploading", L), 75)
        try:
            yt_id = yt.upload(path, md["title"], md["description"], md["tags"], dict(ch),
                              on_progress=lambda p: self._set(ch, f"{t('st_uploading', L)}: {pct(p, L)}",
                                                              75 + int(p * 0.25)))
        except Exception as e:
            # Keep the file and status 'ready': the next slot uploads it without rendering again.
            d.execute("UPDATE videos SET error=? WHERE id=?", (str(e)[:500], vid))
            raise
        quota.spend(uploads=1)
        d.execute("UPDATE videos SET status='uploaded', youtube_id=?, uploaded_at=?, error=NULL WHERE id=?",
                  (yt_id, time.time(), vid))
        if ch.get("delete_after_upload"):
            path.unlink(missing_ok=True)
            d.execute("UPDATE videos SET file='' WHERE id=?", (vid,))
        self._set(ch, f"{t('st_uploaded', L)}: {md['title']}  →  youtube.com/shorts/{yt_id}", 100)

    def trends(self, ch: dict) -> None:
        L, d, yt = self.lang, db.for_channel(ch["id"]), youtube_for(ch["id"])
        self._set(ch, t("st_trends", L), 10)
        lng = ch.get("content_language", "en")
        queries = ch.get("trend_queries") or [ch["niche"]]
        rows = yt.trending_shorts(queries, ch.get("region_code") or languages.lang(lng)["region"], lng,
                                  category_id=ch.get("category_id", ""))
        quota.spend(units=100 * len(queries) + 2)
        now = time.time()
        d.executemany(
            "INSERT INTO trends(youtube_id,scanned_at,title,channel,query,views,likes,comments,"
            "published_at,age_hours,views_per_hour,tags) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            [(r["youtube_id"], now, r["title"], r["channel"], r["query"], r["views"], r["likes"],
              r["comments"], r["published_at"], r["age_hours"], r["views_per_hour"], r["tags"])
             for r in rows])
        d.execute("DELETE FROM trends WHERE scanned_at < ?", (now - 14 * 86400,))
        d.kv_set("last_trends", now)
        self._set(ch, t("st_trends_found", L).format(n=len(rows)), 60)
        self.analyze(ch)

    def analyze(self, ch: dict) -> None:
        """AI analysis of the saved trends (retried on its own, so no extra YouTube quota is spent)."""
        L, d = self.lang, db.for_channel(ch["id"])
        llm = LLM(self.cfg)
        if llm.ready():
            brain.analyze_trends(llm, ch, d, L)
        self._set(ch, t("st_trends_done", L), 100)

    def stats(self, ch: dict) -> None:
        L, d, yt = self.lang, db.for_channel(ch["id"]), youtube_for(ch["id"])
        self._set(ch, t("st_stats", L), 10)
        try:
            info = yt.channel_info()
            d.kv_set("channel", info)
            if ch.get("youtube_title") != info["title"]:
                ch["youtube_title"] = info["title"]
                config.save(self.cfg)
        except Exception as e:
            log.warning("channel info: %s", e)
        rows = d.query("SELECT youtube_id, uploaded_at FROM videos WHERE status='uploaded' "
                       "AND uploaded_at >= ?", (time.time() - 60 * 86400,))
        ids = [r["youtube_id"] for r in rows]
        quota.spend(units=2 + (len(ids) + 49) // 50)
        if ids:
            stats = yt.video_stats(ids)
            try:
                first = min(r["uploaded_at"] for r in rows)
                extra = yt.analytics_per_video(ids, dt.date.fromtimestamp(first))
            except Exception as e:
                log.warning("Analytics API: %s", e)
                extra = {}
            now = time.time()
            d.executemany(
                "INSERT INTO stats(youtube_id,taken_at,views,likes,comments,avg_view_duration,"
                "avg_view_pct,subs_gained) VALUES(?,?,?,?,?,?,?,?)",
                [(i, now, s["views"], s["likes"], s["comments"],
                  extra.get(i, {}).get("avg_view_duration"), extra.get(i, {}).get("avg_view_pct"),
                  extra.get(i, {}).get("subs_gained")) for i, s in stats.items()])
            self._set(ch, t("st_comments", L), 60)
            recent = [r["youtube_id"] for r in rows if r["uploaded_at"] >= time.time() - 14 * 86400]
            quota.spend(units=len(recent))
            for i in recent:
                for c in yt.comments(i):
                    d.execute(
                        "INSERT OR IGNORE INTO comments(comment_id,youtube_id,author,text,likes,"
                        "published_at,fetched_at) VALUES(?,?,?,?,?,?,?)",
                        (c["comment_id"], i, c["author"], c["text"], c["likes"],
                         c["published_at"], time.time()))
        d.kv_set("last_stats", time.time())
        self._set(ch, t("st_stats_done", L), 100)

    def report(self, ch: dict) -> None:
        L, d = self.lang, db.for_channel(ch["id"])
        if time.time() - (d.kv_get("last_stats", 0) or 0) > 3600:  # fresh enough? skip extra API calls
            self.stats(ch)
        self._set(ch, t("st_report", L), 70)
        brain.daily_report(LLM(self.cfg), ch, d, d.kv_get("channel"), L)
        self._set(ch, t("st_report_done", L), 100)
