"""2.1 whole paths: produce with real drawing and editing, the day's scheduling, upkeep, Drive, updates.
No keys and no network: the outside world is faked."""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("SHORTSBOT_HOME", tempfile.mkdtemp(prefix="sgs_test_"))
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import cli  # noqa: E402
from shortsbot import config, db, drive, edit, planner, updater, upkeep, visuals  # noqa: E402
from shortsbot import engine as mod  # noqa: E402
from shortsbot.llm import LLMBusy  # noqa: E402
from test_engine import H, Home, add_video, iso  # noqa: E402

DAY = 86400
FFMPEG = edit.find_ffmpeg({"moneyprinter": {}})


@unittest.skipUnless(FFMPEG, "ffmpeg is not installed")
class ProduceTest(Home):
    """Plan to (fake) upload with the real pictures, editor and quality check."""

    def produce(self, style):
        cfg = self.four()
        ch = cfg["channels"][0]
        ch.update(visual_style=style, review_before_publish=False, approve_first=0, stickers=False, music="none")
        d = db.for_channel(ch["id"])
        d.kv_set("looks_recent", ["older"])
        e = mod.Engine(cfg)
        with cli.dry_world(e, self.home / "work"):
            ok = e.run_job(ch["id"], "produce", {"at": time.time() + 3 * H})
        self.assertTrue(ok, e.status.get(ch["id"]))
        return d, d.one("SELECT * FROM videos"), ch

    def check_file(self, row):
        self.assertEqual((row["status"], row["yt_state"], row["qc"]), ("uploaded", "scheduled", "ok"), row["error"])
        self.assertTrue(row["yt_publish_at"])
        probe = shutil.which("ffprobe")
        self.assertTrue(probe, "ffprobe is needed for this check")
        out = json.loads(subprocess.run([probe, "-v", "error", "-show_streams", "-show_format", "-of", "json",
                                         row["file"]], capture_output=True, text=True, check=True).stdout)
        streams = {s["codec_type"]: s for s in out["streams"]}
        self.assertEqual((streams["video"]["codec_name"], streams["video"]["width"], streams["video"]["height"]),
                         ("h264", 1080, 1920))
        self.assertEqual(streams["audio"]["codec_name"], "aac")
        self.assertTrue(6 < float(out["format"]["duration"]) < 11, out["format"]["duration"])
        sent = [json.loads(x) for x in (Path(row["file"]).parents[1] / "dry_run.jsonl").read_text().splitlines()]
        self.assertEqual([x["publish_at"] for x in sent if "upload" in x], [row["yt_publish_at"]])

    def test_pixel(self):
        d, row, _ = self.produce("pixel")
        self.check_file(row)
        looks = d.kv_get("looks_recent")
        self.assertEqual((len(looks), looks[0]), (2, "older"))
        self.assertIn("|", looks[1])
        self.assertTrue(row["style"].startswith("pixel/"), row["style"])

    def test_stock(self):
        d, row, _ = self.produce("stock")
        self.check_file(row)
        self.assertEqual(d.kv_get("looks_recent"), ["older"])
        self.assertEqual(d.one("SELECT COUNT(*) n FROM licenses WHERE source='test'")["n"], 2)

    def test_drawing_fails_footage_is_used(self):
        plans = []

        def broken(_cfg, _ch, plan, *_args, **_kw):
            plan["_look"] = plan["_drawn"] = "half done"
            plans.append(plan)
            raise RuntimeError("the drawing broke")

        with mock.patch.object(visuals, "draw", broken):
            d, row, _ = self.produce("pixel")
        self.check_file(row)
        self.assertEqual(len(plans), 1)
        self.assertNotIn("_look", plans[0])
        self.assertEqual((plans[0]["visual_style"], d.kv_get("looks_recent")), ("stock", ["older"]))


class Clock:
    def __init__(self, now):
        self.now = now

    def __call__(self):
        return self.now


