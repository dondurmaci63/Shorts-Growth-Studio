"""Runs the jobs (produce, trends, stats, report) and the daily schedule."""

from __future__ import annotations

import datetime as dt
import logging
import queue
import threading
import time
import traceback
from typing import Callable

from . import brain, config, db, youtube
from .llm import LLM
from .mpt import MoneyPrinter

log = logging.getLogger("shortsbot")


class Engine:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.jobs: queue.Queue = queue.Queue()
        self.busy: str | None = None
        self.status = "Hazır"
        self.progress = 0
        self.listeners: list[Callable[[], None]] = []
        self._stop = threading.Event()
        self._queued: set[str] = set()
        self.mpt = MoneyPrinter(cfg)

    # ----------------------------------------------------------- plumbing
    def reload(self, cfg: dict) -> None:
        self.cfg = cfg
        self.mpt = MoneyPrinter(cfg)

    def _notify(self) -> None:
        for fn in list(self.listeners):
            try:
                fn()
            except Exception:
                pass

    def _set(self, status: str, progress: int | None = None) -> None:
        self.status = status
        if progress is not None:
            self.progress = progress
        log.info(status)
        self._notify()

    def submit(self, name: str) -> bool:
        """Queue a job by name; ignored if the same job is already waiting."""
        if name in self._queued:
            return False
        self._queued.add(name)
        self.jobs.put(name)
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

    def _worker(self) -> None:
        handlers = {
            "produce": self.produce,
            "trends": self.scan_trends,
            "stats": self.refresh_stats,
            "report": self.make_report,
        }
        while not self._stop.is_set():
            try:
                name = self.jobs.get(timeout=1)
            except queue.Empty:
                continue
            self._queued.discard(name)
            self.busy = name
            self._notify()
            try:
                handlers[name]()
            except Exception as e:
                log.error("%s failed: %s\n%s", name, e, traceback.format_exc())
                self._set(f"Hata ({name}): {e}", 0)
                db.add_report("error", f"Hata: {name}", f"{e}\n\n{traceback.format_exc()}")
            finally:
                self.busy = None
                self._notify()

    # ---------------------------------------------------------- schedule
    def _scheduler(self) -> None:
        while not self._stop.wait(30):
            try:
                self._tick(dt.datetime.now())
            except Exception as e:
                log.error("scheduler: %s", e)

    def _tick(self, now: dt.datetime) -> None:
        sch = self.cfg["schedule"]
        if not sch.get("enabled", True):
            return
        today = now.strftime("%Y-%m-%d")
        done = db.kv_get("slots_done", {})
        for t in sch.get("upload_times", []):
            key = f"{today} {t}"
            h, m = (int(x) for x in t.split(":"))
            slot = now.replace(hour=h, minute=m, second=0, microsecond=0)
            # Run a slot once, also catching up if the PC was asleep (<3h late).
            if key not in done and slot <= now <= slot + dt.timedelta(hours=3):
                done[key] = time.time()
                db.kv_set("slots_done", {k: v for k, v in done.items() if k.startswith(today)})
                self.submit("produce")
        if not youtube.is_connected():
            return  # background analysis needs YouTube; avoid error spam
        if self._due("try_trends", sch.get("trend_scan_hours", 8) * 3600):
            db.kv_set("try_trends", time.time())
            self.submit("trends")
        if self._due("try_stats", sch.get("stats_refresh_hours", 2) * 3600):
            db.kv_set("try_stats", time.time())
            self.submit("stats")
        rt = sch.get("daily_report_time", "23:30")
        h, m = (int(x) for x in rt.split(":"))
        has_videos = db.one("SELECT 1 AS x FROM videos WHERE status='uploaded' LIMIT 1")
        if (has_videos and now >= now.replace(hour=h, minute=m, second=0, microsecond=0)
                and db.kv_get("last_report_day") != today):
            db.kv_set("last_report_day", today)
            self.submit("report")

    @staticmethod
    def _due(key: str, every_seconds: float) -> bool:
        return time.time() - (db.kv_get(key, 0) or 0) >= every_seconds

    # -------------------------------------------------------------- jobs
    def produce(self) -> None:
        llm = LLM(self.cfg)
        self._set("Bağlantılar kontrol ediliyor...", 2)
        if not llm.ready():
            raise RuntimeError("Yapay zeka anahtarı yok. Ayarlar'dan ücretsiz Gemini API anahtarını gir.")
        youtube._credentials()  # fail early if YouTube is not connected
        self.mpt.ensure_up()

        self._set("Yapay zeka videoyu planlıyor (trendler + kanal verisi)...", 5)
        plan = brain.plan_video(llm, self.cfg)
        md = brain.finalize_metadata(plan)
        vid = db.execute(
            "INSERT INTO videos(created_at,topic,angle,hook,script,title,description,tags,status,source)"
            " VALUES(?,?,?,?,?,?,?,?,?,?)",
            (time.time(), plan["topic"], plan["angle"], plan["hook"], plan["script"], md["title"],
             md["description"], ",".join(md["tags"]), "generating", plan["source"])).lastrowid
        log.info("Plan: %s | %s | %s", plan["topic"], md["title"], plan.get("why"))

        try:
            self._set(f"Video hazırlanıyor: {plan['topic']}", 10)
            task = self.mpt.make_video(
                plan["topic"], plan["script"], plan["search_terms"], self.cfg["video"],
                on_progress=lambda p: self._set(f"Video hazırlanıyor: %{p}", 10 + int(p * 0.6)))
            stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
            path = self.mpt.download(task["videos"][0], config.OUTPUT_DIR / f"{stamp}.mp4")
            db.execute("UPDATE videos SET status='ready', file=? WHERE id=?", (str(path), vid))

            self._set("YouTube'a yükleniyor...", 75)
            yt_id = youtube.upload(
                path, md["title"], md["description"], md["tags"], self.cfg["youtube"],
                on_progress=lambda p: self._set(f"YouTube'a yükleniyor: %{p}", 75 + int(p * 0.25)))
            db.execute("UPDATE videos SET status='uploaded', youtube_id=?, uploaded_at=? WHERE id=?",
                       (yt_id, time.time(), vid))
            if self.cfg["video"].get("delete_after_upload"):
                path.unlink(missing_ok=True)
            self._set(f"Yüklendi: {md['title']}  →  youtube.com/shorts/{yt_id}", 100)
        except Exception as e:
            db.execute("UPDATE videos SET status='failed', error=? WHERE id=?", (str(e)[:500], vid))
            raise

    def scan_trends(self) -> None:
        self._set("YouTube trendleri taranıyor...", 10)
        y = self.cfg["youtube"]
        rows = youtube.trending_shorts(y.get("trend_queries") or [self.cfg["channel"]["niche"]],
                                       self.cfg["channel"].get("region_code", "US"))
        now = time.time()
        db.executemany(
            "INSERT INTO trends(youtube_id,scanned_at,title,channel,query,views,likes,comments,"
            "published_at,age_hours,views_per_hour,tags) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            [(r["youtube_id"], now, r["title"], r["channel"], r["query"], r["views"], r["likes"],
              r["comments"], r["published_at"], r["age_hours"], r["views_per_hour"], r["tags"])
             for r in rows])
        db.execute("DELETE FROM trends WHERE scanned_at < ?", (now - 14 * 86400,))
        db.kv_set("last_trends", now)
        self._set(f"{len(rows)} trend Short bulundu. Yapay zeka analiz ediyor...", 60)
        llm = LLM(self.cfg)
        if llm.ready():
            brain.analyze_trends(llm, self.cfg)
        self._set("Trend analizi hazır.", 100)

    def refresh_stats(self) -> None:
        self._set("Kanal istatistikleri güncelleniyor...", 10)
        try:
            db.kv_set("channel", youtube.channel_info())
        except Exception as e:
            log.warning("channel info: %s", e)
        rows = db.query("SELECT youtube_id, uploaded_at FROM videos WHERE status='uploaded' "
                        "AND uploaded_at >= ?", (time.time() - 60 * 86400,))
        ids = [r["youtube_id"] for r in rows]
        if ids:
            stats = youtube.video_stats(ids)
            try:
                first = min(r["uploaded_at"] for r in rows)
                extra = youtube.analytics_per_video(ids, dt.date.fromtimestamp(first))
            except Exception as e:
                log.warning("Analytics API: %s", e)
                extra = {}
            now = time.time()
            db.executemany(
                "INSERT INTO stats(youtube_id,taken_at,views,likes,comments,avg_view_duration,"
                "avg_view_pct,subs_gained) VALUES(?,?,?,?,?,?,?,?)",
                [(i, now, s["views"], s["likes"], s["comments"],
                  extra.get(i, {}).get("avg_view_duration"), extra.get(i, {}).get("avg_view_pct"),
                  extra.get(i, {}).get("subs_gained")) for i, s in stats.items()])
            self._set("Yorumlar okunuyor...", 60)
            recent = [r["youtube_id"] for r in rows if r["uploaded_at"] >= time.time() - 14 * 86400]
            for i in recent:
                for c in youtube.comments(i):
                    db.execute(
                        "INSERT OR IGNORE INTO comments(comment_id,youtube_id,author,text,likes,"
                        "published_at,fetched_at) VALUES(?,?,?,?,?,?,?)",
                        (c["comment_id"], i, c["author"], c["text"], c["likes"],
                         c["published_at"], time.time()))
        db.kv_set("last_stats", time.time())
        self._set("İstatistikler güncel.", 100)

    def make_report(self) -> None:
        self.refresh_stats()
        self._set("Yapay zeka günlük raporu yazıyor ve stratejiyi güncelliyor...", 70)
        brain.daily_report(LLM(self.cfg), self.cfg, db.kv_get("channel"))
        self._set("Günlük rapor hazır. Strateji güncellendi.", 100)
