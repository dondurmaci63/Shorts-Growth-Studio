"""Runs the jobs (produce, trends, stats, report) for every channel, one at a time."""

from __future__ import annotations

import datetime as dt
import logging
import queue
import threading
import time
import traceback
from typing import Callable

from . import brain, config, db, errors, languages, updater
from .i18n import t
from .llm import LLM
from .mpt import MoneyPrinter
from .youtube import YouTube

log = logging.getLogger("shortsbot")

JOBS = ("produce", "trends", "stats", "report")


def youtube_for(channel_id: str) -> YouTube:
    return YouTube(config.channel_dir(channel_id) / "token.json")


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
        if self.cfg["moneyprinter"].get("auto_start"):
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
            try:
                getattr(self, name)(ch)
            except Exception as e:
                log.error("[%s] %s failed: %s\n%s", ch["name"], name, e, traceback.format_exc())
                errors.record(f"job:{name}", e)
                self._set(ch, f"{t('error', self.lang)} ({t('job_' + name, self.lang)}): {e}", 0)
                d.add_report("error", f"{t('error', self.lang)}: {t('job_' + name, self.lang)}",
                             f"{e}\n\n{traceback.format_exc()}")
            finally:
                self.busy = None
                self._notify()

    # ---------------------------------------------------------- schedule
    def _scheduler(self) -> None:
        while not self._stop.wait(30):
            for ch in list(self.cfg["channels"]):
                try:
                    self._tick(ch, dt.datetime.now())
                except Exception as e:
                    log.error("scheduler [%s]: %s", ch.get("name"), e)

    def _tick(self, ch: dict, now: dt.datetime) -> None:
        if not ch.get("autopilot", True):
            return
        d = db.for_channel(ch["id"])
        today = now.strftime("%Y-%m-%d")
        if d.kv_get("last_backup_day") != today:  # daily safety copy, last 7 kept
            d.kv_set("last_backup_day", today)
            try:
                updater.backup_database(d.path, ch["id"], keep=7)
            except Exception as e:
                log.warning("backup [%s]: %s", ch["name"], e)
        done = d.kv_get("slots_done", {})
        for slot_time in ch.get("upload_times", []):
            key = f"{today} {slot_time}"
            h, m = (int(x) for x in slot_time.split(":"))
            slot = now.replace(hour=h, minute=m, second=0, microsecond=0)
            # Run each slot once; catch up if the PC was asleep (< 3 hours late).
            if key not in done and slot <= now <= slot + dt.timedelta(hours=3):
                done[key] = time.time()
                d.kv_set("slots_done", {k: v for k, v in done.items() if k.startswith(today)})
                self.submit(ch["id"], "produce")
        if not youtube_for(ch["id"]).is_connected():
            return
        sch = self.cfg["schedule"]
        if self._due(d, "try_trends", sch.get("trend_scan_hours", 8) * 3600):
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
        if not llm.ready():
            raise RuntimeError(t("err_no_ai", L))
        yt._credentials()  # fail early if this channel is not connected
        self.mpt.ensure_up()

        self._set(ch, t("st_planning", L), 5)
        plan = brain.plan_video(llm, ch, d, L)
        md = brain.finalize_metadata(plan)
        vid = d.execute(
            "INSERT INTO videos(created_at,topic,angle,hook,script,title,description,tags,status,source)"
            " VALUES(?,?,?,?,?,?,?,?,?,?)",
            (time.time(), plan["topic"], plan["angle"], plan["hook"], plan["script"], md["title"],
             md["description"], ",".join(md["tags"]), "generating", plan["source"])).lastrowid
        log.info("Plan: %s | %s | %s", plan["topic"], md["title"], plan.get("why"))

        try:
            self._set(ch, f"{t('st_rendering', L)}: {plan['topic']}", 10)
            task = self.mpt.make_video(
                plan["topic"], plan["script"], plan["search_terms"], ch,
                self.cfg["stock"]["source"], self.cfg["moneyprinter"].get("max_generation_minutes", 30),
                on_progress=lambda p: self._set(ch, f"{t('st_rendering', L)}: %{p}", 10 + int(p * 0.6)))
            stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
            path = self.mpt.download(task["videos"][0], config.channel_dir(ch["id"]) / "videos" / f"{stamp}.mp4")
            d.execute("UPDATE videos SET status='ready', file=? WHERE id=?", (str(path), vid))

            self._set(ch, t("st_uploading", L), 75)
            yt_id = yt.upload(path, md["title"], md["description"], md["tags"], dict(ch),
                              on_progress=lambda p: self._set(ch, f"{t('st_uploading', L)}: %{p}",
                                                              75 + int(p * 0.25)))
            d.execute("UPDATE videos SET status='uploaded', youtube_id=?, uploaded_at=? WHERE id=?",
                      (yt_id, time.time(), vid))
            if ch.get("delete_after_upload"):
                path.unlink(missing_ok=True)
            self._set(ch, f"{t('st_uploaded', L)}: {md['title']}  →  youtube.com/shorts/{yt_id}", 100)
        except Exception as e:
            d.execute("UPDATE videos SET status='failed', error=? WHERE id=?", (str(e)[:500], vid))
            raise
        finally:
            config.save(self.cfg)  # keeps an auto-selected AI model

    def trends(self, ch: dict) -> None:
        L, d, yt = self.lang, db.for_channel(ch["id"]), youtube_for(ch["id"])
        self._set(ch, t("st_trends", L), 10)
        lng = ch.get("content_language", "en")
        rows = yt.trending_shorts(ch.get("trend_queries") or [ch["niche"]],
                                  ch.get("region_code") or languages.lang(lng)["region"], lng)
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
        self.stats(ch)
        self._set(ch, t("st_report", L), 70)
        brain.daily_report(LLM(self.cfg), ch, d, d.kv_get("channel"), L)
        self._set(ch, t("st_report_done", L), 100)