class Tube(cli.DryYouTube):
    """A fake channel; `fail` is raised by the named call."""

    def __init__(self, folder, fail=None, error=None):
        super().__init__(folder)
        self.fail, self.error, self.uploads = fail, error, []

    def _credentials(self):
        if self.fail == "login":
            raise self.error

    def upload(self, path, title, description, tags, ycfg, on_progress=None):
        if self.fail == "upload":
            raise self.error
        self.uploads.append(ycfg.get("publish_at"))
        return super().upload(path, title, description, tags, ycfg)


class SchedulingTest(Home):
    def engine(self, cfg, clock):
        for patch in (mock.patch("time.time", clock), mock.patch.object(mod, "LLM", cli.DryLLM),
                      mock.patch.object(mod.Engine, "_render", self.render)):
            patch.start()
            self.addCleanup(patch.stop)
        e = mod.Engine(cfg)
        e.mpt = mock.Mock(started_by_us=False, last_used=0.0)
        return e

    @staticmethod
    def render(engine, ch, d, yt, vid, plan, terms, md):
        path = config.channel_dir(ch["id"]) / f"{vid}.mp4"
        path.write_bytes(b"0" * 20_000)
        return path, []

    @staticmethod
    def morning():
        return time.mktime(time.localtime()[:3] + (6, 0, 0, 0, 0, -1)) + DAY

    def test_an_unfinished_video_takes_its_own_channels_next_slot(self):
        cfg, clock = self.four(), Clock(self.morning())
        e = self.engine(cfg, clock)
        cid = cfg["channels"][2]["id"]
        cfg["channels"][2].update(review_before_publish=False, approve_first=0)
        d = db.for_channel(cid)
        plan = dict(cli.SAMPLE_PLAN, format="list", source="strategy")
        d.execute("INSERT INTO videos(created_at,topic,title,status,plan_json,publish_at,description,tags) "
                  "VALUES(?,'t',?,'interrupted',?,?,'','')",
                  (clock.now - H, "half made", json.dumps(plan), iso(clock.now - H)))
        slots = [x for x in planner.plan(cfg, clock.now) if x["state"] == "waiting"]
        own = next(x["at"] for x in slots if x["channel_id"] == cid and x["at"] > clock.now + 900)
        e.youtube_for = lambda c: Tube(config.channel_dir(c))
        self.assertTrue(e.run_job(cid, "produce", {"at": own}), e.status.get(cid))
        rows = d.query("SELECT * FROM videos")
        self.assertEqual([(r["title"], r["status"], r["yt_publish_at"]) for r in rows],
                         [("half made", "uploaded", iso(own))])

    def test_without_a_given_time_the_channels_own_slot_is_used(self):
        cfg, clock = self.four(), Clock(self.morning())
        e = self.engine(cfg, clock)
        for ch in cfg["channels"]:
            want = next(x["at"] for x in planner.plan(cfg, clock.now)
                        if x["channel_id"] == ch["id"] and x["state"] == "waiting")
            self.assertEqual(e._next_slot(ch), want)

    def test_numbers_of_old_videos_are_asked_less_often(self):
        cfg = self.four()
        d, now = db.for_channel(cfg["channels"][0]["id"]), time.time()
        rows = [{"youtube_id": k, "uploaded_at": now - age * DAY, "yt_state": state} for k, age, state in (
            ("new", 1, "public"), ("month", 10, "public"), ("old", 40, "public"), ("waiting", 10, "scheduled"))]

        def asked(hours):
            d.kv_set("asked", {r["youtube_id"]: now - hours * H for r in rows})
            return mod.Engine._to_refresh(d, rows, now)

        self.assertEqual(asked(1), ["new", "waiting"])
        self.assertEqual(asked(13), ["new", "month", "waiting"])
        self.assertEqual(asked(49), ["new", "month", "old", "waiting"])

    def test_one_day_with_three_channels_in_trouble(self):
        cfg, clock = self.four(), Clock(self.morning() - 6 * H)
        cfg["schedule"]["keep_awake"] = False
        for ch in cfg["channels"]:
            ch.update(review_before_publish=False, approve_first=0)
        e = self.engine(cfg, clock)
        login, busy, quota_out, fine = (c["id"] for c in cfg["channels"])
        tubes = {c["id"]: Tube(config.channel_dir(c["id"])) for c in cfg["channels"]}
        tubes[login].fail, tubes[login].error = "login", mod.YouTubeError("no login")
        tubes[quota_out].fail, tubes[quota_out].error = "upload", mod.YouTubeError("quotaExceeded")
        e.youtube_for = tubes.__getitem__
        e.is_connected = lambda cid: cid != login
        made, tried = [], {c: 0 for c in tubes}

        def plan(_engine, ch, d, llm):
            if ch["id"] == busy:
                raise LLMBusy("Gemini daily limit", until=clock.now + 8 * H, limit=True)
            made.append(ch["id"])
            n = len(made)
            return (dict(cli.SAMPLE_PLAN, topic=f"topic {n}", title=f"title {n}", format="list", source="strategy"),
                    {"verdict": "ok", "issues": [], "score": 90})

        with mock.patch.object(mod.Engine, "_plan_checked", plan), mock.patch.multiple(
                mod.Engine, stats=mock.DEFAULT, trends=mock.DEFAULT, analyze=mock.DEFAULT, report=mock.DEFAULT,
                upkeep=mock.DEFAULT, backup=mock.DEFAULT):
            end = clock.now + DAY
            while clock.now < end:
                e.tick(clock.now)
                while e._queue:
                    _prio, _seq, cid, job, payload = e._queue.pop(0)
                    tried[cid] += job == "produce"
                    e.run_job(cid, job, payload)
                clock.now += 300
        self.assertGreaterEqual(len(tubes[fine].uploads), 2)
        self.assertEqual([len(tubes[c].uploads) for c in (login, busy, quota_out)], [0, 0, 0])
        for cid in (login, busy, quota_out):
            self.assertLessEqual(tried[cid], 24, "a failing channel must wait, not retry all day")
            self.assertTrue(db.for_channel(cid).kv_get("problem"))


