"""Runs the jobs (produce, trends, stats, report) for every channel, one at a time."""

from __future__ import annotations

import datetime as dt
import json
import logging
import queue
import re
import shutil
import threading
import time
import traceback
from pathlib import Path
from typing import Callable

from . import (advisor, brain, brand, config, db, edit, errors, languages, media, originality, policy, power, quota,
               reports, safety, stock, style, trends, tts, updater, visuals)
from .drive import DriveError
from .engine14 import Engine14
from .engine15 import Engine15
from .i18n import pct
from .i18n import t
from .inbox import InboxError
from .llm import LLM, LLMBusy
from .mpt import MoneyPrinter
from .youtube import AnalyticsDisabled, YouTube, YouTubeError

log = logging.getLogger("shortsbot")

JOBS = ("produce", "trends", "analyze", "stats", "report", "approve",
        "news", "clips", "rerender", "thumbs", "weekly")
# Lower number = runs first (hot news and approvals jump the queue, stats wait).
PRIORITY = {"approve": 1, "news": 2, "produce": 4, "rerender": 4, "clips": 6,
            "thumbs": 6, "trends": 7, "analyze": 7, "stats": 8, "report": 8, "weekly": 9}


MUSIC_TYPES = (".mp3", ".m4a", ".aac", ".wav", ".flac", ".ogg", ".opus")


LIVE_GAP = 2 * 3600      # two videos never go public closer together than this
WORK_GAP = 40 * 60       # the autopilot lets the PC rest between two videos


def free_moment(wanted: float, taken: list[float], gap: float = LIVE_GAP) -> float:
    """The first moment from `wanted` on that is at least `gap` away from every other video."""
    for other in sorted(taken):
        if abs(wanted - other) < gap:
            wanted = other + gap
    return wanted


class SetupError(RuntimeError):
    """Something the user must set up (not a bug): not connected, no AI key..."""


