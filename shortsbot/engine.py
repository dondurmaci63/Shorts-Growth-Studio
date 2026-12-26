"""Runs the jobs of all channels: one worker, one video at a time, planned by planner.plan.

Jobs: produce, trends, analyze, stats, report, upkeep, connect, backup. A problem of one channel
(sign-in, quota, AI limit) only pauses that channel's affected jobs, never the others.
The window polls toasts, status, progress, queued() and busy(); there are no callbacks.
"""

from __future__ import annotations

import collections
import datetime as dt
import json
import logging
import random
import shutil
import threading
import time
import traceback
from pathlib import Path

import requests

from . import (__version__, advisor, analytics, brain, comments, config, db, edit, errors, languages, media, originality, planner,
               policy, power, profile, community as posts, quota, reports, stock, style, topics, trends, tts, updater,
               upkeep, visuals)
from .drive import DriveError
from .i18n import pct, t
from .llm import LLM, LLMBusy
from .mpt import MoneyPrinter
from .safety import is_clean
from .youtube import STATUS_KEYS, AnalyticsDisabled, YouTube, YouTubeError

log = logging.getLogger("shortsbot")

MUSIC_TYPES = (".mp3", ".m4a", ".aac", ".wav", ".flac", ".ogg", ".opus")
FIRST = {"connect": 0, "produce": 1}          # queue order; every other job waits behind these
AI_JOBS = ("produce", "trends", "analyze", "report", "profile", "community")
YT_JOBS = ("produce", "trends", "stats", "report", "upkeep", "connect", "profile", "community")
REVIEW_HOLD = 5                                # this many videos waiting for the owner: make no more
SENSITIVE = ("health", "finance", "legal")


class SetupError(RuntimeError):
    """Something the owner must set up (not a bug): not connected, no AI key..."""


def is_temporary(e: Exception) -> bool:
    return isinstance(e, (LLMBusy, tts.VoiceBusy, requests.ConnectionError, requests.Timeout))


def _iso(ts: float) -> str:
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _quota_reset(now: float) -> float:
    """YouTube's day starts again at midnight Pacific time (about 08:00 UTC)."""
    utc = dt.datetime.fromtimestamp(now, dt.timezone.utc)
    reset = utc.replace(hour=8, minute=5, second=0, microsecond=0)
    return (reset if reset > utc else reset + dt.timedelta(days=1)).timestamp()


_yt_cache: dict[str, YouTube] = {}
_connected_cache: dict[str, tuple[float, bool]] = {}


def youtube_for(channel_id: str, interactive: bool = False) -> YouTube:
    """One YouTube object per channel (keeps its sign-in and API clients in memory)."""
    yt = _yt_cache.get(channel_id)
    if yt is None:
        yt = _yt_cache[channel_id] = YouTube(config.channel_dir(channel_id) / "token.json")
    if interactive:
        yt.connect()
        _connected_cache.pop(channel_id, None)
    return yt


def is_connected(channel_id: str, max_age: float = 600) -> bool:
    """Cached check (reading the token from disk every few seconds wastes energy)."""
    hit = _connected_cache.get(channel_id)
    if hit and time.time() - hit[0] < max_age:
        return hit[1]
    ok = youtube_for(channel_id).is_connected()
    _connected_cache[channel_id] = (time.time(), ok)
    return ok


def forget_connection(channel_id: str) -> None:
    _connected_cache.pop(channel_id, None)
    _yt_cache.pop(channel_id, None)