class UpkeepTest(Home):
    def test_daily_care(self):
        cfg = self.four()
        ch = cfg["channels"][0]
        ch["auto_playlists"] = False
        d, now = db.for_channel(ch["id"]), time.time()
        old = self.home / "old.mp4"
        old.write_bytes(b"x")
        vid = add_video(ch["id"], now - 30 * DAY, file=str(old))
        for age in (200, 150, 1):
            d.execute("INSERT INTO stats(youtube_id,taken_at,views) VALUES(?,?,?)", (vid, now - age * DAY, age))
        yt = mock.Mock()
        yt.video_health.return_value = {vid: {"upload": "rejected", "rejected": "copyright", "age": False,
                                              "blocked": [], "privacy": "public", "publish_at": None}}
        self.assertEqual(len(upkeep.run(cfg, ch, d, yt, mock.Mock(), "en")), 1)
        self.assertEqual(upkeep.run(cfg, ch, d, yt, mock.Mock(), "en"), [])
        self.assertFalse(old.exists())
        self.assertEqual([r["views"] for r in d.query("SELECT views FROM stats")], [1])
        yt.video_health.side_effect = RuntimeError("down")
        with self.assertRaisesRegex(RuntimeError, "down"):
            upkeep.run(cfg, ch, d, yt, mock.Mock(), "en")
        self.assertEqual(upkeep.run(cfg, ch, d, None, mock.Mock(), "en"), [])

    def test_backup_and_drive(self):
        cfg = self.four()
        ch = cfg["channels"][0]
        d = db.for_channel(ch["id"])
        video = self.home / "v.mp4"
        video.write_bytes(b"x" * 100)
        add_video(ch["id"], time.time() - DAY, title="My video", file=str(video))
        d.add_report("daily", "Report", "all good")
        d.add_report("error", "Broke", f"at {Path.home()}/secret key=AIzaSyA1234567890abcdefghijklmnopqrstuv")
        sent = {}
        with mock.patch.object(drive, "connected", return_value=True), \
                mock.patch.object(drive, "upload", side_effect=lambda c, name, body, *a, **k: sent.update({name: body})), \
                mock.patch.object(drive, "upload_file") as files:
            upkeep.backup(cfg, ch, d)
            first = len(sent)
            upkeep.backup(cfg, ch, d)
        self.assertEqual(files.call_count, 1)
        self.assertEqual(len(sent), first)  # reports once; the daily files are replaced, not added
        self.assertIn("videolar.csv", sent)
        self.assertNotIn("AIzaSyA1234567890", "".join(sent.values()))
        self.assertTrue(list(config.BACKUP_DIR.glob(f"{ch['id']}-*.db")))
        d.add_report("daily", "Second", "later")
        with mock.patch.object(drive, "connected", return_value=True), \
                mock.patch.object(drive, "upload", side_effect=drive.DriveError("offline")):
            with self.assertRaises(drive.DriveError):
                upkeep.backup(cfg, ch, d)
        self.assertEqual(int(d.kv_get("drive_report_id")), 2)  # the unsent report is tried again next time


