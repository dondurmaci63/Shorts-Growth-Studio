"""2.1 core: the plan for four channels, the engine, comments, the settings move, figures and error files.
No keys and no network."""

import copy
import datetime as dt
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("SHORTSBOT_HOME", tempfile.mkdtemp(prefix="sgs_test_"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shortsbot import (comments, config, db, errors, figures, planner, quota, secrets, updater)  # noqa: E402
from shortsbot import engine as mod  # noqa: E402

H = 3600


def iso(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Home(unittest.TestCase):
    """Every test gets its own empty user folder."""

    def setUp(self):
        home = Path(tempfile.mkdtemp(prefix="sgs_home_"))
        patch = mock.patch.multiple(config, USER_DIR=home, CHANNELS_DIR=home / "channels", BACKUP_DIR=home / "backups",
                                    CONFIG_PATH=home / "config.json", CLIENT_SECRET_PATH=home / "client_secret.json")
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(self._close)
        self._close()
        self.home = home

    @staticmethod
    def _close():
        for cid in list(db._dbs):
            db.close(cid)

    def four(self):
        cfg = config.load()
        cfg["channels"] = [config.new_channel(n, **v) for n, v in (
            ("Tech Tips", {"category_id": "28"}), ("Space", {"videos_per_day": 5}),
            ("History", {"videos_per_day": 5, "region_code": "TR"}), ("Animals", {}))]
        for ch in cfg["channels"]:
            (config.channel_dir(ch["id"]) / "token.json").write_text("{}")
        cfg["active_channel"] = cfg["channels"][0]["id"]
        cfg["schedule"]["pause_on_battery"] = False
        return cfg


def add_video(cid, at, title="t", **extra):
    cols = {"created_at": at - H, "topic": title, "title": title, "status": "uploaded",
            "youtube_id": f"{cid}-{int(at)}", "uploaded_at": at - H, "yt_publish_at": iso(at), "yt_state": "public",
            **extra}
    db.for_channel(cid).execute(f"INSERT INTO videos({','.join(cols)}) VALUES({','.join('?' * len(cols))})",
                                tuple(cols.values()))
    return cols["youtube_id"]


class PlannerTest(Home):
    def test_a_week_with_four_channels(self):
        cfg = self.four()
        start = time.mktime((dt.date.today() + dt.timedelta(days=1)).timetuple())
        now, made = start, []
        off = (start + 2 * 86400 + 9 * H, start + 2 * 86400 + 19 * H)  # the PC is switched off for a while
        while now < start + 7 * 86400:
            if not off[0] <= now < off[1]:
                for e in planner.plan(cfg, now):
                    if e["state"] == "waiting" and now <= e["at"] <= now + H:
                        add_video(e["channel_id"], e["at"])
                        made.append((e["at"], e["channel_id"]))
            now += 900
        made.sort()
        self.assertGreater(len(made), 7 * 8)
        self.assertFalse([a for a, _ in made if off[0] + H <= a < off[1]], "missed slots are not made up")
        for (a, x), (b, y) in zip(made, made[1:]):
            self.assertGreaterEqual(b - a, planner.ANY_GAP)
        for ch in cfg["channels"]:
            own = [a for a, c in made if c == ch["id"]]
            self.assertTrue(own)
            self.assertTrue(all(b - a >= planner.OWN_GAP for a, b in zip(own, own[1:])))
        days = [dt.date.fromtimestamp(a) for a, _ in made]
        self.assertLessEqual(max(days.count(d) for d in set(days)), planner.DAILY_CAP)

    def test_paused_and_unconnected_channels_get_no_slot(self):
        cfg = self.four()
        a, b = cfg["channels"][0], cfg["channels"][1]
        a["autopilot"] = False
        (config.channel_dir(b["id"]) / "token.json").unlink()
        got = {e["channel_id"] for e in planner.plan(cfg)}
        self.assertFalse(got & {a["id"], b["id"]})


class Tube:
    def __init__(self):
        self.asked, self.uploads, self.comments = [], [], {}

    def _credentials(self):
        return True

    def new_comments(self, vid, known):
        self.asked.append(vid)
        out = []
        for c in self.comments.get(vid, []):
            if c in known:
                break
            out.append({"comment_id": c, "author": "a", "text": f"why does {c} happen?", "likes": 0,
                        "published_at": ""})
        return out

    def upload(self, path, title, description, tags, ch, on_progress=None):
        self.uploads.append(ch.get("publish_at"))
        return f"yt{len(self.uploads)}"

    def post_comment(self, *a):
        pass


class CommentsTest(Home):
    def test_only_new_comments_of_videos_two_days_old(self):
        cfg = self.four()
        ch = cfg["channels"][0]
        d, yt, now = db.for_channel(ch["id"]), Tube(), time.time()
        # made long ago, public since yesterday: counts; public for three days: does not
        new = add_video(ch["id"], now - 86400, created_at=now - 9 * 86400)
        old = add_video(ch["id"], now - 3 * 86400)
        yt.comments = {new: ["c1"], old: ["x1"]}
        sent = []

        class AI:
            def ready(self):
                return True

            def json(self, system, prompt, schema, **kw):
                sent.append(prompt)
                return {"items": [{"id": c, "category": "question", "reply": "Good one", "idea": ""}
                                  for c in ("c1", "c2") if f"{c} happen" in prompt]}
        self.assertEqual(comments.fetch(cfg, d, yt, {new: 1, old: 1}), 1)
        comments.manage(cfg, ch, d, yt, AI(), "")
        self.assertEqual(comments.fetch(cfg, d, yt, {new: 1, old: 2}), 0)  # same count: not even asked
        self.assertEqual(yt.asked, [new])
        yt.comments[new] = ["c2", "c1"]
        self.assertEqual(comments.fetch(cfg, d, yt, {new: 2}), 1)
        comments.manage(cfg, ch, d, yt, AI(), "")
        self.assertEqual(len(sent), 2)
        self.assertNotIn("c1 happen", sent[1])


SECRETS = {"gemini": "AIza-secret", "stock": "pix-secret", "eleven": "el-secret", "github": "ghp-secret"}


class MigrationTest(Home):
    def test_2_0_1_settings_keep_keys_channels_and_files(self):
        fake = mock.patch.object(secrets, "_dpapi", lambda data, protect: data[::-1])
        win = mock.patch.object(secrets, "sys", mock.Mock(platform="win32"))
        with fake, win:
            channels = [{"id": f"ch{i}", "name": f"Kanal {i}", "niche": f"niche {i}", "youtube_title": f"YT {i}",
                         "upload_times": ["09:00", "18:00"], "news": True, "brand_color": "#fff",
                         "competitors": ["x"], "autopilot": i != 3, "timezone": ""} for i in range(4)]
            old = {"config_version": 21, "active_channel": "ch2", "channels": channels,
                   "llm": {"provider": "gemini", "providers": {"gemini": {"api_key": secrets.protect(SECRETS["gemini"])}}},
                   "stock": {"pixabay_api_key": secrets.protect(SECRETS["stock"])},
                   "media": {"elevenlabs_api_key": secrets.protect(SECRETS["eleven"])},
                   "update": {"github_token": secrets.protect(SECRETS["github"]), "pinned_version": "2.0.0"},
                   "ui": {"language": "de", "theme": "neon", "accent": "red"}, "web": {"token": "w"},
                   "notify": {"telegram_token": "t"}}
            config.CONFIG_PATH.write_text(json.dumps(old), encoding="utf-8")
            for ch in channels:
                (config.channel_dir(ch["id"]) / "token.json").write_text(ch["id"])
                add_video(ch["id"], time.time() - 86400, title="kept")
            self._close()
            cfg = config.load()
            first = config.CONFIG_PATH.read_bytes()
            again = config.load()
            self.assertEqual(config.CONFIG_PATH.read_bytes(), first)
        self.assertEqual(cfg, again)
        self.assertEqual(cfg["config_version"], config.VERSION)
        self.assertEqual((cfg["llm"]["providers"]["gemini"]["api_key"], cfg["stock"]["pixabay_api_key"],
                          cfg["media"]["elevenlabs_api_key"], cfg["update"]["github_token"]), tuple(SECRETS.values()))
        self.assertNotIn(b"secret", first)
        self.assertEqual([(c["id"], c["name"], c["niche"], c["autopilot"]) for c in cfg["channels"]],
                         [(c["id"], c["name"], c["niche"], c["autopilot"]) for c in channels])
        self.assertEqual((cfg["active_channel"], cfg["ui"]["language"]), ("ch2", "en"))
        for gone in ("web", "notify"):
            self.assertNotIn(gone, cfg)
        for gone in ("upload_times", "news", "brand_color", "competitors"):
            self.assertNotIn(gone, cfg["channels"][0])
        self.assertNotIn("theme", cfg["ui"])
        self.assertEqual(json.loads((config.BACKUP_DIR / "config-2.0.json").read_text())["web"], {"token": "w"})
        for ch in channels:
            self.assertEqual((config.channel_dir(ch["id"]) / "token.json").read_text(), ch["id"])
            self.assertEqual(db.for_channel(ch["id"]).one("SELECT title FROM videos")["title"], "kept")


class FiguresTest(Home):
    def test_channels(self):
        cfg = self.four()
        a, b = cfg["channels"][0]["id"], cfg["channels"][1]["id"]
        d, now = db.for_channel(a), time.time()
        for i, (views, likes, score) in enumerate(((100, 10, 80), (300, 20, 90))):
            vid = add_video(a, now - (i + 2) * 86400, score=score)
            d.execute("INSERT INTO stats(youtube_id,taken_at,views,likes,comments) VALUES(?,?,?,?,?)",
                      (vid, now - H, views, likes, 1))
        d.kv_set("problem", {"text": "login", "until": now + H, "job": "stats"})
        rows = {r["id"]: r for r in figures.channels(cfg, 7, now)}
        got = rows[a]
        self.assertEqual((got["total"], got["likes"], got["comments"], got["like_rate"], got["quality"]),
                         (400, 30, 2, 7.5, 85.0))
        self.assertEqual((got["best_video"]["views"], got["videos_total"], got["problem"]), (300, 2, "login"))
        self.assertAlmostEqual(sum(x["views"] for x in got["daily"]), got["period"], delta=3)
        self.assertGreater(got["next_at"], now)
        empty = rows[b]
        for key in ("total", "period", "likes", "comments", "like_rate", "best_video", "quality", "last_at"):
            self.assertIsNone(empty[key], key)


class EngineTest(Home):
    PLAN = {"topic": "How rain smells", "angle": "a", "hook": "Rain has a smell", "script": "Rain has a smell. Why?",
            "title": "Why rain smells", "description": "d", "hashtags": ["#rain"], "search_terms": ["rain"],
            "format": "fact", "source": "ai"}

    def engine(self):
        cfg = self.four()
        e = mod.Engine(cfg)
        yt = Tube()
        patches = [mock.patch.object(mod.Engine, "_yt", lambda *_: yt),
                   mock.patch.object(mod, "LLM", lambda cfg: mock.Mock(ready=lambda: True)),
                   mock.patch.object(mod.Engine, "is_connected", staticmethod(lambda *_: True))]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        e.mpt = mock.Mock()
        return e, cfg, yt

    def test_produce_waits_for_approval_then_uploads(self):
        e, cfg, yt = self.engine()
        ch = cfg["channels"][0]
        ch["originality"] = False

        def render(self_, ch, d, yt, vid, plan, terms, md):
            path = config.channel_dir(ch["id"]) / "videos" / "v.mp4"
            path.write_bytes(b"x")
            return path, []
        with mock.patch.object(mod.Engine, "_plan_checked",
                               lambda *a: (copy.deepcopy(self.PLAN), {"verdict": "off", "issues": [], "score": 70})), \
                mock.patch.object(mod.Engine, "_render", render):
            self.assertTrue(e.run_job(ch["id"], "produce", {"at": time.time() + 3 * H}))
            d = db.for_channel(ch["id"])
            v = d.one("SELECT * FROM videos")
            self.assertEqual((v["status"], yt.uploads), ("review", []), d.kv_get("problem"))
            e.approve(ch["id"], v["id"])
            self.assertEqual(e.queued(), [(ch["id"], "produce")])
            self.assertTrue(e.run_job(ch["id"], "produce", {"video_id": v["id"]}))
        v = d.one("SELECT * FROM videos")
        self.assertEqual((v["status"], v["youtube_id"], v["yt_state"]), ("uploaded", "yt1", "scheduled"))

    def test_every_approved_video_is_uploaded(self):
        e, cfg, _yt = self.engine()
        cid = cfg["channels"][0]["id"]
        d = db.for_channel(cid)
        path = config.channel_dir(cid) / "v.mp4"
        path.write_bytes(b"x")
        ids = [d.execute("INSERT INTO videos(created_at,topic,title,status,kind,file) VALUES(?,?,?,'review','short',?)",
                         (time.time(), t, t, str(path))).lastrowid for t in "abc"]
        e._busy = (cid, "produce")  # approving while the channel is making a video
        for i in ids:
            e.approve(cid, i)
        self.assertEqual([x[4]["video_id"] for x in e._queue], ids)
        self.assertFalse(e.submit(cid, "produce"))
        e._queue.clear()  # the app was restarted
        e._busy = None
        e._due_uploads(time.time())
        e._due_uploads(time.time())
        self.assertEqual([x[4]["video_id"] for x in e._queue], ids)
        for i in ids:
            self.assertTrue(e.run_job(cid, "produce", {"video_id": i}))
        times = sorted(planner.publish_time(v) for v in d.query("SELECT * FROM videos"))
        self.assertTrue(all(b - a >= planner.OWN_GAP - 5 for a, b in zip(times, times[1:])), times)

    def test_one_channel_error_never_blocks_another(self):
        e, cfg, _yt = self.engine()
        a, b = cfg["channels"][0]["id"], cfg["channels"][1]["id"]
        with mock.patch.object(mod.Engine, "stats", side_effect=RuntimeError("quotaExceeded"), create=True):
            self.assertFalse(e.run_job(a, "stats"))
        now = time.time()
        self.assertTrue(e._blocked_now(a, "stats", now))
        self.assertFalse(e._blocked_now(b, "stats", now))
        self.assertGreater(db.for_channel(a).kv_get("problem")["until"], now)
        self.assertFalse(db.for_channel(b).kv_get("problem"))

    def test_only_a_used_up_limit_counts(self):
        e, cfg, _yt = self.engine()
        cid = cfg["channels"][0]["id"]
        with mock.patch.object(mod.quota, "llm_limit") as hit:
            for limit in (False, True):
                with mock.patch.object(mod.Engine, "trends", side_effect=mod.LLMBusy("busy", limit=limit)):
                    e.run_job(cid, "trends")
                self.assertEqual(hit.called, limit)

    def test_due_production_is_queued_once(self):
        e, cfg, _yt = self.engine()
        first = next(x for x in planner.plan(cfg) if x["state"] == "waiting")
        e._due_produce(first["at"] - H)
        e._due_produce(first["at"] - H)
        self.assertEqual([job for _, job in e.queued()], ["produce"])

    def test_reload_passes_new_footage_keys_on(self):
        e, cfg, _yt = self.engine()
        with mock.patch.object(mod, "MoneyPrinter") as printer, mock.patch.object(mod.threading, "Thread") as thread:
            e.reload(cfg)
            thread.assert_not_called()
            cfg["stock"]["pixabay_api_key"] = "new"
            e.reload(cfg)
        kw = thread.call_args.kwargs
        write = printer.return_value.write_material_keys
        waiting = threading.Thread(target=kw["target"])
        with e._render_lock:  # a render is running: the server must not be restarted now
            waiting.start()
            waiting.join(0.2)
            write.assert_not_called()
        waiting.join(5)
        write.assert_called_once_with({"pexels": "", "pixabay": "new", "coverr": ""})


class FilesTest(Home):
    def test_locked_error_file_never_raises(self):
        config.ensure_dirs()
        with mock.patch.object(config.os, "replace", side_effect=PermissionError(13, "locked")), \
                mock.patch.object(config.time, "sleep"):
            errors.record("x", RuntimeError("boom"))
            (config.USER_DIR / "errors.json").write_text('{"version": "0", "entries": [{}]}')
            self.assertEqual(errors.prune_on_update(), 1)
        self.assertFalse(list(config.USER_DIR.glob("*.tmp")))

    def test_a_short_lock_is_retried(self):
        config.ensure_dirs()
        real, calls = os.replace, []

        def replace(a, b):
            calls.append(a)
            if len(calls) < 3:
                raise PermissionError(13, "locked")
            real(a, b)
        with mock.patch.object(config.os, "replace", replace), mock.patch.object(config.time, "sleep"):
            config.atomic_write(config.USER_DIR / "a.txt", "ok")
        self.assertEqual((config.USER_DIR / "a.txt").read_text(), "ok")

    def test_only_known_leftovers_are_removed(self):
        folder = self.home / "shortsbot"
        folder.mkdir()
        for name in ("engine14.py", "news.py", "engine.py", "mine.py"):
            (folder / name).write_text("")
        (self.home / "news.py").write_text("")
        updater.remove_leftovers(self.home)
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["engine.py", "mine.py"])
        self.assertTrue((self.home / "news.py").exists())


if __name__ == "__main__":
    unittest.main()