def _parse_utc(text: str | None) -> dt.datetime | None:
    try:
        return dt.datetime.strptime(text or "", "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return None


def is_temporary(e: Exception) -> bool:
    import requests
    return isinstance(e, (LLMBusy, tts.VoiceBusy, requests.ConnectionError, requests.Timeout))


_yt_cache: dict[str, YouTube] = {}


def youtube_for(channel_id: str) -> YouTube:
    """One YouTube object per channel (keeps its sign-in and API clients in memory)."""
    yt = _yt_cache.get(channel_id)
    if yt is None:
        yt = _yt_cache[channel_id] = YouTube(config.channel_dir(channel_id) / "token.json")
    return yt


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
    _yt_cache.pop(channel_id, None)


class Engine(Engine15, Engine14):
    def __init__(self, cfg: dict, dry_run: bool = False):
        self.cfg = cfg
        self.dry_run = dry_run  # 1.4: everything runs, but nothing is published (fake YouTube)
        self.jobs: queue.PriorityQueue = queue.PriorityQueue()
        self._seq = 0
        self.busy: tuple[str, str] | None = None
        self.status = ""
        self.progress = 0
        self._step: tuple = ()
        self.listeners: list[Callable[[], None]] = []
        self._stop = threading.Event()
        self._queued: set[tuple[str, str]] = set()
        self.mpt = MoneyPrinter(cfg)
        self._editor_cache: bool | None = None
        self.toasts: list[str] = []  # 1.5: short notices the window shows as pop-ups

    @property
    def lang(self) -> str:
        return self.cfg["ui"]["language"]

    # ----------------------------------------------------------- plumbing
    def reload(self, cfg: dict) -> None:
        proc = self.mpt._proc
        self.cfg = cfg
        self.mpt = MoneyPrinter(cfg)
        self.mpt._proc = proc
        self._editor_cache = None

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
        step = (ch["id"], re.sub(r"\d+", "", status))
        if step == self._step:  # only the percentage moved: the status line reads it, nothing else has to be redrawn
            return
        self._step = step
        log.info(self.status)
        self._notify()

    def submit(self, channel_id: str, name: str, priority: int | None = None) -> bool:
        key = (channel_id, name)
        if key in self._queued:
            return False
        self._queued.add(key)
        self._seq += 1
        prio = PRIORITY.get(name.partition(":")[0], 5) if priority is None else priority
        self.jobs.put((prio, self._seq, key))
        self._notify()
        return True

    def queued(self) -> list[tuple[str, str]]:
        """Waiting jobs in run order (for the queue view)."""
        with self.jobs.mutex:
            return [item[2] for item in sorted(self.jobs.queue)]

    def cancel_job(self, channel_id: str, name: str) -> bool:
        """Remove a waiting job (a running one finishes)."""
        with self.jobs.mutex:
            before = len(self.jobs.queue)
            self.jobs.queue = [x for x in self.jobs.queue if x[2] != (channel_id, name)]
            import heapq
            heapq.heapify(self.jobs.queue)
            removed = len(self.jobs.queue) < before
        self._queued.discard((channel_id, name))
        self._notify()
        return removed

    def start(self) -> None:
        try:
            self.migrate20()
            self.migrate14()
            for ch in self.cfg["channels"]:
                if ch.pop("auto_settings_due", None):
                    log.info("[%s] best settings: %d changed", ch["name"], len(advisor.auto(self.cfg, ch, db.for_channel(ch["id"]))))
                    config.save(self.cfg)
        except Exception:  # noqa: BLE001 - never block the start
            log.exception("v1.4 migration")
        threading.Thread(target=self._worker, daemon=True, name="worker").start()
        threading.Thread(target=self._scheduler, daemon=True, name="scheduler").start()
        m = self.cfg["moneyprinter"]
        # Always-on mode only when idle stop is off; otherwise the engine starts when a video is made.
        if m.get("auto_start") and not int(m.get("idle_stop_minutes", 10) or 0):
            threading.Thread(target=self.mpt.start_server, daemon=True).start()
        if self.cfg.get("web", {}).get("enabled"):
            from . import webpanel
            try:
                webpanel.start(self)
            except OSError as e:
                log.warning("Web panel could not start: %s", e)

    def stop(self) -> None:
        self._stop.set()
        if self.cfg.get("web", {}).get("enabled"):
            from . import webpanel
            webpanel.stop()
        self.mpt.stop_server()

    def _channel(self, channel_id: str) -> dict | None:
        return next((c for c in self.cfg["channels"] if c["id"] == channel_id), None)

    def _worker(self) -> None:
        while not self._stop.is_set():
            try:
                _prio, _n, (cid, name) = self.jobs.get(timeout=1)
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
                if not temporary and not isinstance(e, (SetupError, DriveError, InboxError)):  # only real bugs go to the bug report
                    errors.record(f"job:{base}", e)
                reason = t("err_ai_busy", self.lang) if isinstance(e, LLMBusy) else e
                msg = f"{t('error', self.lang)} ({t('job_' + base, self.lang)}): {reason}"
                if temporary and base in ("produce", "trends", "analyze"):
                    if base == "trends" and d.kv_get("last_trends", 0) > time.time() - 600:
                        base = "analyze"  # trends were saved, only the AI analysis needs a retry
                    retry = d.kv_get(f"{base}_retry") or {"n": 0}
                    if retry["n"] < 3:  # a busy AI service or a network blip: try again in 20 minutes
                        d.kv_set(f"{base}_retry", {"n": retry["n"] + 1, "arg": arg if base == "produce" else "",
                                                   "at": max(time.time() + 1200, getattr(e, "until", 0))})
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
                    self._tick(ch, config.channel_now(ch))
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
        # 1.4: temporary copies and caches stay small on a weak PC
        try:
            self.mpt.prune_local(2)
            stock.prune_clips(1500)
            d.execute("DELETE FROM news WHERE fetched_at < ?", (time.time() - 14 * 86400,))
            d.execute("DELETE FROM competitors WHERE taken_at < ?", (time.time() - 90 * 86400,))
        except Exception as e:  # noqa: BLE001
            log.info("cleanup: %s", e)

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
        try:
            self._tick15(ch, d, now)  # 1.5: inbox, morning summary, account care, Drive (also without autopilot)
        except Exception as e:  # noqa: BLE001
            log.warning("account jobs [%s]: %s", ch["name"], e)
        if not ch.get("autopilot", True) or self.cfg["schedule"].get("paused"):
            return
        self._tick14(ch, d, now)
        waiting_for_power = self.cfg["schedule"].get("pause_on_battery", True) and power.on_battery()
        connected = is_connected(ch["id"])
        for job in ("produce", "trends", "analyze"):
            retry = d.kv_get(f"{job}_retry")
            if retry and retry.get("at") and time.time() >= retry["at"] and connected and not waiting_for_power:
                if job == "produce" and self._producing(ch):
                    continue
                d.kv_set(f"{job}_retry", {"n": retry["n"], "at": None})
                self.submit(ch["id"], f"{job}:{retry['arg']}" if retry.get("arg") else job)
        done = d.kv_get("slots_done", {})
        tomorrow = (now + dt.timedelta(days=1)).strftime("%Y-%m-%d")
        lead = float(ch.get("prepare_hours", 10) or 0) if ch.get("schedule_publish", True) else 0.0
        skipped = set(d.kv_get("slots_skipped") or [])
        delays = d.kv_get("slots_delay") or {}
        for day in (now, now + dt.timedelta(days=1)):
            for slot_time in ch.get("upload_times", []):
                h, m = (int(x) for x in slot_time.split(":"))
                slot = day.replace(hour=h, minute=m, second=0, microsecond=0)
                key = f"{slot:%Y-%m-%d} {slot_time}"
                if key in done or key in skipped:  # made already / the owner cancelled this slot (1.4)
                    continue
                slot += dt.timedelta(minutes=int(delays.get(key) or 0))  # 1.4: the owner delayed this slot
                # Early: made up to `lead` hours before, YouTube publishes it on time (PC may be off then).
                early = bool(lead) and slot - dt.timedelta(hours=lead) <= now < slot - dt.timedelta(minutes=30)
                # On time / catch up if the PC was asleep (< 3 hours late): published right away.
                late = slot - dt.timedelta(minutes=30) <= now <= slot + dt.timedelta(hours=3)
                if not (early or late):
                    continue
                if waiting_for_power or not connected:  # try again later (charger / YouTube login)
                    continue
                # One video at a time, with a rest in between: never several in a row (2.0.1).
                rested = time.time() - (d.kv_get("auto_produce_at") or 0) >= WORK_GAP
                if self._producing(ch) or not (rested or slot - now < dt.timedelta(minutes=90)):
                    continue
                d.kv_set("auto_produce_at", time.time())
                done[key] = time.time()
                d.kv_set("slots_done", {k: v for k, v in done.items() if k[:10] in (today, tomorrow)})
                self.submit(ch["id"], f"produce:{self._utc(ch, slot)}" if early else "produce")
        if not connected:
            return
        sch = self.cfg["schedule"]
        cost = 2 * trends.POOL_MAX  # reading the channel pool; searches have their own allowance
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

    def _producing(self, ch: dict) -> bool:
        """Is a video of this channel being made or waiting to be made?"""
        return any(cid == ch["id"] and name.partition(":")[0] in ("produce", "rerender")
                   for cid, name in list(self._queued) + ([self.busy] if self.busy else []))

    @staticmethod
    def _utc(ch: dict, naive_slot: dt.datetime) -> str:
        """A slot in the channel's time zone -> UTC time for YouTube's publishAt."""
        z = config.zone(ch.get("timezone"))
        aware = naive_slot.replace(tzinfo=z) if z else naive_slot.astimezone()
        return aware.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    @staticmethod
    def _due(d, key: str, every_seconds: float) -> bool:
        return time.time() - (d.kv_get(key, 0) or 0) >= every_seconds

    # -------------------------------------------------------------- jobs
    def produce(self, ch: dict, publish_at: str = "", news_story: dict | None = None) -> None:
        L, d, yt = self.lang, db.for_channel(ch["id"]), self._yt(ch)
        llm = LLM(self.cfg)
        self._set(ch, t("st_checking", L), 2)
        if not self.dry_run:
            try:
                yt._credentials()  # fail early if this channel is not connected
            except YouTubeError as e:
                raise SetupError(t("err_not_connected", L)) from e
        # A video that rendered but failed to upload is uploaded first (no wasted render).
        pending = d.one("SELECT * FROM videos WHERE status='ready' AND youtube_id IS NULL AND file != '' "
                        "AND COALESCE(kind,'short')!='long' "
                        "AND created_at > ? ORDER BY priority DESC, id LIMIT 1", (time.time() - 3 * 86400,))
        if pending and Path(pending["file"]).exists():
            d.execute("UPDATE videos SET publish_at=? WHERE id=?", (publish_at, pending["id"]))
            md = {"title": pending["title"], "description": pending["description"],
                  "tags": [x for x in (pending["tags"] or "").split(",") if x]}
            self._upload(ch, d, yt, pending["id"], Path(pending["file"]), md)
            return
        if not llm.ready():
            raise SetupError(t("err_no_ai", L))
        self.mpt.ensure_up()
        # 1.4: a job that was cut off (crash, power loss) continues with its saved plan: no new AI calls.
        resumed = None
        for v in d.query("SELECT * FROM videos WHERE status='interrupted' AND plan_json IS NOT NULL "
                         "AND created_at > ? ORDER BY priority DESC, id", (time.time() - 2 * 86400,)):
            same = brain.too_similar(json.loads(v["plan_json"]), d, skip=v["id"], made_only=True)
            if not same:
                resumed = v
                break
            log.info("Unfinished video dropped, its subject is already published: %s", v["title"])  # 2.0.1
            d.execute("UPDATE videos SET status='cancelled', error=? WHERE id=?", (f"= {same}"[:200], v["id"]))
        if resumed:
            plan = json.loads(resumed["plan_json"])
            check = plan.pop("_check", {"verdict": "off", "issues": [], "score": None})
            vid = resumed["id"]
            md = {"title": resumed["title"], "description": resumed["description"],
                  "tags": [x for x in (resumed["tags"] or "").split(",") if x],
                  "hashtags": [x for x in (resumed["hashtags"] or "").split(",") if x]}
            terms = plan.get("_terms") or plan.get("search_terms") or []
            d.execute("UPDATE videos SET status='generating', error=NULL, error_count=error_count+1, publish_at=? "
                      "WHERE id=?", (publish_at, vid))
            log.info("Resuming an interrupted video: %s", resumed["title"])
        else:
            if news_story is None and ch.get("news"):
                news_story = self._news_for_slot(ch, d)
            self._set(ch, t("st_planning", L), 5)
            try:
                plan, check = self._plan_checked(ch, d, llm, news_story)
            finally:
                config.save(self.cfg)  # keeps an auto-selected AI model
            md = brain.finalize_metadata(plan)
            self._policy_text(ch, plan, md, check)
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
                "INSERT INTO videos(created_at,topic,angle,hook,script,title,description,tags,status,source,"
                "format,check_notes,series,part,score,first_comment,hashtags,publish_at,kind,sensitive,sources,"
                "plan_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (time.time(), plan["topic"], plan["angle"], plan["hook"], plan["script"], md["title"],
                 md["description"], ",".join(md["tags"]), "generating", plan["source"], plan.get("format"),
                 notes[:1000], plan.get("series") or "", plan.get("part") or 0, score, first_comment,
                 ",".join(md.get("hashtags", [])), publish_at, "news" if news_story else "short",
                 plan.get("sensitive") or "", json.dumps((news_story or {}).get("sources") or [], ensure_ascii=False),
                 json.dumps(dict(plan, _check=check), ensure_ascii=False, default=str))).lastrowid
            if news_story:
                from . import news as newsmod
                newsmod.mark_used(d, news_story["cluster"])
            brain.remember_format(d, plan.get("format", ""))
            log.info("Plan [%s, check %s]: %s | %s | %s", plan.get("format"), check["verdict"], plan["topic"],
                     md["title"], plan.get("why"))

        try:
            path, qc_issues = self._render(ch, d, yt, vid, plan, terms, md)
            d.execute("UPDATE videos SET status='ready', file=? WHERE id=?", (str(path), vid))
            self.mpt.last_used = time.time()
        except Exception as e:
            # A temporary problem keeps the plan for a resume; a real failure is shown on the Videos tab.
            status = "interrupted" if is_temporary(e) else "failed"
            d.execute("UPDATE videos SET status=?, error=? WHERE id=?", (status, str(e)[:500], vid))
            raise
        if self._needs_review(ch, d, vid, plan, md, check, qc_issues):
            d.execute("UPDATE videos SET status='review' WHERE id=?", (vid,))
            self._set(ch, f"👀 {t('st_waiting_review', L)}: {md['title']}", 100)
            return
        self._upload(ch, d, yt, vid, path, md)

    def _channel_brand(self, d, yt) -> dict:
        info = d.kv_get("channel") or {}
        if not info.get("thumbnail"):  # first video: fetch the channel name and picture once
            try:
                info = yt.channel_info()
                quota.spend(units=1)
                d.kv_set("channel", info)
            except Exception as e:
                log.info("Channel info for branding: %s", e)
        return info

    def _render(self, ch: dict, d, yt, vid: int, plan: dict, terms: list[str], md: dict) -> tuple[Path, list]:
        """Render, edit (1.3), brand and check one video. Returns (file, problems found)."""
        L = self.lang
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        vdir = config.channel_dir(ch["id"]) / "videos"
        path = vdir / f"{stamp}.mp4"
        use_editor = bool(ch.get("editor", True)) and self._editor_ok()
        progress = lambda p: self._set(ch, f"{t('st_rendering', L)}: {pct(p, L)}", 10 + int(p * 0.55))  # noqa: E731
        self._set(ch, f"{t('st_rendering', L)}: {plan['topic']}", 10)
        info = self._channel_brand(d, yt) if (ch.get("watermark", True) or ch.get("outro", True)) else {}
        title = info.get("title") or ch.get("youtube_title", "")
        st = style.resolve(ch)
        style_note = f"{st['pack']}/{st['fx_level']}"
        edited = None
        music, drawn = None, None
        if use_editor and visuals.settle(ch, plan) in visuals.DRAWN:
            drawn = self._draw(ch, vdir, stamp, plan)
        clips = [] if drawn else self._clips_for(ch, d, vid, terms)  # 1.4: own download, exact licence record
        if drawn:
            d.execute("INSERT INTO licenses(video_id,kind,source,item,url,author,license,added_at) VALUES(?,?,?,?,?,?,?,?)",
                      (vid, "drawing", "SG Studio", plan["visual_style"], "", "", "drawn by the app itself", time.time()))
            style_note = f"{plan['visual_style']}/{st['fx_level']}"
        if use_editor:
            if drawn:
                base, narration, srt = drawn
            else:
                task = tts.with_voice(ch, lambda c: self.mpt.make_video(
                    plan["topic"], plan["script"], terms, c, self.cfg["stock"]["source"],
                    self.cfg["moneyprinter"].get("max_generation_minutes", 30),
                    on_progress=progress, plain=True, materials=clips))
                base = self.mpt.download(task["videos"][0], vdir / f"{stamp}.base.mp4")
            try:
                self._set(ch, t("st_editing", L), 68)
                if not drawn:
                    narration, srt = tts.narration(self.cfg, self.mpt, ch, plan["script"], vdir / f"{stamp}.parts")
                music = (media.music(self.cfg, ch, st["music"], avoid=originality.recent_music(d))
                         if ch.get("music", "none") != "none" else None)
                edited = edit.render(self.cfg, ch, base, narration, srt, plan, path, title,
                                     info.get("thumbnail", ""), music=music)
                if not edited["ok"]:
                    raise RuntimeError(edited["error"])
                ev = edited["events"]
                style_note += f" · {len(ev['stickers'])} stickers, {len(ev['sounds'])} sfx, " \
                              f"{len(ev['punches'])} zooms" + (" + music" if music else "")
                if edited.get("credit"):
                    desc = (md["description"] + "\n\n" + edited["credit"])[:4900]
                    md["description"] = desc
                    d.execute("UPDATE videos SET description=? WHERE id=?", (desc, vid))
            except Exception as e:  # never lose the video: fall back to the engine's own captions
                log.warning("Editor failed, using the engine's captions instead: %s", str(e)[:300])
                errors.record("editor", e if isinstance(e, Exception) else str(e))
                edited = None
            if ch.get("thumbnail", True):
                thumb = edit.thumbnail(self.cfg, ch, base, (edited or {}).get("hook_text") or plan.get("hook_text")
                                       or plan["title"], vdir / f"{stamp}.jpg", at=1.2)
                if thumb:
                    d.execute("UPDATE videos SET thumb=? WHERE id=?", (str(thumb), vid))
                    if ch.get("ab_thumbnails", True) and plan.get("title_b"):  # 1.4: variant B for the A/B test
                        edit.thumbnail(self.cfg, ch, base, plan["title_b"][:40], vdir / f"{stamp}_b.jpg", at=3.0)
            shutil.rmtree(vdir / f"{stamp}.parts", ignore_errors=True)
            if edited:
                base.unlink(missing_ok=True)
        if not edited:
            if drawn:  # the drawing has no voice of its own: the engine makes a complete stock video
                plan["visual_style"], drawn = "stock", None
                clips = self._clips_for(ch, d, vid, terms)
                style_note = f"{st['pack']}/{st['fx_level']}"
            if use_editor:
                path.unlink(missing_ok=True)
                (vdir / f"{stamp}.base.mp4").unlink(missing_ok=True)
                style_note += " · engine captions"
            music = None
            task = tts.with_voice(ch, lambda c: self.mpt.make_video(
                    plan["topic"], plan["script"], terms, c, self.cfg["stock"]["source"],
                    self.cfg["moneyprinter"].get("max_generation_minutes", 30),
                    music=self._music_for(ch), on_progress=progress, materials=clips))
            path = self.mpt.download(task["videos"][0], path)
            if not path.exists() or path.stat().st_size < 10_000:
                raise RuntimeError("The rendered video file is empty or broken.")
            if ch.get("watermark", True) or ch.get("outro", True):
                self._set(ch, t("st_branding", L), 72)
                brand.apply(self.cfg, ch, path, title, info.get("thumbnail", ""))
        if edit.wrap_clips(self.cfg, ch, path):  # 1.4 brand kit: own intro / outro clip
            style_note += " · intro/outro"
        self._after_render(ch, d, vid, path, music, clips)
        issues = []
        if ch.get("video_qc", True):
            self._set(ch, t("st_qc", L), 73)
            issues = edit.quality_check(self.cfg, path, (edited or {}).get("duration", 0.0))
            if issues:
                log.warning("Video check found problems: %s", "; ".join(issues))
        d.execute("UPDATE videos SET style=?, qc=? WHERE id=?",
                  (style_note[:200], "; ".join(issues) if issues else "ok", vid))
        if not path.exists() or path.stat().st_size < 10_000:
            raise RuntimeError("The rendered video file is empty or broken.")
        return path, issues

    def _draw(self, ch: dict, vdir: Path, stamp: str, plan: dict) -> tuple[Path, Path, str] | None:
        """2.0: voice first, then the animation is drawn to its timing. None = use stock footage instead."""
        L = self.lang
        parts, base = vdir / f"{stamp}.parts", vdir / f"{stamp}.base.mp4"
        try:
            self._set(ch, t("st_drawing", L), 12)
            began = time.time()
            narration, srt = tts.narration(self.cfg, self.mpt, ch, plan["script"], parts)
            visuals.draw(self.cfg, ch, plan, narration, srt, base,
                         on_progress=lambda p: self._set(ch, f"{t('st_drawing', L)}: {pct(p, L)}", 15 + int(p * .5)))
            log.info("Animation (%s) drawn in %.0f s", plan["visual_style"], time.time() - began)
            return base, narration, srt
        except Exception as e:  # never lose the video: real footage instead
            if is_temporary(e):
                raise
            log.warning("Animation failed, using stock footage instead: %s", str(e)[:300])
            errors.record("animation", e)
            plan.pop("_drawn", None)
            plan.pop("_sounds", None)
            plan["visual_style"] = "stock"
            shutil.rmtree(parts, ignore_errors=True)
            base.unlink(missing_ok=True)
            return None

    def _thumbnail(self, ch: dict, d, yt, vid: int, yt_id: str) -> None:
        """Upload the custom thumbnail (needs a phone-verified channel; skipped for a week if not)."""
        row = d.one("SELECT thumb FROM videos WHERE id=?", (vid,)) or {}
        thumb = Path(row.get("thumb") or "")
        off = d.kv_get("thumb_off") or 0
        if not ch.get("thumbnail", True) or not row.get("thumb") or not thumb.exists() or time.time() - off < 7 * 86400:
            return
        if not quota.can_spend(50, self.cfg["schedule"].get("quota_limit", 10000)):
            return
        try:
            yt.set_thumbnail(yt_id, thumb)
            quota.spend(units=50)
            d.execute("UPDATE videos SET thumb_set=1 WHERE id=?", (vid,))
            log.info("Thumbnail uploaded")
        except Exception as e:
            text = str(e)
            if "403" in text or "forbidden" in text.lower() or "verif" in text.lower():
                d.kv_set("thumb_off", time.time())
                log.warning(t("warn_thumb_verify", self.lang))
            else:
                log.info("Thumbnail upload failed: %s", text[:300])

    def _editor_ok(self) -> bool:
        if self._editor_cache is None:
            self._editor_cache = edit.available(self.cfg)
            if not self._editor_cache:
                log.warning("The video editor needs ffmpeg with subtitle support; using the engine's captions")
        return self._editor_cache

    def approve(self, ch: dict, video_id: str) -> None:
        """Upload a video the owner approved on the Videos tab."""
        d, yt = db.for_channel(ch["id"]), self._yt(ch)
        v = d.one("SELECT * FROM videos WHERE id=? AND status='review'", (int(video_id),))
        if not v:
            return
        if not v["file"] or not Path(v["file"]).exists():
            d.execute("UPDATE videos SET status='failed', error=? WHERE id=?", ("video file missing", v["id"]))
            raise RuntimeError("The video file is missing, it can't be uploaded.")
        if not self.dry_run:
            try:
                yt._credentials()
            except YouTubeError as e:
                raise SetupError(t("err_not_connected", self.lang)) from e
        md = {"title": v["title"], "description": v["description"],
              "tags": [x for x in (v["tags"] or "").split(",") if x]}
        self._upload(ch, d, yt, v["id"], Path(v["file"]), md)

    def _plan_checked(self, ch: dict, d, llm, news_story: dict | None = None) -> tuple[dict, dict]:
        """Plan, avoid repeats, research similar hits, then the editor checks and improves the plan
        (at most 2 editor rounds to save AI quota). Risky plans are re-planned once."""
        L = self.lang
        avoid = None
        no_persona = False
        check: dict = {"verdict": "off", "issues": [], "score": None}
        for attempt in range(3):
            plan = brain.plan_video(llm, ch, d, L, avoid=avoid, news=news_story, no_persona=no_persona)
            repeat = brain.too_similar(plan, d)
            plan["_repeat"] = repeat if plan.get("source") != "owner" else None
            if repeat and attempt < 2 and plan.get("source") != "owner":
                log.info("Plan too close to an old video (%s), planning again", repeat)
                avoid = f"{avoid}; {repeat}" if avoid else repeat
                continue
            # 1.4: originality (script overlap / same template) and policy, one re-plan at most
            orig = originality.check_script(d, plan.get("script", "")) if ch.get("originality", True) else {"ok": True}
            plan["_originality"] = orig
            banned = policy.banned_found(ch, plan.get("script", ""), plan.get("title", ""), plan.get("topic", ""))
            sensitive_persona = (ch.get("sensitive_guard", True) and plan.get("sensitive") in ("health", "finance", "legal")
                                 and not plan.get("no_persona"))
            if attempt == 0 and plan.get("source") != "owner" and (not orig["ok"] or banned or sensitive_persona):
                log.info("Re-planning: %s", "; ".join(x for x in (
                    orig.get("note", ""), "banned: " + ", ".join(banned) if banned else "",
                    "sensitive topic without persona" if sensitive_persona else "") if x))
                avoid = originality.variation_hint(orig, plan.get("title", "")) if not orig["ok"] else (
                    f"do not use: {', '.join(banned)}" if banned else None)
                no_persona = no_persona or sensitive_persona
                continue
            improve = bool(ch.get("quality_loop", True))
            if not (ch.get("fact_check", True) or improve):
                check = {"verdict": "off", "issues": [], "score": None}
            else:
                self._set(ch, t("st_fact_check", L), 8)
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
                if check["verdict"] == "risky" and attempt == 0 and plan.get("source") != "owner":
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
        used = d.kv_get("research_day") or {}
        if used.get(today, 0) >= 3 or not quota.can_search():
            return similar
        if not quota.can_spend(1, self.cfg["schedule"].get("quota_limit", 10000)):
            return similar
        d.kv_set("research_day", {today: used.get(today, 0) + 1})
        try:
            lng = ch.get("content_language", "en")
            rows = self._yt(ch).search_similar(
                plan.get("topic", ""), ch.get("region_code") or languages.lang(lng)["region"], lng,
                ch.get("category_id", ""))[:6]
            quota.spend(units=1, searches=1)
            d.kv_set(key, {"at": time.time(), "rows": rows})
            return similar + rows
        except Exception as e:
            log.info("Research search skipped: %s", e)
            return similar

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
        ycfg = dict(ch)
        row = d.one("SELECT publish_at FROM videos WHERE id=?", (vid,)) or {}
        when = _parse_utc(row.get("publish_at"))
        now = time.time()
        wanted = max(now, when.timestamp() if when else now)
        at = free_moment(wanted, self._live_times(d, vid)) if ch.get("privacy_status", "public") == "public" else wanted
        if at > wanted:
            at = max(at, now + 1200)
            log.info("Another video goes public around then: this one waits until %s", f"{dt.datetime.fromtimestamp(at):%d.%m %H:%M}")
        if at > now + 900:
            when = dt.datetime.fromtimestamp(at, dt.timezone.utc)
            ycfg["publish_at"] = when.strftime("%Y-%m-%dT%H:%M:%SZ")
            d.execute("UPDATE videos SET publish_at=? WHERE id=?", (ycfg["publish_at"], vid))
        try:
            yt_id = yt.upload(path, md["title"], md["description"], md["tags"], ycfg,
                              on_progress=lambda p: self._set(ch, f"{t('st_uploading', L)}: {pct(p, L)}",
                                                              75 + int(p * 0.25)))
        except Exception as e:
            # Keep the file and status 'ready': the next slot uploads it without rendering again.
            d.execute("UPDATE videos SET error=? WHERE id=?", (str(e)[:500], vid))
            raise
        quota.spend(uploads=1)
        scheduled = bool(ycfg.get("publish_at")) and ch.get("privacy_status", "public") == "public"
        d.execute("UPDATE videos SET status='uploaded', youtube_id=?, uploaded_at=?, error=NULL, yt_state=?, "
                  "yt_publish_at=? WHERE id=?",
                  (yt_id, time.time(), "scheduled" if scheduled else ch.get("privacy_status", "public"),
                   ycfg.get("publish_at") or None, vid))
        self._thumbnail(ch, d, yt, vid, yt_id)
        self._first_comment(ch, d, yt, vid, yt_id)
        self._after_upload(ch, d, vid, yt_id, path, md, ycfg.get("publish_at") or "")
        if ch.get("delete_after_upload"):
            path.unlink(missing_ok=True)
            d.execute("UPDATE videos SET file='' WHERE id=?", (vid,))
        if ycfg.get("publish_at") and ch.get("privacy_status", "public") == "public":
            local = when.astimezone().strftime("%d.%m %H:%M")
            self._set(ch, f"{t('st_scheduled', L).format(time=local)}: {md['title']}", 100)
            return
        self._set(ch, f"{t('st_uploaded', L)}: {md['title']}  →  youtube.com/shorts/{yt_id}", 100)

    @staticmethod
    def _live_times(d, skip: int) -> list[float]:
        """When the channel's latest and coming videos went or go public."""
        out = []
        for r in d.query("SELECT uploaded_at, yt_publish_at FROM videos WHERE status='uploaded' AND id != ? "
                         "AND COALESCE(yt_state,'') IN ('','public','scheduled') AND uploaded_at > ?",
                         (skip, time.time() - 4 * 86400)):
            when = _parse_utc(r["yt_publish_at"])
            out.append(when.timestamp() if when else r["uploaded_at"])
        return out

    def _first_comment(self, ch: dict, d, yt, vid: int, yt_id: str) -> None:
        """Ask viewers a question in the first comment (YouTube's API can't pin it)."""
        row = d.one("SELECT first_comment, publish_at FROM videos WHERE id=?", (vid,)) or {}
        text = (row.get("first_comment") or "").strip()
        if not text or text.startswith("✓") or not ch.get("first_comment", True):
            return
        when = _parse_utc(row.get("publish_at"))
        if when and when > dt.datetime.now(dt.timezone.utc):
            return  # still private until its publish time: the stats refresh posts it later
        if ch.get("profanity_filter", True) and not safety.is_clean(text):
            return
        if not quota.can_spend(50, self.cfg["schedule"].get("quota_limit", 10000)):
            return
        try:
            yt.post_comment(yt_id, text)
            quota.spend(units=50)
            d.execute("UPDATE videos SET first_comment=? WHERE id=?", ("✓" + text, vid))
        except Exception as e:
            log.warning("First comment failed: %s", e)

    def trends(self, ch: dict) -> None:
        L, d, yt = self.lang, db.for_channel(ch["id"]), self._yt(ch)
        self._set(ch, t("st_trends", L), 10)
        rows = trends.scan(yt, ch, d, self.cfg["schedule"].get("quota_limit", 10000),
                           lambda p: self._set(ch, t("st_trends", L), p))
        self._set(ch, t("st_trends_found", L).format(n=len(rows)), 88)
        old = d.kv_get("trend_insights") or {}
        # The AI is asked only when the winners changed, at most once in 20 hours (saves the free AI limit).
        if rows and (not old.get("analyzed_at") or (time.time() - old["analyzed_at"] > 20 * 3600
                                                    and trends.changed(rows, old.get("from") or []))):
            self.analyze(ch)
            return
        self._set(ch, t("st_trends_done", L), 100)

    def analyze(self, ch: dict) -> None:
        """AI analysis of the saved trends (retried on its own, so no extra YouTube quota is spent)."""
        L, d = self.lang, db.for_channel(ch["id"])
        llm = LLM(self.cfg)
        if llm.ready() and brain.latest_trends(d, 1):
            brain.analyze_trends(llm, ch, d, L)
        self._set(ch, t("st_trends_done", L), 100)

    def stats(self, ch: dict) -> None:
        L, d, yt = self.lang, db.for_channel(ch["id"]), self._yt(ch)
        self._set(ch, t("st_stats", L), 10)
        try:
            info = yt.channel_info()
            d.kv_set("channel", info)
            changed = ch.get("youtube_title") != info["title"]
            ch["youtube_title"] = info["title"]
            if info.get("description") and not ch.get("description"):
                ch["description"] = info["description"][:400]  # 1.3: used by Best settings
                changed = True
            if changed:
                config.save(self.cfg)
        except Exception as e:
            log.warning("channel info: %s", e)
        rows = d.query("SELECT youtube_id, uploaded_at FROM videos WHERE status='uploaded' AND youtube_id IS NOT NULL")
        ids = [r["youtube_id"] for r in rows]
        quota.spend(units=2 + (len(ids) + 49) // 50)
        if ids:
            stats = yt.video_stats(ids)
            # 1.4: remember private / scheduled / public so only public videos are analysed
            d.executemany("UPDATE videos SET yt_state=?, yt_publish_at=COALESCE(?, yt_publish_at, NULLIF(publish_at,'')) "
                          "WHERE youtube_id=?", [
                ("scheduled" if s.get("privacy") == "private" and s.get("publish_at") else s.get("privacy") or "",
                 s.get("publish_at") or None, i) for i, s in stats.items()])
            extra = {}
            if self._analytics_ok(d):
                try:
                    first = min(r["uploaded_at"] for r in rows)
                    extra = yt.analytics_per_video(ids, dt.date.fromtimestamp(first))
                except AnalyticsDisabled as e:
                    self._analytics_disabled(ch, d, e)
                except Exception as e:
                    log.warning("Analytics API: %s", e)
            now = time.time()
            d.executemany(
                "INSERT INTO stats(youtube_id,taken_at,views,likes,comments,avg_view_duration,"
                "avg_view_pct,subs_gained) VALUES(?,?,?,?,?,?,?,?)",
                self._stat_rows(d, stats, extra, now))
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
        self._refresh_official(ch, d, yt)
        self._refresh_ypp(d, yt)
        for v in d.query("SELECT id, youtube_id FROM videos WHERE status='uploaded' AND first_comment != '' "
                         "AND first_comment NOT LIKE '✓%' AND uploaded_at > ?", (time.time() - 3 * 86400,)):
            self._first_comment(ch, d, yt, v["id"], v["youtube_id"])  # scheduled videos that went public
        if ch.get("auto_reply") and not ch.get("comment_classify", True):
            try:
                self._auto_replies(ch, d, yt)
            except LLMBusy:
                log.info("Auto replies postponed: the AI service is busy")
        self._after_stats(ch, d, yt)
        d.kv_set("last_stats", time.time())
        self._set(ch, t("st_stats_done", L), 100)

    @staticmethod
    def _stat_rows(d, stats: dict, extra: dict, now: float) -> list[tuple]:
        """One row per video. Watch data that did not arrive this time keeps its last known value, and 0
        (YouTube's answer while a video has no data yet) is stored as missing."""
        last = {r["youtube_id"]: r for r in d.query(
            "SELECT s.* FROM stats s JOIN (SELECT youtube_id y, MAX(taken_at) t FROM stats GROUP BY youtube_id) m "
            "ON m.y=s.youtube_id AND m.t=s.taken_at")}
        out = []
        for i, s in stats.items():
            old, new = last.get(i) or {}, extra.get(i) or {}
            row = (s["views"], s["likes"], s["comments"], new.get("avg_view_duration") or old.get("avg_view_duration") or None,
                   new.get("avg_view_pct") or old.get("avg_view_pct") or None,
                   new["subs_gained"] if "subs_gained" in new else old.get("subs_gained"))
            keys = ("views", "likes", "comments", "avg_view_duration", "avg_view_pct", "subs_gained")
            if old and tuple(old.get(k) for k in keys) == row and now - old["taken_at"] < 20 * 3600:
                continue  # nothing new: keeps the database small
            out.append((i, now, *row))
        return out

    def _refresh_official(self, ch: dict, d, yt) -> None:
        """YouTube Analytics' own daily views, twice a day (finished days replace our estimates)."""
        if not self._due(d, "daily_official_at", 12 * 3600) or not self._analytics_ok(d):
            return
        try:
            got = yt.daily_views(60)
            if got:
                d.kv_set("daily_official", {**(d.kv_get("daily_official") or {}), **got})
            d.kv_set("daily_official_at", time.time())
        except AnalyticsDisabled as e:
            self._analytics_disabled(ch, d, e)
        except Exception as e:
            log.info("Daily views not available: %s", e)

    def _refresh_ypp(self, d, yt) -> None:
        """Partner Program progress (subscribers + Shorts views in 90 days), once a day."""
        old = d.kv_get("ypp") or {}
        if time.time() - old.get("at", 0) < 20 * 3600 or not self._analytics_ok(d):
            return
        try:
            views = yt.shorts_views(90)
            info = d.kv_get("channel") or {}
            d.kv_set("ypp", {"at": time.time(), "subs": info.get("subscribers"),
                             "shorts_views": views["shorts"], "all_views": views["all"]})
        except AnalyticsDisabled as e:
            self._analytics_disabled(None, d, e)
        except Exception as e:
            log.info("YPP progress not available: %s", e)

    @staticmethod
    def _analytics_ok(d) -> bool:
        """False for 6 hours after Google said the Analytics API is not enabled (no log spam)."""
        off = d.kv_get("analytics_off") or {}
        return time.time() - off.get("at", 0) > 6 * 3600

    def _analytics_disabled(self, ch: dict | None, d, e: AnalyticsDisabled) -> None:
        """Tell the user once a day how to turn the API on. It's a setup step, not an app error."""
        off = d.kv_get("analytics_off") or {}
        warned = off.get("warned", 0)
        msg = t("warn_analytics_off", self.lang).format(url=e.url)
        if time.time() - warned > 24 * 3600:
            log.warning(msg)
            warned = time.time()
        else:
            log.info(msg)
        d.kv_set("analytics_off", {"at": time.time(), "warned": warned, "url": e.url})

    def _auto_replies(self, ch: dict, d, yt) -> None:
        """Answer new viewer comments as the host. Toxic ones are skipped, never answered."""
        today = dt.date.today().isoformat()
        done = d.kv_get("replies_day") or {}
        sent = done.get(today, 0)
        left = int(ch.get("auto_reply_per_day", 10) or 0) - sent
        if left <= 0:
            return
        me = (ch.get("youtube_title") or "").strip().lower()
        rows = d.query(
            "SELECT c.comment_id, c.text, c.author, v.title FROM comments c JOIN videos v "
            "ON v.youtube_id=c.youtube_id WHERE c.replied IS NULL AND c.fetched_at > ? "
            "ORDER BY c.likes DESC, c.fetched_at DESC LIMIT ?", (time.time() - 7 * 86400, left * 2))
        todo = []
        for r in rows:
            if (r["author"] or "").strip().lower() == me:
                d.execute("UPDATE comments SET replied='-' WHERE comment_id=?", (r["comment_id"],))
            elif ch.get("profanity_filter", True) and not safety.is_clean(r["text"]):
                d.execute("UPDATE comments SET replied='-' WHERE comment_id=?", (r["comment_id"],))
            else:
                todo.append(r)
        if not todo:
            return
        replies = brain.write_replies(LLM(self.cfg), ch, todo[:left])
        limit = self.cfg["schedule"].get("quota_limit", 10000)
        for r in todo[:left]:
            text = replies.get(r["comment_id"])
            if not text:
                d.execute("UPDATE comments SET replied='-' WHERE comment_id=?", (r["comment_id"],))
                continue
            if not quota.can_spend(50, limit):
                break
            try:
                yt.reply_comment(r["comment_id"], text)
            except Exception as e:
                log.warning("Reply failed: %s", e)
                continue
            quota.spend(units=50)
            sent += 1
            d.execute("UPDATE comments SET replied=? WHERE comment_id=?", (text, r["comment_id"]))
        d.kv_set("replies_day", {today: sent})
        log.info("[%s] replied to %d comments today", ch["name"], sent)

    def report(self, ch: dict) -> None:
        L, d = self.lang, db.for_channel(ch["id"])
        if time.time() - (d.kv_get("last_stats", 0) or 0) > 3600:  # fresh enough? skip extra API calls
            self.stats(ch)
        self._set(ch, t("st_report", L), 70)
        rep = brain.daily_report(LLM(self.cfg), ch, d, d.kv_get("channel"), L)
        self._adjust_times(ch, d)
        try:
            for link in reports.send(self.cfg, ch, d, rep):
                log.info("Daily summary sent: %s", link)
        except Exception as e:  # a report upload must never break the daily report
            log.info("Report upload skipped: %s", e)
        try:
            advice = advisor.recheck(self.cfg, ch, d)
            config.save(self.cfg)
            if advice:
                log.info("[%s] %s", ch["name"], t("advice_new", L).format(n=len(advice)))
        except Exception as e:
            log.info("Settings advice skipped: %s", e)
        self._set(ch, t("st_report_done", L), 100)

    def _adjust_times(self, ch: dict, d) -> None:
        """Weekly: move upload times to the 3 hours that worked best."""
        if not ch.get("auto_times") or time.time() - (d.kv_get("times_adjusted", 0) or 0) < 7 * 86400:
            return
        hours = [h["hour"] for h in brain.best_hours(d)[:3]]
        if not hours:
            return
        times = languages.upload_times(ch.get("region_code") or "US", len(ch.get("upload_times") or []) or 5, hours)
        d.kv_set("times_adjusted", time.time())
        if times != sorted(ch.get("upload_times", [])):
            log.info("[%s] upload times moved to %s (best hours)", ch["name"], ", ".join(times))
            ch["upload_times"] = times
            config.save(self.cfg)