class UpdaterTest(Home):
    def answer(self, status=200, data=None, text=""):
        return mock.Mock(status_code=status, ok=status == 200, text=text, json=lambda: data)

    def test_check(self):
        cfg, sha = config.load(), "a" * 40
        commit = {"sha": sha, "commit": {"message": "2.2: more\n\nbody", "committer": {"date": "2026-12-20T10:00:00Z"}}}
        pages = {f"commits/{cfg['update']['branch']}": self.answer(data=commit),
                 "__init__.py": self.answer(text='__version__ = "99.0.0"'),
                 "CHANGELOG.md": self.answer(text="# Log\n\n## 99.0.0\n- new\n\n## 2.2.0\n- old")}
        get = lambda url, **_kw: next(v for k, v in pages.items() if url.endswith(k))  # noqa: E731
        with mock.patch.object(updater.requests, "get", get), \
                mock.patch.object(config, "VERSION_PATH", self.home / "VERSION"):
            info = updater.check(cfg)
            self.assertEqual((info["version"], info["notes"], info["available"], info["message"]),
                             ("99.0.0", "- new", True, "2.2: more"))
            (self.home / "VERSION").write_text(json.dumps({"sha": sha}))
            self.assertFalse(updater.check(cfg)["available"])
            pages[f"commits/{cfg['update']['branch']}"] = self.answer(404)
            with self.assertRaises(RuntimeError):
                updater.check(cfg)


def git(*args) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True).stdout


OLD_DATA = """
from shortsbot import config, db
cfg = config.load()
cfg["channels"] = [config.new_channel(n, niche=n + " facts") for n in ("One", "Two", "Three", "Four")]
cfg["active_channel"] = cfg["channels"][2]["id"]
cfg["llm"]["providers"] = {"gemini": {"api_key": "test-gemini-key"}}
config.save(cfg)
config.CLIENT_SECRET_PATH.write_text('{"installed": 1}')
for ch in cfg["channels"]:
    (config.channel_dir(ch["id"]) / "token.json").write_text(ch["name"])
    d = db.for_channel(ch["id"])
    d.execute("INSERT INTO videos(created_at,topic,title,status,youtube_id) VALUES(1,'t',?,'uploaded','y1')",
              (ch["name"],))
    d.execute("INSERT INTO stats(youtube_id,taken_at,views) VALUES('y1',?,5)", (__import__("time").time(),))
    d.add_report("daily", "kept report", "body")
    d.kv_set("kept", ch["name"])
"""

NEW_START = """
import json, sys
sys.modules["customtkinter"] = None
import requests
def offline(*a, **k):
    raise requests.ConnectionError("offline")
requests.Session.request = offline
from shortsbot import config, db
from shortsbot.engine import Engine
import shortsbot, shortsbot.ui
cfg = config.load()
e = Engine(cfg)
e.start()
e.stop()
config.save(cfg)
cfg = config.load()
out = {"version": cfg["config_version"], "active": cfg["active_channel"], "key": cfg["llm"]["providers"]["gemini"]["api_key"], "ch": []}
for ch in cfg["channels"]:
    d = db.for_channel(ch["id"])
    out["ch"].append([ch["id"], ch["name"], ch["niche"], (config.channel_dir(ch["id"]) / "token.json").read_text(),
        d.one("SELECT title FROM videos")["title"], d.one("SELECT COUNT(*) n FROM stats")["n"],
        d.one("SELECT COUNT(*) n FROM reports WHERE title='kept report'")["n"], d.kv_get("kept")])
print(json.dumps(out))
"""


