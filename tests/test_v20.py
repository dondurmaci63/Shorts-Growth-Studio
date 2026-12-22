"""2.0: statistics that agree with each other, trend ranking, hooks, repeated topics, looks, settings move."""

import copy
import datetime as dt
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

os.environ.setdefault("SHORTSBOT_HOME", tempfile.mkdtemp(prefix="sgs_test_"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shortsbot import (analytics, brain, config, db, figures, hooks, i18n, quota, trends, visuals)  # noqa: E402
from shortsbot.engine import Engine  # noqa: E402

H = 3600


def channel_db(name):
    return db.DB(Path(tempfile.mkdtemp()) / f"{name}.db")


def add_video(d, n, hours_ago, views, pct=None, hour_stats=(1, 24, 48, 72), **extra):
    now = time.time()
    up = now - hours_ago * H
    cols = {"created_at": up, "topic": f"topic {n}", "title": f"title {n}", "status": "uploaded", "youtube_id": f"v{n}",
            "uploaded_at": up, "yt_state": "public", **extra}
    d.execute(f"INSERT INTO videos({','.join(cols)}) VALUES({','.join('?' * len(cols))})", tuple(cols.values()))
    for h in [x for x in hour_stats if x < hours_ago] + [hours_ago]:
        d.execute("INSERT INTO stats(youtube_id,taken_at,views,likes,comments,avg_view_pct) VALUES(?,?,?,?,?,?)",
                  (f"v{n}", up + h * H, round(views * min(1, h / 48)), 1, 0, pct))


class FiguresTest(unittest.TestCase):
    def test_period_never_larger_than_total(self):
        d = channel_db("a")
        for i in range(10):
            add_video(d, i, 20 + i * 15, 155)
        d.kv_set("channel", {"views": 854, "subscribers": 3})  # YouTube's channel counter lags behind
        o = figures.overview(d, 7)
        self.assertGreaterEqual(o["total"], o["period"])
        self.assertGreater(o["total"], 854)
        self.assertAlmostEqual(o["period"], sum(x["views"] for x in o["daily"]), delta=5)

    def test_gain_is_booked_on_the_right_days(self):
        d = channel_db("b")
        # one measurement only, four days after publishing: the views are spread, not all booked today
        add_video(d, 1, 96, 400, hour_stats=())
        days = figures.daily(d, 7)
        self.assertLess(days[-1]["views"], 200)
        self.assertAlmostEqual(sum(x["views"] for x in days), 400, delta=4)

    def test_official_days_replace_estimates(self):
        d = channel_db("c")
        add_video(d, 1, 200, 400)
        old = (dt.date.today() - dt.timedelta(days=5)).isoformat()
        d.kv_set("daily_official", {old: 77, dt.date.today().isoformat(): 1})
        by = {x["day"]: x for x in figures.daily(d, 7)}
        self.assertEqual((by[old]["views"], by[old]["estimated"]), (77, False))
        self.assertTrue(by[dt.date.today().isoformat()]["estimated"])  # not final yet: ours stays

    def test_missing_watch_data_is_not_zero(self):
        d = channel_db("d")
        add_video(d, 1, 60, 300, pct=80)
        add_video(d, 2, 60, 300, pct=0)
        add_video(d, 3, 60, 300, pct=None)
        w = figures.watched(brain.performance_table(d, 30))
        self.assertEqual((w["pct"], w["videos"], w["of"], w["enough"]), (80, 1, 3, False))

    def test_no_score_without_data(self):
        self.assertIsNone(analytics.health(channel_db("e"), dict(config.CHANNEL_DEFAULTS))["score"])

    def test_advice_needs_enough_videos(self):
        d = channel_db("f")
        for i in range(4):
            add_video(d, i, 72 + i * 24, 100)
        self.assertEqual(brain.best_hours(d), [])
        self.assertTrue(all(not x["enough"] for x in analytics.compare(d, "format")) or
                        analytics.compare(d, "format")[0]["videos"] >= 5)

    def test_numbers(self):
        self.assertEqual(i18n.num(1552, "tr", short=True), "1.552")
        self.assertEqual(i18n.num(12345, "tr", short=True), "12,3 bin")

    def test_retention_text(self):
        curve = [(i / 100, 1 - (0.5 if i > 30 else 0) - i / 1000) for i in range(1, 101)]
        r = figures.explain_retention(curve, 20)
        self.assertTrue(5 <= r["drop_at"] <= 7, r)


class TrendTest(unittest.TestCase):
    NOW = dt.datetime(2026, 12, 22, tzinfo=dt.timezone.utc)

    def video(self, i, hours, views, title="phone battery trick"):
        at = (self.NOW - dt.timedelta(hours=hours)).isoformat().replace("+00:00", "Z")
        return {"youtube_id": i, "title": title, "published_at": at, "seconds": 30, "views": views, "likes": 0,
                "comments": 0, "tags": ""}

    def test_small_channel_beats_big_one(self):
        small = {"id": "s", "title": "Small", "videos": [self.video("s0", 48, 40000)] +
                 [self.video(f"s{i}", 200 + i, 1000) for i in range(1, 7)]}
        big = {"id": "b", "title": "Big", "videos": [self.video("b0", 48, 900000)] +
               [self.video(f"b{i}", 200 + i, 1000000) for i in range(1, 7)]}
        few = {"id": "f", "title": "New", "videos": [self.video("f0", 48, 900000)]}
        rows = trends.rank([big, small, few], {"niche": "phone technology battery", "trend_queries": []}, now=self.NOW)
        self.assertEqual([r["youtube_id"] for r in rows], ["s0"])
        self.assertGreater(rows[0]["multiple"], 10)

    def test_off_niche_ranks_lower(self):
        ch = {"niche": "phone technology battery", "trend_queries": []}
        self.assertGreater(trends.fit("Phone battery myth", "", ch, set()), trends.fit("Cute cat dancing", "", ch, set()))

    def test_repeated_subject(self):
        old = [{"topic": "Virtual RAM on phones", "title": "Virtual RAM is a scam"}]
        self.assertTrue(trends.repeats({"topic": "Why your phone's virtual RAM doesn't help", "title": "Stop using it"}, old))
        self.assertIsNone(trends.repeats({"topic": "How a phone vibrates", "title": "The tiny motor in your phone"}, old))

    def test_searches_have_their_own_allowance(self):
        before = quota.used()
        quota.spend(searches=1)
        after = quota.used()
        self.assertEqual(after["units"], before["units"])
        self.assertEqual(after["searches"], before["searches"] + 1)


class HookTest(unittest.TestCase):
    def test_best(self):
        good = "Your phone loses 20% battery before you wake up"
        pick, points = hooks.best(["This is an amazing video about phones", good, "Phones are cool"])
        self.assertEqual(pick, good)
        self.assertGreater(points, hooks.score("This is an amazing video about phones"))

    def test_swap(self):
        self.assertEqual(hooks.swap("Old start. Second one. End.", "New start"), "New start. Second one. End.")
        self.assertEqual(hooks.swap("Only one", "New"), "Only one")


class LookTest(unittest.TestCase):
    def test_guess_follows_the_topic(self):
        every = list(visuals.STYLES)
        self.assertEqual(visuals.guess("what happens inside a battery when it overheats", every), "pixel")
        self.assertEqual(visuals.guess("the forgotten story of how the mouse was invented in 1964", every), "paper")

    def test_owner_choice_wins(self):
        plan = {"visual_style": "pixel", "topic": "x"}
        self.assertEqual(visuals.settle({"visual_style": "paper"}, plan), "paper")
        self.assertIn(visuals.settle({"visual_style": "auto", "visual_styles": ["vector"]}, {"visual_style": "pixel"}), ["vector"])


class MoveTest(unittest.TestCase):
    def test_settings_move_to_local_time(self):
        os.environ["TZ"] = "Europe/Istanbul"
        time.tzset()
        try:
            ch = dict(copy.deepcopy(config.CHANNEL_DEFAULTS), id="mv", timezone="America/New_York", upload_times=["12:00"],
                      platforms=["tiktok"], longform=True, niche="kept")
            cfg = {"channels": [ch], "config_version": 15, "platforms": {"tiktok": {"client_key": "x"}}}
            config._migrate_20(cfg)
            self.assertIn(ch["upload_times"], (["19:00"], ["20:00"]))
            self.assertEqual((ch["timezone"], ch["niche"]), ("", "kept"))
            self.assertNotIn("platforms", ch)
            self.assertNotIn("longform", ch)
            self.assertNotIn("platforms", cfg)
            again = copy.deepcopy(ch)
            config._migrate_20(cfg)
            self.assertEqual(ch, again)
        finally:
            os.environ.pop("TZ")
            time.tzset()

    def test_stat_rows_keep_known_watch_data(self):
        d = channel_db("g")
        d.execute("INSERT INTO stats VALUES('x',?,10,1,0,12.0,60.0,1)", (time.time() - 7200,))
        rows = Engine._stat_rows(d, {"x": {"views": 12, "likes": 1, "comments": 0}}, {"x": {"avg_view_pct": 0.0}}, time.time())
        self.assertEqual(rows[0][6], 60.0)
        self.assertEqual(Engine._stat_rows(d, {"x": {"views": 10, "likes": 1, "comments": 0}}, {}, time.time()), [])


class VoiceTest(unittest.TestCase):
    def test_letter_times_become_captions(self):
        from shortsbot import edit, tts
        text = "Your phone is wet. Now what happens inside it today?"
        n = len(text)
        srt = tts.to_srt({"characters": list(text), "character_start_times_seconds": [i * .1 for i in range(n)],
                          "character_end_times_seconds": [(i + 1) * .1 for i in range(n)]})
        cues = edit.parse_srt(srt)
        self.assertEqual([c["text"] for c in cues], ["Your phone is wet.", "Now what happens inside it", "today?"])
        self.assertAlmostEqual(cues[1]["start"], 1.9, places=2)
        self.assertAlmostEqual(cues[-1]["end"], n * .1, places=2)

    def test_free_voice_when_the_paid_one_fails(self):
        from unittest import mock
        from pathlib import Path
        from shortsbot import tts
        engine = mock.Mock()
        engine.narration.return_value = (Path("a.mp3"), "srt")
        cfg, ch = {"media": {"elevenlabs_api_key": "k"}}, {"voice_engine": "elevenlabs", "eleven_voice": "v"}
        with mock.patch.object(tts, "speak", side_effect=RuntimeError("no credit")), \
                mock.patch.object(tts.errors, "record"):
            self.assertEqual(tts.narration(cfg, engine, ch, "x", Path("/tmp")), (Path("a.mp3"), "srt"))


    def test_another_voice_when_one_is_refused(self):
        from shortsbot import tts
        ch, used = {"content_language": "en", "voice_gender": "male"}, []

        def speak(c, ok_after):
            used.append(c["voice_name"])
            if len(used) <= ok_after:
                raise RuntimeError("Rendering failed at audio: failed to synthesize audio")
            return "ok"
        self.assertEqual(tts.with_voice(ch, lambda c: speak(c, 2), wait=0), "ok")
        self.assertEqual(used[0], used[1])
        self.assertNotEqual(used[1], used[2])
        with self.assertRaises(tts.VoiceBusy):
            tts.with_voice(ch, lambda c: speak(c, 99), wait=0)
        with self.assertRaisesRegex(RuntimeError, "disk"):
            tts.with_voice(ch, lambda c: (_ for _ in ()).throw(RuntimeError("disk full")), wait=0)


class SpacingTest(unittest.TestCase):
    """2.0.1: never several videos in a row."""

    def test_free_moment(self):
        from shortsbot.engine import LIVE_GAP, free_moment
        self.assertEqual(free_moment(1000.0, []), 1000.0)
        self.assertEqual(free_moment(1000.0, [900.0]), 900 + LIVE_GAP)
        got = free_moment(1000.0, [900.0, 900 + LIVE_GAP + 60, 10 ** 6])
        self.assertTrue(all(abs(got - t) >= LIVE_GAP for t in (900, 900 + LIVE_GAP + 60, 10 ** 6)))

    def _engine(self):
        cfg = copy.deepcopy(config.load())
        ch = cfg["channels"][0]
        ch.update(id="gap" + str(time.time_ns())[-9:], autopilot=True, upload_times=["09:00", "12:00", "15:00", "18:00", "21:00"])
        cfg["schedule"].update(pause_on_battery=False, paused=False)
        return Engine(cfg, dry_run=True), ch

    def test_one_job_at_a_time_and_a_rest(self):
        from unittest import mock
        from shortsbot import engine as mod
        e, ch = self._engine()
        made = []
        real = Engine.submit

        def submit(self, cid, name, priority=None):
            if name.startswith("produce"):
                made.append(name)
            return real(self, cid, name, priority)
        with mock.patch.object(mod, "is_connected", lambda *_: True), mock.patch.object(Engine, "submit", submit):
            now = dt.datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
            for _ in range(5):
                e._tick(ch, now)
            self.assertEqual(len(made), 1)
            e._queued.clear()  # the first one is finished
            e._tick(ch, now + dt.timedelta(minutes=1))
            self.assertEqual(len(made), 1)  # the PC rests
            db.for_channel(ch["id"]).kv_set("auto_produce_at", time.time() - 3 * H)
            e._tick(ch, now + dt.timedelta(minutes=2))
            self.assertEqual(len(made), 2)

    def test_uploads_are_spread(self):
        from pathlib import Path as P
        e, ch = self._engine()
        d = db.for_channel(ch["id"])
        for i in range(3):
            vid = d.execute("INSERT INTO videos(created_at,topic,title,status) VALUES(?,?,?,'ready')",
                            (time.time(), f"t{i}", f"t{i}")).lastrowid
            e._upload(ch, d, e._yt(ch), vid, P("x.mp4"), {"title": f"t{i}", "description": "", "tags": []})
        rows = d.query("SELECT yt_state, yt_publish_at FROM videos ORDER BY id")
        self.assertEqual([r["yt_state"] for r in rows], ["public", "scheduled", "scheduled"])
        self.assertLess(rows[1]["yt_publish_at"], rows[2]["yt_publish_at"])

    def test_unfinished_copy_is_found(self):
        d = channel_db("dup")
        add_video(d, 1, 3, 100, topic="Diagnostic menu", title="Unlock Your Phone's Secret Diagnostic Menu")
        plan = {"topic": "The diagnostic menu", "title": "Unlock Your Phone's Secret Diagnostic Menu 🤯"}
        self.assertTrue(brain.too_similar(plan, d, skip=99, made_only=True))
        self.assertIsNone(brain.too_similar({"topic": "Foldable hinge", "title": "How a hinge survives"}, d, made_only=True))

    def test_five_times(self):
        from shortsbot.languages import upload_times
        for region in ("US", "TR", "JP"):
            for n in range(1, 7):
                for worked in ([], [3], [19, 20, 3]):
                    got = upload_times(region, n, worked)
                    self.assertEqual(len(got), n, (region, n, worked, got))
                    m = [int(x[:2]) * 60 + int(x[3:]) for x in got]
                    gaps = [(b - a) % 1440 for a, b in zip(m, m[1:] + m[:1])] if n > 1 else [999]
                    self.assertGreaterEqual(min(gaps), 120)


class FixesTest(unittest.TestCase):
    def test_themes_with_two_subjects(self):
        rows = [{"channel_id": c, "title": t, "score": 5} for c, t in (
            ("a", "Foldable display test"), ("b", "Foldable display broke"), ("a", "Quantum battery"), ("b", "Quantum battery now"))]
        self.assertEqual({x["theme"] for x in trends.themes(rows)}, {"foldable display", "quantum battery"})

    def test_every_scene_can_be_drawn(self):
        from shortsbot import motion, pixel
        p = motion.Painter("vector")
        for view in motion.VIEWS:
            for event in pixel.EVENTS:
                s = dict(motion.clean_scenes(["A phone"], [], "phone")[0], view=view, event=event, value="20", label="A", label2="B")
                motion.Shot(s, 2, 1, "vector", p).frame(.6, False)

    def test_only_audible_things_get_a_sound(self):
        scenes = [{"event": e} for e in ("idle", "tap", "flow", "drop", "grow", "drop")]
        got = visuals.scene_sounds("vector", scenes, [0, 3, 6, 9, 12, 15], 20)
        self.assertEqual([Path(x["file"]).stem for x in got], ["tap", "hit"])

    def test_gemini_moves_to_the_next_model(self):
        from unittest import mock
        from shortsbot import llm
        calls = []

        class R:
            def __init__(self, code, text="", data=None):
                self.status_code, self.text, self._d = code, text, data

            def json(self):
                return self._d
        good = {"candidates": [{"content": {"parts": [{"text": "{\"a\": 1}"}]}}]}

        def post(model, key, body):
            calls.append(model)
            return R(429, "GenerateRequestsPerDayPerProjectPerModel-FreeTier") if model == "gemini-9-flash" else R(200, "", good)
        cfg = {"llm": {"provider": "gemini", "providers": {"gemini": {"api_key": "k", "model": "gemini-9-flash"}}}}
        llm._resting.clear()
        with mock.patch.object(llm, "gemini_models", lambda k: ["gemini-9-flash", "gemini-9-flash-lite", "gemini-8-flash"]), \
                mock.patch.object(llm.LLM, "_gemini_post", staticmethod(post)), mock.patch.object(llm.time, "sleep") as nap:
            m = llm.LLM(cfg)
            self.assertEqual(m.json("s", "p", {}, heavy=True), {"a": 1})
            m.json("s", "p", {}, heavy=True)
            m.json("s", "p", {})
            self.assertEqual(calls, ["gemini-9-flash", "gemini-8-flash", "gemini-8-flash", "gemini-9-flash-lite"])
            for x in ("gemini-8-flash", "gemini-9-flash-lite"):
                llm._resting[x] = time.time() + 9999
            with self.assertRaises(llm.LLMBusy) as got:
                m.json("s", "p", {})
            self.assertGreater(got.exception.until, time.time() + 60)
            nap.assert_not_called()
        llm._resting.clear()

    def test_automatic_settings_leave_the_owners_choices(self):
        from shortsbot import advisor
        cfg = copy.deepcopy(config.load())
        ch = cfg["channels"][0]
        ch.update(content_language="tr", voice_gender="female", privacy_status="unlisted", upload_times=["10:00", "18:00"])
        advisor.auto(cfg, ch, channel_db("auto"))
        self.assertEqual((ch["content_language"], ch["voice_gender"], ch["privacy_status"], len(ch["upload_times"])),
                         ("tr", "female", "unlisted", 2))

if __name__ == "__main__":
    unittest.main()