class Engine:
    youtube_for = staticmethod(youtube_for)
    is_connected = staticmethod(is_connected)
    forget_connection = staticmethod(forget_connection)

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.toasts: collections.deque = collections.deque(maxlen=50)   # (channel_id, kind, text)
        self.status: dict[str, str] = {}
        self.progress: dict[str, float] = {}
        self.mpt = MoneyPrinter(cfg)
        self._queue: list[tuple[int, int, str, str, dict]] = []
        self._cv = threading.Condition()
        self._seq = 0
        self._busy: tuple[str, str] | None = None
        self._stop = threading.Event()
        self._editor: bool | None = None
        self._blocked: dict[tuple[str, str], float] = {}
        self._failures: dict[str, int] = {}
        self._started: dict[str, float] = {}      # job -> when it was last started for any channel
        self._rest_until = 0.0
        self._media_checks: dict[int, dict] = {}
        self._stock_keys = self._stock()
        self._render_lock = threading.Lock()      # held while a video is made

    @property
    def lang(self) -> str:
        return self.cfg["ui"]["language"]

    # ------------------------------------------------------------ control
    def start(self) -> None:
        updater.remove_leftovers()
        try:
            last = 0.0
            for ch in self.cfg["channels"]:
                d = db.for_channel(ch["id"])
                # jobs cut off by a crash or power loss continue from their saved plan
                d.execute("UPDATE videos SET status='interrupted' WHERE status='generating'")
                last = max(last, d.one("SELECT MAX(created_at) t FROM videos")["t"] or 0)
                self._forget_old_problem(d)
            self._rest_until = last + planner.REST
            self._auto_settings()
        except Exception:  # noqa: BLE001 - never block the start
            log.exception("start")
        threading.Thread(target=self._worker, daemon=True, name="worker").start()
        threading.Thread(target=self._scheduler, daemon=True, name="scheduler").start()
        m = self.cfg["moneyprinter"]
        if m.get("auto_start") and not int(m.get("idle_stop_minutes", 10) or 0):
            threading.Thread(target=self.mpt.start_server, daemon=True).start()

    @staticmethod
    def _forget_old_problem(d) -> None:
        """After an update: a problem of the old version may be fixed, so hide it and run its job again soon."""
        old = d.kv_get("problem")
        if old and old.get("version") != __version__:
            d.kv_set("problem", None)
            d.kv_set(f"try_{old.get('job')}", 0)

    def stop(self) -> None:
        self._stop.set()
        with self._cv:
            self._cv.notify_all()
        self.mpt.stop_server()

    def reload(self, cfg: dict) -> None:
        proc = getattr(self.mpt, "_proc", None)
        self.cfg = cfg
        self.mpt = MoneyPrinter(cfg)
        self.mpt._proc = proc
        self._editor = None
        self._blocked.clear()   # the owner may have fixed what was wrong
        keys = self._stock()
        if keys != self._stock_keys:  # the video engine keeps its own copy of the footage keys
            self._stock_keys = keys
            threading.Thread(target=self._write_stock_keys, daemon=True).start()

    def _stock(self) -> dict:
        return {p: self.cfg["stock"].get(f"{p}_api_key", "") for p in ("pexels", "pixabay", "coverr")}

    def _write_stock_keys(self) -> None:
        """Writing new keys restarts the video engine, so this waits until no video is being made."""
        try:
            with self._render_lock:
                self.mpt.write_material_keys(self._stock())
        except Exception:  # noqa: BLE001 - the app's own stock search still has the keys
            log.warning("Could not give the footage keys to the video engine", exc_info=True)

    def submit(self, channel_id: str, job: str, payload: dict | None = None) -> bool:
        """Queue a job; False when the same one is already waiting or running.
        A job for one certain video only counts as the same when it is for that video."""
        vid = (payload or {}).get("video_id")
        with self._cv:
            if ((not vid and self._busy == (channel_id, job))
                    or any(x[2:4] == (channel_id, job) and (not vid or x[4].get("video_id") == vid)
                           for x in self._queue)):
                return False
            self._seq += 1
            prio = 0 if payload and payload.get("video_id") else FIRST.get(job, 2)
            self._queue.append((prio, self._seq, channel_id, job, payload or {}))
            self._queue.sort(key=lambda x: x[:2])
            self._cv.notify()
        return True

    def queued(self) -> list[tuple[str, str]]:
        with self._cv:
            return [(x[2], x[3]) for x in self._queue]

    def cancel_job(self, channel_id: str, job: str) -> bool:
        """Remove a waiting job (a running one finishes)."""
        with self._cv:
            before = len(self._queue)
            self._queue = [x for x in self._queue if x[2:4] != (channel_id, job)]
            return len(self._queue) < before

    def busy(self, channel_id: str) -> str | None:
        running = self._busy
        return running[1] if running and running[0] == channel_id else None

    # ------------------------------------------------------------ the owner's buttons
    def approve(self, channel_id: str, video_id) -> None:
        d = db.for_channel(channel_id)
        if d.execute("UPDATE videos SET status='ready', created_at=? WHERE id=? AND status='review'",
                     (time.time(), int(video_id))).rowcount:
            self.submit(channel_id, "produce", {"video_id": int(video_id)})

    def reject(self, channel_id: str, video_id) -> None:
        db.for_channel(channel_id).execute(
            "UPDATE videos SET status='rejected' WHERE id=? AND status IN ('review','ready','waiting')",
            (int(video_id),))

    def cancel_scheduled(self, channel_id: str, video_id) -> bool:
        """Take back a publish time set on YouTube; the video stays there as private. False: already public.
        Goes to the network, so never call it on the UI thread."""
        d = db.for_channel(channel_id)
        v = d.one("SELECT youtube_id FROM videos WHERE id=? AND status='uploaded' AND yt_state='scheduled'",
                  (int(video_id),))
        if not v or not v["youtube_id"]:
            return False
        api = self.youtube_for(channel_id)._yt().videos()
        items = api.list(part="status", id=v["youtube_id"]).execute().get("items") or []
        quota.spend(units=1)
        if not items or items[0]["status"].get("privacyStatus") != "private":
            return False
        # an update without publishAt removes the schedule
        status = {k: x for k, x in items[0]["status"].items()
                  if k in STATUS_KEYS}
        api.update(part="status", body={"id": v["youtube_id"], "status": status}).execute()
        quota.spend(units=50)
        d.execute("UPDATE videos SET yt_state='private', yt_publish_at=NULL, publish_at='', first_comment='' "
                  "WHERE id=?", (int(video_id),))
        return True

    def retry(self, channel_id: str, video_id) -> None:
        d = db.for_channel(channel_id)
        v = d.one("SELECT file, plan_json, status FROM videos WHERE id=?", (int(video_id),))
        if not v or v["status"] not in ("failed", "cancelled", "rejected", "interrupted"):
            return
        status = ("ready" if v["file"] and Path(v["file"]).exists() else
                  "interrupted" if v["plan_json"] else None)
        if not status:
            self.submit(channel_id, "produce")
            return
        d.execute("UPDATE videos SET status=?, error=NULL, error_count=0, created_at=? WHERE id=?",
                  (status, time.time(), int(video_id)))
        self.submit(channel_id, "produce", {"video_id": int(video_id)})

    def reply(self, channel_id: str, comment_id: str, text: str) -> None:
        """Send one reply at once, beside whatever the worker is doing."""
        def send():
            try:
                if not comments.send_reply(self.cfg, db.for_channel(channel_id), self.youtube_for(channel_id),
                                           comment_id, text):
                    self.toasts.append((channel_id, "error", t("err_quota", self.lang)))
            except Exception as e:  # noqa: BLE001
                log.warning("Reply failed: %s", e)
                self.toasts.append((channel_id, "error", f"{t('error', self.lang)}: {str(e)[:200]}"))
        if text.strip():
            threading.Thread(target=send, daemon=True, name="reply").start()

    def dismiss_reply(self, channel_id: str, comment_id: str) -> None:
        comments.reject(db.for_channel(channel_id), comment_id)

    # ------------------------------------------------------------ worker
    def _channel(self, channel_id: str) -> dict | None:
        return next((c for c in self.cfg["channels"] if c["id"] == channel_id), None)

    def _worker(self) -> None:
        while not self._stop.is_set():
            with self._cv:
                if not self._queue:
                    self._cv.wait(1)
                    continue
                _prio, _seq, cid, job, payload = self._queue.pop(0)
                self._busy = (cid, job)
            try:
                self.run_job(cid, job, payload)
            except Exception:  # noqa: BLE001 - the worker must survive everything
                log.exception("worker")
            finally:
                self._busy = None

    def run_job(self, cid: str, job: str, payload: dict | None = None) -> bool:
        """Run one job now; records problems instead of raising. True when it worked."""
        ch = self._channel(cid)
        if not ch:
            return False
        if self.cfg["schedule"].get("keep_awake", True):
            power.keep_awake(True)
        try:
            fn = getattr(self, job)
            if job == "produce":
                with self._render_lock:
                    fn(ch, payload)
            elif job == "community":
                fn(ch, payload)
            else:
                fn(ch)
            self._succeeded(cid, job)
            return True
        except Exception as e:  # noqa: BLE001
            self._failed(ch, job, e)
            return False
        finally:
            if job == "produce":
                self._rest_until = time.time() + planner.REST
            self.progress.pop(cid, None)
            power.keep_awake(False)

    def _succeeded(self, cid: str, job: str) -> None:
        self._blocked.pop((cid, job), None)
        self._failures.pop(cid, None)
        d = db.for_channel(cid)
        if (d.kv_get("problem") or {}).get("job") == job:
            d.kv_set("problem", None)

    def _failed(self, ch: dict, job: str, e: Exception) -> None:
        cid, L, now = ch["id"], self.lang, time.time()
        log.error("[%s] %s failed: %s\n%s", ch["name"], job, e, traceback.format_exc())
        jobs: tuple = (job,)
        if isinstance(e, SetupError):
            text, until, jobs = str(e), now + 3600, tuple(set(AI_JOBS + YT_JOBS))
        elif isinstance(e, LLMBusy):
            if e.limit:
                quota.llm_limit()
            text, until, jobs = t("err_ai_busy", L), max(now + 1200, getattr(e, "until", 0)), AI_JOBS
        elif "quotaExceeded" in str(e):
            text, until, jobs = t("err_quota", L), _quota_reset(now), YT_JOBS
        elif is_temporary(e):
            text, until = t("err_network", L), now + 1200
        else:
            if not isinstance(e, DriveError):
                errors.record(f"job:{job}", e)
            n = self._failures[cid] = self._failures.get(cid, 0) + 1
            text, until = f"{t('job_' + job, L)}: {str(e)[:200]}", now + min(4 * 3600, 1800 * n)
        for j in jobs:
            self._blocked[(cid, j)] = until
        d = db.for_channel(cid)
        d.kv_set("problem", {"text": text[:300], "until": until, "job": job, "version": __version__})
        d.add_report("error", f"{t('error', L)}: {t('job_' + job, L)}", f"{e}\n\n{traceback.format_exc()}")
        self.status[cid] = text
        self.toasts.append((cid, "error", f"{ch['name']}: {text[:200]}"))

    def _set(self, ch: dict, status: str, percent: float | None = None) -> None:
        if status != self.status.get(ch["id"]):
            log.debug("[%s] %s", ch["name"], status)
        self.status[ch["id"]] = status
        if percent is not None:
            self.progress[ch["id"]] = percent / 100

    # ------------------------------------------------------------ scheduler
    def _scheduler(self) -> None:
        while not self._stop.wait(30):
            try:
                self.tick()
            except Exception:  # noqa: BLE001
                log.exception("scheduler")

    def _auto_settings(self) -> None:
        for ch in self.cfg["channels"]:
            if ch.pop("auto_settings_due", None):
                log.info("[%s] best settings: %d changed", ch["name"],
                         len(advisor.auto(self.cfg, ch, db.for_channel(ch["id"]))))
                config.save(self.cfg)

    def _idle_engine(self) -> None:
        """Stop the video engine when it has been idle for a while (saves RAM and power)."""
        idle = int(self.cfg["moneyprinter"].get("idle_stop_minutes", 10) or 0)
        if (idle and self.mpt.started_by_us and not self._busy and not self._queue
                and time.time() - self.mpt.last_used > idle * 60):
            self.mpt.stop_server()

    def tick(self, now: float | None = None) -> None:
        """Queue whatever is due. Called every half minute."""
        now = now or time.time()
        self._idle_engine()
        sch = self.cfg["schedule"]
        if sch.get("paused") or (sch.get("pause_on_battery", True) and power.on_battery()):
            return
        level = quota.warn_once(sch.get("quota_limit", 10000))
        if level:
            log.warning(t("warn_quota_" + level, self.lang))
        self._auto_settings()
        for ch in self.cfg["channels"]:
            try:
                self._due_jobs(ch, now)
            except Exception:  # noqa: BLE001 - one channel never stops the others
                log.exception("scheduler [%s]", ch.get("name"))
        self._due_uploads(now)
        self._due_produce(now)

    def _due_uploads(self, now: float) -> None:
        """Finished videos that are not on YouTube yet (approved, or the upload failed) go up as soon as possible;
        the upload itself keeps the distance to other videos."""
        for ch in self.cfg["channels"]:
            cid = ch["id"]
            if self._busy == (cid, "produce") or self._blocked_now(cid, "produce", now) or not self.is_connected(cid):
                continue
            for v in db.for_channel(cid).query(
                    "SELECT id FROM videos WHERE status='ready' AND youtube_id IS NULL AND file != '' "
                    "AND kind != 'long' AND created_at > ? ORDER BY id", (now - 3 * 86400,)):
                self.submit(cid, "produce", {"video_id": v["id"]})

    def _blocked_now(self, cid: str, job: str, now: float) -> bool:
        return self._blocked.get((cid, job), 0) > now

    def _due_jobs(self, ch: dict, now: float) -> None:
        sch, d, cid = self.cfg["schedule"], db.for_channel(ch["id"]), ch["id"]
        every = {"backup": int(self.cfg.get("storage", {}).get("every_hours", 6) or 6) * 3600, "upkeep": 20 * 3600}
        if ch.get("autopilot", True) and self.is_connected(cid):
            every["stats"] = float(sch.get("stats_refresh_hours", 2) or 2) * 3600
            every["profile"] = 24 * 3600
            if posts.ENABLED:
                every["community"] = 6 * 3600
            if quota.can_search() and quota.can_spend(2 * trends.POOL_MAX, sch.get("quota_limit", 10000)):
                every["trends"] = float(sch.get("trend_scan_hours", 8) or 8) * 3600
            if d.kv_get("analyze_due"):
                every["analyze"] = 1800
            local = dt.datetime.fromtimestamp(now)
            hour, minute = (int(x) for x in (ch.get("daily_report_time") or "23:30").split(":"))
            if ((local.hour, local.minute) >= (hour, minute) and d.kv_get("report_day") != local.date().isoformat()
                    and d.one("SELECT 1 x FROM videos WHERE status='uploaded' LIMIT 1")):
                every["report"] = 1800
        for job, seconds in every.items():
            if (now - (d.kv_get(f"try_{job}") or 0) < seconds or self._blocked_now(cid, job, now)
                    or now - self._started.get(job, 0) < planner.SPREAD[job]):
                continue
            if self.submit(cid, job):
                d.kv_set(f"try_{job}", now)
                self._started[job] = now

    def _due_produce(self, now: float) -> None:
        """Start the earliest slot that is due, one production at a time, with a rest in between."""
        if (now < self._rest_until or (self._busy and self._busy[1] == "produce")
                or any(job == "produce" for _cid, job in self.queued())):
            return
        for e in planner.plan(self.cfg, now):
            if e["state"] != "waiting":
                continue
            ch = self._channel(e["channel_id"])
            if not ch or self._blocked_now(ch["id"], "produce", now):
                continue
            lead = (max(float(ch.get("prepare_hours", 10) or 0) * 3600, 1800.0)
                    if ch.get("schedule_publish", True) else 600.0)
            if not e["at"] - lead <= now < e["at"]:
                continue
            waiting = db.for_channel(ch["id"]).one("SELECT COUNT(*) n FROM videos WHERE status='review'")["n"]
            if waiting < REVIEW_HOLD and self.submit(ch["id"], "produce", {"at": e["at"]}):
                return

    # ------------------------------------------------------------ channel page and community
    def profile(self, ch: dict) -> None:
        self._set(ch, t("st_profile", self.lang))
        try:
            profile.run(self.cfg, ch, db.for_channel(ch["id"]), self._yt(ch), self.lang, llm=LLM(self.cfg))
        finally:
            config.save(self.cfg)
        self._set(ch, t("st_profile_done", self.lang))

    def community(self, ch: dict, payload: dict | None = None) -> None:
        """Write the next post when one is due, publish what YouTube lets us, tell the owner about the rest."""
        if not posts.ENABLED:
            return
        L, d, force = self.lang, db.for_channel(ch["id"]), bool((payload or {}).get("force"))
        llm = LLM(self.cfg)
        if force and not llm.ready():
            raise SetupError(t("err_no_ai", L))
        self._set(ch, t("st_community", L))
        error = None
        try:
            if llm.ready():
                try:
                    posts.plan(self.cfg, ch, d, llm, L, force=force)
                except Exception as e:  # noqa: BLE001 - posts that wait are still published
                    error = e
            if self.is_connected(ch["id"]):
                posts.publish_due(self.cfg, ch, d, self._yt(ch))
            if posts.to_tell(ch, d):
                self.toasts.append((ch["id"], "community", f"{ch['name']}: {t('toast_post', L)}"))
        finally:
            config.save(self.cfg)
        if error:
            raise error
        self._set(ch, t("st_community_done", L))

    # ------------------------------------------------------------ produce
    def _yt(self, ch: dict):
        return self.youtube_for(ch["id"])

    def _next_slot(self, ch: dict) -> float:
        now = time.time()
        return next((e["at"] for e in planner.plan(self.cfg, now)
                     if e["channel_id"] == ch["id"] and e["state"] == "waiting"), now)

    @staticmethod
    def _md(v: dict) -> dict:
        return {"title": v["title"], "description": v["description"],
                "tags": [x for x in (v["tags"] or "").split(",") if x],
                "hashtags": [x for x in (v["hashtags"] or "").split(",") if x]}

    def produce(self, ch: dict, payload: dict | None = None) -> None:
        """Make and publish one video (or publish the one that is already waiting)."""
        L, d, yt, payload = self.lang, db.for_channel(ch["id"]), self._yt(ch), payload or {}
        self._set(ch, t("st_checking", L), 2)
        try:
            yt._credentials()  # fail early if this channel is not connected
        except YouTubeError as e:
            raise SetupError(t("err_not_connected", L)) from e
        v, at = None, payload.get("at")
        if payload.get("video_id"):
            v = d.one("SELECT * FROM videos WHERE id=?", (payload["video_id"],))
            if not v or v["status"] not in ("ready", "interrupted"):
                return
        else:
            # a video that was made but not uploaded goes first (no wasted render)
            v = d.one("SELECT * FROM videos WHERE status='ready' AND youtube_id IS NULL AND file != '' "
                      "AND kind != 'long' AND created_at > ? ORDER BY priority DESC, id LIMIT 1",
                      (time.time() - 3 * 86400,))
            if v and not Path(v["file"]).exists():
                v = None
        if v and v["status"] == "ready":
            if not v["file"] or not Path(v["file"]).exists():
                d.execute("UPDATE videos SET status='failed', error=? WHERE id=?", ("video file missing", v["id"]))
                raise RuntimeError("The video file is missing, it can't be uploaded.")
            if at:
                d.execute("UPDATE videos SET publish_at=? WHERE id=?", (_iso(at), v["id"]))
            self._upload(ch, d, yt, v["id"], Path(v["file"]), self._md(v))
            return
        llm = LLM(self.cfg)
        if not llm.ready():
            raise SetupError(t("err_no_ai", L))
        at = at or self._next_slot(ch)
        publish_at = _iso(at) if ch.get("schedule_publish", True) and at > time.time() + 900 else ""
        self.mpt.ensure_up()
        v = v or self._resumable(d)
        if v:
            plan = json.loads(v["plan_json"])
            check = plan.pop("_check", {"verdict": "off", "issues": [], "score": None})
            vid, md, terms = v["id"], self._md(v), plan.get("_terms") or plan.get("search_terms") or []
            d.execute("UPDATE videos SET status='generating', error=NULL, error_count=error_count+1, publish_at=? "
                      "WHERE id=?", (publish_at, vid))
            log.info("Resuming an unfinished video: %s", v["title"])
        else:
            self._set(ch, t("st_planning", L), 5)
            try:
                plan, check = self._plan_checked(ch, d, llm)
            finally:
                config.save(self.cfg)  # keeps an auto-selected AI model
            md, terms, vid = self._new_video(ch, d, plan, check, publish_at)

        try:
            path, issues = self._render(ch, d, yt, vid, plan, terms, md)
            d.execute("UPDATE videos SET status='ready', file=? WHERE id=?", (str(path), vid))
            self.mpt.last_used = time.time()
        except Exception as e:
            # a temporary problem keeps the plan for the next slot; a real failure is shown to the owner
            d.execute("UPDATE videos SET status=?, error=? WHERE id=?",
                      ("interrupted" if is_temporary(e) else "failed", str(e)[:500], vid))
            raise
        if self._needs_review(ch, d, vid, plan, md, check, issues):
            d.execute("UPDATE videos SET status='review' WHERE id=?", (vid,))
            text = f"{t('st_waiting_review', L)}: {md['title']}"
            self._set(ch, text, 100)
            self.toasts.append((ch["id"], "review", f"{ch['name']}: {text}"))
            return
        self._upload(ch, d, yt, vid, path, md)

    def _resumable(self, d) -> dict | None:
        for v in d.query("SELECT * FROM videos WHERE status='interrupted' AND plan_json IS NOT NULL AND created_at > ? "
                         "AND COALESCE(error_count,0) < 3 ORDER BY priority DESC, id", (time.time() - 2 * 86400,)):
            plan = json.loads(v["plan_json"])
            # the owner's own idea is made even when it resembles an older video
            same = None if plan.get("source") == "owner" else brain.too_similar(plan, d, skip=v["id"], made_only=True)
            if not same:
                return v
            log.info("Unfinished video dropped, its subject is already published: %s", v["title"])
            d.execute("UPDATE videos SET status='cancelled', error=? WHERE id=?", (f"= {same}"[:200], v["id"]))
        return None

    def _new_video(self, ch: dict, d, plan: dict, check: dict, publish_at: str) -> tuple[dict, list, int]:
        md = brain.finalize_metadata(plan)
        kind = plan.get("sensitive") or ""
        if kind and ch.get("sensitive_guard", True):
            note = policy.disclaimer(kind, ch.get("content_language", "en"))
            if note:
                md["description"] = (md["description"] + "\n\nℹ️ " + note)[:4900]
                plan["disclaimer_added"] = True
        terms, dropped = stock.check_terms(self.cfg, list(plan.get("search_terms") or []),
                                           list(plan.get("backup_terms") or []))
        if dropped:
            check.setdefault("issues", []).append("off-topic footage terms replaced: " + ", ".join(dropped))
        score = check.get("score")
        notes = check["verdict"] + (f" ({score}/100)" if score is not None else "") + (
            ": " + "; ".join(check["issues"]) if check.get("issues") else "")
        first_comment = (plan.get("comment_question") or "").strip() if ch.get("first_comment", True) else ""
        plan["_terms"] = terms
        vid = d.execute(
            "INSERT INTO videos(created_at,topic,angle,hook,script,title,description,tags,status,source,format,"
            "check_notes,series,part,score,first_comment,hashtags,publish_at,kind,sensitive,sources,plan_json) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (time.time(), plan["topic"], plan["angle"], plan["hook"], plan["script"], md["title"], md["description"],
             ",".join(md["tags"]), "generating", plan["source"], plan.get("format"), notes[:1000],
             plan.get("series") or "", plan.get("part") or 0, score, first_comment,
             ",".join(md.get("hashtags", [])), publish_at, "short", kind, "[]",
             json.dumps(dict(plan, _check=check), ensure_ascii=False, default=str))).lastrowid
        brain.remember_format(d, plan.get("format", ""))
        log.info("Plan [%s, check %s]: %s | %s", plan.get("format"), check["verdict"], plan["topic"], md["title"])
        return md, terms, vid

    def _plan_checked(self, ch: dict, d, llm) -> tuple[dict, dict]:
        """Plan, avoid repeats, look at similar hits, then the editor checks and improves the plan
        (at most 2 editor rounds to save AI quota). Risky plans are planned once more."""
        avoid, no_persona, reworked = None, False, False
        check: dict = {"verdict": "off", "issues": [], "score": None}
        for attempt in range(3):
            plan = brain.plan_video(llm, ch, d, self.lang, avoid=avoid, no_persona=no_persona)
            owner = plan.get("source") == "owner"
            repeat = brain.too_similar(plan, d)
            plan["_repeat"] = None if owner else repeat
            if repeat and attempt < 2 and not owner:
                log.info("Plan too close to an old video (%s), planning again", repeat)
                avoid = f"{avoid}; {repeat}" if avoid else repeat
                continue
            orig = originality.check_script(d, plan.get("script", "")) if ch.get("originality", True) else {"ok": True}
            plan["_originality"] = orig
            banned = policy.banned_found(ch, plan.get("script", ""), plan.get("title", ""), plan.get("topic", ""))
            persona = (ch.get("sensitive_guard", True) and plan.get("sensitive") in SENSITIVE
                       and not plan.get("no_persona"))
            if attempt < 2 and not reworked and not owner and (not orig["ok"] or banned or persona):
                reworked = True
                avoid = originality.variation_hint(orig, plan.get("title", "")) if not orig["ok"] else (
                    f"do not use: {', '.join(banned)}" if banned else None)
                no_persona = no_persona or persona
                continue
            near = None if owner or attempt or plan.get("source") == "comment" else brain.near_recent(plan, ch, d)
            if near:
                log.info("Plan about the same thing as a recent video (%s), planning once more", near)
                avoid = near
                continue
            improve = bool(ch.get("quality_loop", True))
            if ch.get("fact_check", True) or improve:
                self._set(ch, t("st_fact_check", self.lang), 8)
                similar = self._research(ch, d, plan) if ch.get("research_similar", True) else []
                check = brain.review_plan(llm, ch, plan, similar, improve=improve)
                if check["verdict"] == "fixed":
                    self._apply_fix(plan, check)
                    if improve and (check.get("score") or 0) < brain.PASS_SCORE:
                        second = brain.review_plan(llm, ch, plan, similar, improve=True)  # round 2 (last)
                        if second["verdict"] == "fixed":
                            self._apply_fix(plan, second)
                        if second["verdict"] in ("ok", "fixed", "risky"):
                            second["issues"] = check.get("issues", []) + second.get("issues", [])
                            check = second
                if check["verdict"] == "risky" and attempt == 0 and not owner:
                    log.info("Editor flagged the plan as risky (%s), planning again", check.get("issues"))
                    avoid = plan["topic"]
                    continue
            break
        if ch.get("profanity_filter", True):
            found = brain.clean_plan(plan)
            if found:
                check.setdefault("issues", []).append("profanity removed: " + ", ".join(found))
        return plan, check

    @staticmethod
    def _apply_fix(plan: dict, check: dict) -> None:
        plan["script"] = check.get("script") or plan["script"]
        plan["title"] = check.get("title") or plan["title"]
        plan["hook"] = check.get("hook") or plan.get("hook", "")

    def _research(self, ch: dict, d, plan: dict) -> list[dict]:
        """Similar successful Shorts: first from saved trend scans (free), else one cached search."""
        similar = brain.similar_from_trends(d, plan.get("topic", ""))
        if len(similar) >= 3:
            return similar
        key = "research:" + brain._norm(plan.get("topic", ""))[:50]
        cached = d.kv_get(key)
        if cached and time.time() - cached.get("at", 0) < 3 * 86400:
            return similar + cached["rows"]
        today = dt.date.today().isoformat()
        used = (d.kv_get("research_day") or {}).get(today, 0)
        if used >= 3 or not quota.can_search() or not quota.can_spend(1, self.cfg["schedule"].get("quota_limit", 10000)):
            return similar
        d.kv_set("research_day", {today: used + 1})
        try:
            lang = ch.get("content_language", "en")
            rows = self._yt(ch).search_similar(plan.get("topic", ""), ch.get("region_code")
                                               or languages.lang(lang)["region"], lang, ch.get("category_id", ""))[:6]
            quota.spend(units=1, searches=1)
            d.kv_set(key, {"at": time.time(), "rows": rows})
            return similar + rows
        except Exception as e:  # noqa: BLE001
            log.info("Research search skipped: %s", e)
            return similar

    def _needs_review(self, ch: dict, d, vid: int, plan: dict, md: dict, check: dict, issues: list) -> bool:
        lic = d.query("SELECT kind FROM licenses WHERE video_id=?", (vid,))
        media_check = self._media_checks.pop(vid, None)
        orig = plan.get("_originality") or {}
        if media_check and not media_check.get("ok", True):
            orig = {"ok": False, "note": "; ".join(x for x in (orig.get("note"), media_check["note"]) if x)}
        items = policy.checklist(ch, plan, md, check, issues, orig, lic, plan.get("sensitive") or "")
        d.execute("UPDATE videos SET policy=? WHERE id=?", (policy.dumps(items), vid))
        reasons = policy.blocking(items)
        if ch.get("review_before_publish"):
            reasons.append("owner")
        if check.get("verdict") == "risky":
            reasons.append("facts")
        if issues:
            reasons.append("quality")
        if plan.get("sensitive") in SENSITIVE and ch.get("sensitive_guard", True):
            reasons.append("sensitive")
        first = int(ch.get("approve_first", 5) or 0)
        if first and d.one("SELECT COUNT(*) n FROM videos WHERE status='uploaded'")["n"] < first:
            reasons.append("first_videos")
        if plan.get("_repeat"):
            reasons.append("repeated topic: " + str(plan["_repeat"])[:60])
        if reasons:
            log.info("Waiting for approval: %s", ", ".join(dict.fromkeys(reasons)))
        return bool(reasons)

    # ------------------------------------------------------------ render
    def _editor_ok(self) -> bool:
        if self._editor is None:
            self._editor = edit.available(self.cfg)
            if not self._editor:
                log.warning("The video editor needs ffmpeg with subtitle support; using the engine's captions")
        return self._editor

    def _channel_info(self, d, yt) -> dict:
        info = d.kv_get("channel") or {}
        if not info.get("thumbnail"):  # first video: fetch the channel name and picture once
            try:
                info = yt.channel_info()
                quota.spend(units=1)
                d.kv_set("channel", info)
            except Exception as e:  # noqa: BLE001
                log.info("Channel info: %s", e)
        return info

    @staticmethod
    def _license(d, vid: int, kind: str, source: str, item: str, note: str, url: str = "",
                 author: str = "") -> None:
        d.execute("INSERT INTO licenses(video_id,kind,source,item,url,author,license,added_at) VALUES(?,?,?,?,?,?,?,?)",
                  (vid, kind, source, item, url, author, note, time.time()))

    def _clips_for(self, d, vid: int, terms: list[str]) -> list[str]:
        """Download one clip per search term (not used in the last 30 days) and record the licences."""
        try:
            got = stock.fetch_clips(self.cfg, terms, False, used=originality.recent_clip_ids(d))
        except Exception as e:  # noqa: BLE001 - the video engine then searches clips itself
            log.info("Own clip download skipped: %s", e)
            got = []
        if not got:
            self._license(d, vid, "stock", self.cfg["stock"].get("source", "pixabay"), "",
                          "searched by the video engine: " + ", ".join(terms)[:300])
        for c in got:
            self._license(d, vid, "stock", c["source"], c["item"], c["license"], c["url"], c["author"])
        return [c["path"] for c in got]

    def _draw(self, ch: dict, d, vdir: Path, stamp: str, plan: dict) -> tuple[Path, Path, str] | None:
        """Voice first, then the animation is drawn to its timing. None = use stock footage instead."""
        L = self.lang
        parts, base = vdir / f"{stamp}.parts", vdir / f"{stamp}.base.mp4"
        try:
            self._set(ch, t("st_drawing", L), 12)
            narration, srt = tts.narration(self.cfg, self.mpt, ch, plan["script"], parts)
            visuals.draw(self.cfg, ch, plan, narration, srt, base, recent=d.kv_get("looks_recent") or [],
                         on_progress=lambda p: self._set(ch, f"{t('st_drawing', L)}: {pct(p, L)}", 15 + int(p * .5)))
            return base, narration, srt
        except Exception as e:  # never lose the video: real footage instead
            if is_temporary(e):
                raise
            log.warning("Animation failed, using stock footage instead: %s", str(e)[-300:])  # the end names the error
            errors.record("animation", e)
            plan.pop("_drawn", None)
            plan.pop("_sounds", None)
            plan.pop("_look", None)
            plan["visual_style"] = "stock"
            shutil.rmtree(parts, ignore_errors=True)
            base.unlink(missing_ok=True)
            return None

    def _engine_video(self, ch: dict, plan: dict, terms: list, clips: list, **kw) -> dict:
        return tts.with_voice(ch, lambda c: self.mpt.make_video(
            plan["topic"], plan["script"], terms, c, self.cfg["stock"]["source"],
            self.cfg["moneyprinter"].get("max_generation_minutes", 30), materials=clips, **kw))

    def _render(self, ch: dict, d, yt, vid: int, plan: dict, terms: list[str], md: dict) -> tuple[Path, list]:
        """Render, edit, watermark and check one video. Returns (file, problems found)."""
        L = self.lang
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        vdir = config.channel_dir(ch["id"]) / "videos"
        vdir.mkdir(parents=True, exist_ok=True)
        path = vdir / f"{stamp}.mp4"
        use_editor = bool(ch.get("editor", True)) and self._editor_ok()
        progress = lambda p: self._set(ch, f"{t('st_rendering', L)}: {pct(p, L)}", 10 + int(p * 0.55))  # noqa: E731
        self._set(ch, f"{t('st_rendering', L)}: {plan['topic']}", 10)
        branded = ch.get("watermark", True) or ch.get("outro", True)
        info = self._channel_info(d, yt) if branded else {}
        title = topics.shown_name(ch, info.get("title") or "")
        st = style.resolve(ch)
        style_note = f"{st['pack']}/{st['fx_level']}"
        edited, music, drawn = None, None, None
        if use_editor and visuals.settle(ch, plan) in visuals.DRAWN:
            drawn = self._draw(ch, d, vdir, stamp, plan)
        clips = [] if drawn else self._clips_for(d, vid, terms)
        if drawn:
            self._license(d, vid, "drawing", "SG Studio", plan["visual_style"], "drawn by the app itself")
            style_note = f"{plan['visual_style']}/{st['fx_level']}"
        if use_editor:
            if drawn:
                base, narration, srt = drawn
            else:
                task = self._engine_video(ch, plan, terms, clips, on_progress=progress, plain=True)
                base = self.mpt.download(task["videos"][0], vdir / f"{stamp}.base.mp4")
            try:
                self._set(ch, t("st_editing", L), 68)
                if not drawn:
                    narration, srt = tts.narration(self.cfg, self.mpt, ch, plan["script"], vdir / f"{stamp}.parts")
                if ch.get("music", "none") != "none":
                    music = media.music(self.cfg, ch, st["music"], avoid=originality.recent_music(d))
                edited = edit.render(self.cfg, ch, base, narration, srt, plan, path, title,
                                     info.get("thumbnail", ""), music=music)
                if not edited["ok"]:
                    raise RuntimeError(edited["error"])
                ev = edited["events"]
                style_note += f" · {len(ev['stickers'])} stickers, {len(ev['sounds'])} sfx, " \
                              f"{len(ev['punches'])} zooms" + (" + music" if music else "")
                if edited.get("credit"):
                    md["description"] = (md["description"] + "\n\n" + edited["credit"])[:4900]
                    d.execute("UPDATE videos SET description=? WHERE id=?", (md["description"], vid))
            except Exception as e:  # never lose the video: fall back to the engine's own captions
                log.warning("Editor failed, using the engine's captions instead: %s", str(e)[:300])
                errors.record("editor", e)
                edited = None
            if ch.get("thumbnail", True):
                thumb = edit.thumbnail(self.cfg, ch, base, (edited or {}).get("hook_text") or plan.get("hook_text")
                                       or plan.get("title", md["title"]), vdir / f"{stamp}.jpg", at=1.2)
                if thumb:
                    d.execute("UPDATE videos SET thumb=? WHERE id=?", (str(thumb), vid))
                    if ch.get("ab_thumbnails", True) and plan.get("title_b"):  # variant B for the A/B test
                        edit.thumbnail(self.cfg, ch, base, plan["title_b"][:40], vdir / f"{stamp}_b.jpg", at=3.0)
            shutil.rmtree(vdir / f"{stamp}.parts", ignore_errors=True)
            if edited:
                base.unlink(missing_ok=True)
        if not edited:
            if drawn:  # the drawing has no voice of its own: the engine makes a complete stock video
                plan["visual_style"] = "stock"
                clips = self._clips_for(d, vid, terms)
                style_note = f"{st['pack']}/{st['fx_level']}"
            if use_editor:
                path.unlink(missing_ok=True)
                (vdir / f"{stamp}.base.mp4").unlink(missing_ok=True)
                style_note += " · engine captions"
            music = None
            task = self._engine_video(ch, plan, terms, clips, music=self._music_for(ch), on_progress=progress)
            path = self.mpt.download(task["videos"][0], path)
            if not path.exists() or path.stat().st_size < 10_000:
                raise RuntimeError("The rendered video file is empty or broken.")
            if branded:
                self._set(ch, t("st_branding", L), 72)
                edit.brand(self.cfg, ch, path, title, info.get("thumbnail", ""))
        self._after_render(ch, d, vid, path, music, clips)
        if edited and drawn:  # look signatures, newest last: the next videos avoid them
            d.kv_set("looks_recent", ((d.kv_get("looks_recent") or []) + [plan["_look"]])[-8:])
        issues = []
        if ch.get("video_qc", True):
            self._set(ch, t("st_qc", L), 73)
            issues = edit.quality_check(self.cfg, path, (edited or {}).get("duration", 0.0))
            if issues:
                log.warning("Video check found problems: %s", "; ".join(issues))
        d.execute("UPDATE videos SET style=?, qc=? WHERE id=?",
                  (style_note[:200], "; ".join(issues) if issues else "ok", vid))
        return path, issues

    def _after_render(self, ch: dict, d, vid: int, path: Path, music: Path | None, clips: list[str]) -> None:
        if music:
            mode = ch.get("music", "none")
            note = media.credit_for(music) or {
                "own": "owner's own licensed music", "engine": "engine music (licence unclear)"}.get(
                mode, "CC0 / public domain")
            self._license(d, vid, "music", mode, music.name, note)
        if not ch.get("originality", True):
            return
        ffmpeg = edit.find_ffmpeg(self.cfg)
        fp = {"frames": originality.frames(ffmpeg, path, edit.duration(ffmpeg, path)) if ffmpeg else [],
              "music": music.name if music else "", "clips": [Path(c).stem for c in clips]}
        res = originality.check_media(d, fp)
        d.execute("UPDATE videos SET fingerprint=? WHERE id=?", (json.dumps(fp), vid))
        self._media_checks[vid] = res
        if not res["ok"]:
            log.warning("Originality: %s", res["note"])

    def _music_for(self, ch: dict) -> dict:
        """Background music that can't cause copyright claims (for the engine's own editing)."""
        mode = ch.get("music", "none")
        if mode == "engine":
            return {"bgm_type": "random"}
        if mode == "own":
            folder = Path(self.cfg["stock"].get("music_folder") or "")
            files = [p for p in folder.glob("*") if p.suffix.lower() in MUSIC_TYPES] if folder.is_dir() else []
            if files:
                f = self.mpt.import_music(random.choice(files))
                if f:
                    return {"bgm_type": "random", "bgm_file": f}
            log.warning("No music files found in the music folder, making the video without music")
        return {"bgm_type": ""}

    # ------------------------------------------------------------ publish
    def _taken(self, skip_channel: str, skip_video: int) -> list[tuple[float, str]]:
        """When the videos of all channels went or go public (lately and coming)."""
        out = []
        for ch in self.cfg["channels"]:
            for r in db.for_channel(ch["id"]).query(
                    "SELECT id, uploaded_at, yt_publish_at FROM videos WHERE status='uploaded' AND "
                    "COALESCE(yt_state,'') IN ('','public','scheduled') AND uploaded_at > ?",
                    (time.time() - 4 * 86400,)):
                if (ch["id"], r["id"]) != (skip_channel, skip_video):
                    out.append((brain._ts(r["yt_publish_at"]) or r["uploaded_at"], ch["id"]))
        return out

    def _upload(self, ch: dict, d, yt, vid: int, path: Path, md: dict) -> None:
        L = self.lang
        self._set(ch, t("st_uploading", L), 75)
        ycfg = dict(ch)
        row = d.one("SELECT publish_at FROM videos WHERE id=?", (vid,)) or {}
        public = ch.get("privacy_status", "public") == "public"
        now = time.time()
        wanted = max(now, brain._ts(row.get("publish_at")) or now)
        at = planner.free(wanted, ch["id"], self._taken(ch["id"], vid)) if public else wanted
        if at > wanted:
            at = max(at, now + 1200)
        if at > now + 900:
            ycfg["publish_at"] = _iso(at)
            d.execute("UPDATE videos SET publish_at=? WHERE id=?", (ycfg["publish_at"], vid))
        else:
            ycfg.pop("publish_at", None)
        try:
            yt_id = yt.upload(path, md["title"], md["description"], md["tags"], ycfg,
                              on_progress=lambda p: self._set(ch, f"{t('st_uploading', L)}: {pct(p, L)}",
                                                              75 + int(p * 0.25)))
        except Exception as e:
            # keep the file and status 'ready': the next slot uploads it without rendering again
            d.execute("UPDATE videos SET error=? WHERE id=?", (str(e)[:500], vid))
            raise
        quota.spend(uploads=1)
        scheduled = bool(ycfg.get("publish_at")) and public
        d.execute("UPDATE videos SET status='uploaded', youtube_id=?, uploaded_at=?, error=NULL, yt_state=?, "
                  "yt_publish_at=? WHERE id=?",
                  (yt_id, time.time(), "scheduled" if scheduled else ch.get("privacy_status", "public"),
                   ycfg.get("publish_at"), vid))
        self._thumbnail(ch, d, yt, vid, yt_id)
        self._first_comment(ch, d, yt, vid, yt_id)
        self._start_ab(ch, d, vid, yt_id, md)
        if ch.get("delete_after_upload"):
            path.unlink(missing_ok=True)
            d.execute("UPDATE videos SET file='' WHERE id=?", (vid,))
        if scheduled:
            text = f"{t('st_scheduled', L).format(time=f'{dt.datetime.fromtimestamp(at):%d.%m %H:%M}')}: {md['title']}"
        else:
            text = f"{t('st_uploaded', L)}: {md['title']}  →  youtube.com/shorts/{yt_id}"
        self._set(ch, text, 100)
        self.toasts.append((ch["id"], "done", f"{ch['name']}: {text}"))

    def _thumbnail(self, ch: dict, d, yt, vid: int, yt_id: str) -> None:
        """Upload the custom thumbnail (needs a phone-verified channel; skipped for a week if not)."""
        row = d.one("SELECT thumb FROM videos WHERE id=?", (vid,)) or {}
        thumb = Path(row.get("thumb") or "")
        if (not ch.get("thumbnail", True) or not row.get("thumb") or not thumb.exists()
                or time.time() - (d.kv_get("thumb_off") or 0) < 7 * 86400
                or not quota.can_spend(50, self.cfg["schedule"].get("quota_limit", 10000))):
            return
        try:
            yt.set_thumbnail(yt_id, thumb)
            quota.spend(units=50)
            d.execute("UPDATE videos SET thumb_set=1 WHERE id=?", (vid,))
        except Exception as e:  # noqa: BLE001
            text = str(e)
            if "403" in text or "forbidden" in text.lower() or "verif" in text.lower():
                d.kv_set("thumb_off", time.time())
                log.warning(t("warn_thumb_verify", self.lang))
            else:
                log.info("Thumbnail upload failed: %s", text[:300])

    def _first_comment(self, ch: dict, d, yt, vid: int, yt_id: str) -> None:
        """Ask viewers a question in the first comment (YouTube's API can't pin it)."""
        row = d.one("SELECT first_comment, publish_at FROM videos WHERE id=?", (vid,)) or {}
        text = (row.get("first_comment") or "").strip()
        if not text or text.startswith("✓") or not ch.get("first_comment", True):
            return
        if (brain._ts(row.get("publish_at")) or 0) > time.time():
            return  # still private until its publish time: the stats refresh posts it later
        if ch.get("profanity_filter", True) and not is_clean(text):
            return
        if not quota.can_spend(50, self.cfg["schedule"].get("quota_limit", 10000)):
            return
        try:
            yt.post_comment(yt_id, text)
            quota.spend(units=50)
            d.execute("UPDATE videos SET first_comment=? WHERE id=?", ("✓" + text, vid))
        except Exception as e:  # noqa: BLE001
            log.warning("First comment failed: %s", e)

    def _start_ab(self, ch: dict, d, vid: int, yt_id: str, md: dict) -> None:
        row = d.one("SELECT plan_json, thumb FROM videos WHERE id=?", (vid,)) or {}
        try:
            plan = json.loads(row.get("plan_json") or "{}")
        except ValueError:
            plan = {}
        title_b = plan.get("title_b")
        if ch.get("ab_titles", True) and title_b:
            title_b = brain.clean_title(title_b)
            analytics.start_ab(d, vid, yt_id, "title", [md["title"], title_b])
        if ch.get("ab_thumbnails", True) and row.get("thumb") and Path(row["thumb"]).exists():
            b = Path(row["thumb"]).with_name(Path(row["thumb"]).stem + "_b.jpg")
            if b.exists():
                analytics.start_ab(d, vid, yt_id, "thumbnail", [row["thumb"], str(b)])

    # ------------------------------------------------------------ the other jobs
    def connect(self, ch: dict) -> None:
        """Sign the channel in (opens the browser)."""
        info = self._yt(ch).connect()
        self.forget_connection(ch["id"])
        db.for_channel(ch["id"]).kv_set("channel", info)
        ch["youtube_title"] = info.get("title", "")
        if not db.for_channel(ch["id"]).one("SELECT 1 FROM videos LIMIT 1"):
            topics.follow_title(ch)
        config.save(self.cfg)
        self._blocked = {k: v for k, v in self._blocked.items() if k[0] != ch["id"]}
        db.for_channel(ch["id"]).kv_set("problem", None)
        self.toasts.append((ch["id"], "done", f"{ch['name']}: {ch['youtube_title']}"))

    def trends(self, ch: dict) -> None:
        L, d = self.lang, db.for_channel(ch["id"])
        self._set(ch, t("st_trends", L), 10)
        rows = trends.scan(self._yt(ch), ch, d, self.cfg["schedule"].get("quota_limit", 10000),
                           lambda p: self._set(ch, t("st_trends", L), p))
        self._set(ch, t("st_trends_found", L).format(n=len(rows)), 88)
        old = d.kv_get("trend_insights") or {}
        # the AI is asked only when the winners changed, at most once in 20 hours (saves the free AI limit)
        if rows and (not old.get("analyzed_at") or (time.time() - old["analyzed_at"] > 20 * 3600
                                                    and trends.changed(rows, old.get("from") or []))):
            d.kv_set("analyze_due", True)
            self.analyze(ch)
        else:
            self._set(ch, t("st_trends_done", L), 100)

    def analyze(self, ch: dict) -> None:
        """AI analysis of the saved trends (retried on its own, so no YouTube quota is spent again)."""
        d, llm = db.for_channel(ch["id"]), LLM(self.cfg)
        if llm.ready() and brain.latest_trends(d, 1):
            brain.analyze_trends(llm, ch, d, self.lang)
        d.kv_set("analyze_due", None)
        self._set(ch, t("st_trends_done", self.lang), 100)

    def stats(self, ch: dict) -> None:
        """Numbers of all videos (older ones less often), then comments of the last two days."""
        L, d, yt = self.lang, db.for_channel(ch["id"]), self._yt(ch)
        self._set(ch, t("st_stats", L), 10)
        try:
            self._channel_numbers(ch, d, yt)
        except Exception as e:  # noqa: BLE001
            log.warning("channel info: %s", e)
        counts = self._video_numbers(d, yt)
        if ch.get("comment_classify", True) or ch.get("reply_drafts", True) or ch.get("auto_reply"):
            self._set(ch, t("st_comments", L), 60)
            comments.fetch(self.cfg, d, yt, counts)
            try:
                got = comments.manage(self.cfg, ch, d, yt, LLM(self.cfg), brain.persona_text(ch))
                log.debug("[%s] comments: %s", ch["name"], got)
            except LLMBusy as e:
                if e.limit:
                    quota.llm_limit()
                log.info("Comments are sorted later: the AI service is busy")
        self._refresh_official(d, yt)
        self._refresh_ypp(d, yt)
        for v in d.query("SELECT id, youtube_id FROM videos WHERE status='uploaded' AND first_comment != '' "
                         "AND first_comment NOT LIKE '✓%' AND uploaded_at > ?", (time.time() - 3 * 86400,)):
            self._first_comment(ch, d, yt, v["id"], v["youtube_id"])  # scheduled videos that went public
        try:
            for line in analytics.run_ab(self.cfg, ch, d, yt):
                log.info("[%s] %s", ch["name"], line)
        except Exception as e:  # noqa: BLE001
            log.info("A/B tests skipped: %s", e)
        d.kv_set("last_stats", time.time())
        self._set(ch, t("st_stats_done", L), 100)

    def _channel_numbers(self, ch: dict, d, yt) -> None:
        info = yt.channel_info()
        quota.spend(units=1)
        d.kv_set("channel", info)
        if info.get("subscribers") is not None:
            hist = d.kv_get("subs_hist") or {}
            hist[dt.date.today().isoformat()] = info["subscribers"]
            d.kv_set("subs_hist", dict(sorted(hist.items())[-400:]))
        changed = ch.get("youtube_title") != info.get("title")
        ch["youtube_title"] = info.get("title", "")
        if info.get("description") and not ch.get("description"):
            ch["description"], changed = info["description"][:400], True
        if changed:
            config.save(self.cfg)

    @staticmethod
    def _to_refresh(d, rows: list[dict], now: float) -> list[str]:
        """New videos every time, up to a month old twice a day, older ones every second day."""
        last = {r["youtube_id"]: r["t"] for r in d.query("SELECT youtube_id, MAX(taken_at) t FROM stats "
                                                         "GROUP BY youtube_id")}
        asked = d.kv_get("asked") or {}
        out = []
        for r in rows:
            age = now - (r["uploaded_at"] or now)
            if age < 7 * 86400 or r["yt_state"] == "scheduled":
                wait = 0
            else:
                wait = 12 * 3600 if age < 30 * 86400 else 48 * 3600
            # an unchanged video gets no new row for 20 h, so the time of the last question is kept too
            seen = max(last.get(r["youtube_id"], 0), asked.get(r["youtube_id"], 0))
            if now - seen >= wait:
                out.append(r["youtube_id"])
        return out

    def _video_numbers(self, d, yt) -> dict[str, int]:
        """Refresh views/likes/comments. Returns YouTube's comment count per asked video."""
        rows = d.query("SELECT youtube_id, uploaded_at, yt_state FROM videos WHERE status='uploaded' "
                       "AND youtube_id IS NOT NULL")
        now = time.time()
        ids = self._to_refresh(d, rows, now)
        if not ids:
            return {}
        stats = yt.video_stats(ids)  # asked 50 ids at a time
        quota.spend(units=(len(ids) + 49) // 50)
        d.kv_set("asked", {**(d.kv_get("asked") or {}), **{i: now for i in ids}})
        d.executemany("UPDATE videos SET yt_state=?, yt_publish_at=COALESCE(?, yt_publish_at, NULLIF(publish_at,'')) "
                      "WHERE youtube_id=?", [
                          ("scheduled" if s.get("privacy") == "private" and s.get("publish_at")
                           else s.get("privacy") or "", s.get("publish_at") or None, i) for i, s in stats.items()])
        extra = {}
        if self._analytics_ok(d) and self._due(d, "per_video_at", 12 * 3600):
            try:
                first = min(r["uploaded_at"] for r in rows if r["uploaded_at"])
                extra = yt.analytics_per_video([r["youtube_id"] for r in rows], dt.date.fromtimestamp(first))
                d.kv_set("per_video_at", now)
            except AnalyticsDisabled as e:
                self._analytics_disabled(d, e)
            except Exception as e:  # noqa: BLE001
                log.warning("Analytics API: %s", e)
        d.executemany("INSERT INTO stats(youtube_id,taken_at,views,likes,comments,avg_view_duration,"
                      "avg_view_pct,subs_gained) VALUES(?,?,?,?,?,?,?,?)", self._stat_rows(d, stats, extra, now))
        return {i: s.get("comments") for i, s in stats.items()}

    @staticmethod
    def _stat_rows(d, stats: dict, extra: dict, now: float) -> list[tuple]:
        """One row per video. Watch data that did not arrive this time keeps its last known value, and 0
        (YouTube's answer while a video has no data yet) is stored as missing."""
        last = {r["youtube_id"]: r for r in d.query(
            "SELECT s.* FROM stats s JOIN (SELECT youtube_id y, MAX(taken_at) t FROM stats GROUP BY youtube_id) m "
            "ON m.y=s.youtube_id AND m.t=s.taken_at")}
        keys = ("views", "likes", "comments", "avg_view_duration", "avg_view_pct", "subs_gained")
        out = []
        for i, s in stats.items():
            old, new = last.get(i) or {}, extra.get(i) or {}
            row = (s.get("views"), s.get("likes"), s.get("comments"),
                   new.get("avg_view_duration") or old.get("avg_view_duration") or None,
                   new.get("avg_view_pct") or old.get("avg_view_pct") or None,
                   new["subs_gained"] if "subs_gained" in new else old.get("subs_gained"))
            if old and tuple(old.get(k) for k in keys) == row and now - old["taken_at"] < 20 * 3600:
                continue  # nothing new: keeps the database small
            out.append((i, now, *row))
        return out

    @staticmethod
    def _due(d, key: str, every: float) -> bool:
        return time.time() - (d.kv_get(key) or 0) >= every

    def _refresh_official(self, d, yt) -> None:
        """YouTube Analytics' own daily views, twice a day (finished days replace our estimates)."""
        if not self._due(d, "daily_official_at", 12 * 3600) or not self._analytics_ok(d):
            return
        try:
            got = yt.daily_views(60)
            if got:
                d.kv_set("daily_official", {**(d.kv_get("daily_official") or {}), **got})
            d.kv_set("daily_official_at", time.time())
        except AnalyticsDisabled as e:
            self._analytics_disabled(d, e)
        except Exception as e:  # noqa: BLE001
            log.info("Daily views not available: %s", e)

    def _refresh_ypp(self, d, yt) -> None:
        """Partner Program progress (subscribers + Shorts views in 90 days), once a day."""
        if time.time() - (d.kv_get("ypp") or {}).get("at", 0) < 20 * 3600 or not self._analytics_ok(d):
            return
        try:
            views = yt.shorts_views(90)
            d.kv_set("ypp", {"at": time.time(), "subs": (d.kv_get("channel") or {}).get("subscribers"),
                             "shorts_views": views["shorts"], "all_views": views["all"]})
        except AnalyticsDisabled as e:
            self._analytics_disabled(d, e)
        except Exception as e:  # noqa: BLE001
            log.info("YPP progress not available: %s", e)

    @staticmethod
    def _analytics_ok(d) -> bool:
        """False for 6 hours after Google said the Analytics API is not enabled."""
        return time.time() - (d.kv_get("analytics_off") or {}).get("at", 0) > 6 * 3600

    def _analytics_disabled(self, d, e: AnalyticsDisabled) -> None:
        """Tell the owner once a day how to turn the API on. A setup step, not an app error."""
        warned = (d.kv_get("analytics_off") or {}).get("warned", 0)
        if time.time() - warned > 24 * 3600:
            log.warning(t("warn_analytics_off", self.lang).format(url=e.url))
            warned = time.time()
        d.kv_set("analytics_off", {"at": time.time(), "warned": warned, "url": e.url})

    def report(self, ch: dict) -> None:
        L, d = self.lang, db.for_channel(ch["id"])
        if time.time() - (d.kv_get("last_stats") or 0) > 3600:  # fresh enough? skip extra API calls
            self.stats(ch)
        self._set(ch, t("st_report", L), 70)
        rep = brain.daily_report(LLM(self.cfg), ch, d, d.kv_get("channel"), L)
        d.kv_set("report_day", dt.date.today().isoformat())
        try:
            reports.send(self.cfg, ch, d, rep)
        except Exception as e:  # noqa: BLE001 - an upload must never break the report
            log.info("Report upload skipped: %s", e)
        try:
            advisor.recheck(self.cfg, ch, d)
            config.save(self.cfg)
        except Exception as e:  # noqa: BLE001
            log.info("Settings advice skipped: %s", e)
        self._set(ch, t("st_report_done", L), 100)

    def upkeep(self, ch: dict) -> None:
        d = db.for_channel(ch["id"])
        yt = self._yt(ch) if self.is_connected(ch["id"]) else None
        for title in upkeep.run(self.cfg, ch, d, yt, self.mpt, self.lang):
            self.toasts.append((ch["id"], "alert", f"{ch['name']}: {title}"))

    def backup(self, ch: dict) -> None:
        upkeep.backup(self.cfg, ch, db.for_channel(ch["id"]))