class UpdateFrom201Test(unittest.TestCase):
    """The installed 2.0.1 copies this tree over itself with its own helper, then 2.1 starts on the old data."""

    def setUp(self):
        try:
            self.old = git("log", "--format=%H", "-n", "1", "--grep", "^2.0.1:").strip()
        except (OSError, subprocess.CalledProcessError):
            self.old = ""
        if not self.old:
            self.skipTest("the 2.0.1 commit is not available")
        tmp = Path(tempfile.mkdtemp(prefix="sgs_update_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        self.app, self.src, self.home = tmp / "app", tmp / "new", tmp / "home"
        git("archive", "-o", str(tmp / "old.tar"), self.old)
        with tarfile.open(tmp / "old.tar") as tar:
            tar.extractall(self.app, filter="data")
        shutil.copytree(ROOT, self.src, ignore=shutil.ignore_patterns(".git", "__pycache__", ".venv", "tools",
                                                                     "MoneyPrinterTurbo"))
        self.env = {**os.environ, "SHORTSBOT_HOME": str(self.home), "HOME": str(tmp), "PYTHONPATH": "",
                    "HTTPS_PROXY": "http://127.0.0.1:9", "HTTP_PROXY": "http://127.0.0.1:9"}

    def python(self, code: str) -> str:
        done = subprocess.run([sys.executable, "-c", code], cwd=self.app, env=self.env, capture_output=True,
                              text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        return done.stdout

    def test_nothing_is_lost(self):
        self.python(OLD_DATA)
        before = json.loads((self.home / "config.json").read_text(encoding="utf-8"))
        spec = importlib.util.spec_from_file_location("old_helper", self.app / "update_helper.py")
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        helper.copy_tree(self.src, self.app, helper.SKIP_APP)

        out = json.loads(self.python(NEW_START).splitlines()[-1])
        self.assertEqual((out["version"], out["active"], out["key"]),
                         (config.VERSION, before["active_channel"], "test-gemini-key"))
        self.assertEqual([c[:2] for c in out["ch"]], [[c["id"], c["name"]] for c in before["channels"]])
        for _cid, name, niche, token, title, stats, reports, kept in out["ch"]:
            self.assertEqual((niche, token, title, stats, reports, kept),
                             (name + " facts", name, name, 1, 1, name))
        self.assertEqual((self.home / "client_secret.json").read_text(), '{"installed": 1}')
        self.assertTrue((self.home / "backups" / "config-2.0.json").exists())

        gone = [Path(f).name for f in git("ls-tree", "-r", "--name-only", self.old, "shortsbot").split()
                if f.endswith(".py") and not (ROOT / f).exists()]
        self.assertTrue(gone)
        self.assertEqual([n for n in gone if list((self.app / "shortsbot").rglob(n))], [])
        using = [str(p) for p in (self.src / "shortsbot").rglob("*.py") if "customtkinter" in p.read_text("utf-8")]
        self.assertEqual(using, [])
        self.assertNotIn("customtkinter", (self.app / "requirements.txt").read_text())

    @unittest.skipUnless(os.environ.get("DISPLAY"), "needs a screen (xvfb-run)")
    def test_the_window_opens_after_the_update(self):
        self.python(OLD_DATA)
        shutil.copytree(self.src, self.app, dirs_exist_ok=True)
        code = ("import runpy, sys; sys.modules['customtkinter'] = None; "
                "runpy.run_path('app.py', run_name='__main__')")
        with (self.home / "window.err").open("w") as err:
            app = subprocess.Popen([sys.executable, "-c", code], cwd=self.app, env=self.env, stderr=err,
                                   stdout=subprocess.DEVNULL)
            try:
                app.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
            alive = app.poll() is None
            app.kill()
            app.wait()
        self.assertTrue(alive, (self.home / "window.err").read_text()[-2000:])


if __name__ == "__main__":
    unittest.main()
