"""2.1 production side: AI calls, comments, advice, trends, hooks, voice and video. No network."""

import copy
import datetime as dt
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("SHORTSBOT_HOME", tempfile.mkdtemp(prefix="sgs_test_"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shortsbot import (advisor, analytics, brain, config, db, edit, figures, hooks, llm, tts,  # noqa: E402
                       trends, youtube)
from shortsbot.languages import upload_times  # noqa: E402

H = 3600


def channel_db(name):
    return db.DB(Path(tempfile.mkdtemp()) / f"{name}.db")


def add_video(d, n, hours_ago=72, views=100, pct=None, **extra):
    up = time.time() - hours_ago * H
    cols = {"created_at": up, "topic": f"topic {n}", "title": f"title {n}", "status": "uploaded",
            "youtube_id": f"v{n}", "uploaded_at": up, "yt_state": "public", **extra}
    d.execute(f"INSERT INTO videos({','.join(cols)}) VALUES({','.join('?' * len(cols))})", tuple(cols.values()))
    d.execute("INSERT INTO stats(youtube_id,taken_at,views,likes,comments,avg_view_pct) VALUES(?,?,?,?,?,?)",
              (f"v{n}", time.time(), views, 1, 0, pct))


def channel(**values):
    return dict(copy.deepcopy(config.CHANNEL_DEFAULTS), id="t", name="T", niche="chemistry", **values)


class FakeLLM:
    def __init__(self, answer):
        self.answer, self.prompts = answer, []

    def json(self, system, prompt, schema, **kw):
        self.prompts.append(system + prompt)
        return copy.deepcopy(self.answer)


class ModelTest(unittest.TestCase):
    CFG = {"llm": {"provider": "gemini", "providers": {"gemini": {"api_key": "k", "model": "gemini-9-flash"}}}}

    def tearDown(self):
        llm._resting.clear()

    def test_next_model_then_limit_signal(self):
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
        llm._resting.clear()
        with mock.patch.object(llm, "gemini_models", lambda k: ["gemini-9-flash", "gemini-9-flash-lite", "gemini-8-flash"]), \
                mock.patch.object(llm.LLM, "_gemini_post", staticmethod(post)), mock.patch.object(llm.time, "sleep") as nap:
            m = llm.LLM(self.CFG)
            self.assertEqual(m.json("s", "p", {}, heavy=True), {"a": 1})
            m.json("s", "p", {}, heavy=True)
            m.json("s", "p", {})
            self.assertEqual(calls, ["gemini-9-flash", "gemini-8-flash", "gemini-8-flash", "gemini-9-flash-lite"])
            for x in ("gemini-8-flash", "gemini-9-flash-lite"):
                llm._resting[x] = time.time() + 9999
            with self.assertRaises(llm.LLMBusy) as got:
                m.json("s", "p", {})
            self.assertTrue(got.exception.limit)
            self.assertGreater(got.exception.until, time.time() + 60)
            nap.assert_not_called()

    def test_busy_is_not_a_limit_and_bad_json_is_an_llm_error(self):
        self.assertFalse(llm.LLMBusy("overloaded").limit)
        with self.assertRaises(llm.LLMError):
            llm.parse_json_loose("{broken")


class PlanTest(unittest.TestCase):
    PLAN = {"title": "Why ice floats", "hook": "Ice should sink", "script": "Ice should sink. It does not."}

    def test_ok_review_keeps_the_plan(self):
        fake = FakeLLM({"verdict": "ok", "issues": [], "script": "", "title": "", "hook": "", "score": 90})
        res = brain.review_plan(fake, channel(), self.PLAN)
        self.assertEqual({k: res[k] for k in self.PLAN}, self.PLAN)
        self.assertEqual(len(fake.prompts), 1)

    def test_no_report_advice_from_too_few_videos(self):
        d = channel_db("rep")
        add_video(d, 1)
        fake = FakeLLM(dict({k: [] for k in ("wins", "problems", "actions", "viewer_requests")}, headline="h",
                            summary="s", audience_voice="", category_formula="", monetization="",
                            strategy={"focus_themes": [], "hook_styles": [], "next_experiment": "", "avoid_themes": ["ice"]}))
        res = brain.daily_report(fake, channel(), d, None, "en")
        self.assertEqual(res["strategy"]["avoid_themes"], [])

    def test_repeat_is_found(self):
        d = channel_db("dup")
        add_video(d, 1, 3, topic="The water anomaly", title="Why Ice Floats On Water")
        self.assertTrue(brain.too_similar({"topic": "Water anomaly", "title": "Why ice floats on water"}, d))
        self.assertIsNone(brain.too_similar({"topic": "Rust", "title": "How iron turns red"}, d))


class AdviceTest(unittest.TestCase):
    def test_owner_choices_stay(self):
        cfg = copy.deepcopy(config.load())
        ch = channel(content_language="tr", voice_gender="female", privacy_status="unlisted")
        d = channel_db("auto")
        self.assertTrue(advisor.auto(cfg, ch, d))
        self.assertEqual((ch["content_language"], ch["voice_gender"], ch["privacy_status"]), ("tr", "female", "unlisted"))
        self.assertEqual(advisor.auto(cfg, ch, d), [])
        self.assertEqual(advisor.auto(cfg, channel(auto_settings=False), d), [])

    def test_length_needs_enough_videos(self):
        d = channel_db("len")
        for i in range(figures.MIN_GROUP - 1):
            add_video(d, i, pct=30)
        self.assertEqual(advisor.suggest({}, channel(), d)["video_length"], "medium")
        add_video(d, 99, pct=30)
        self.assertEqual(advisor.suggest({}, channel(), d)["video_length"], "short")

    def test_nothing_is_concluded_from_little_data(self):
        d = channel_db("few")
        for i in range(4):
            add_video(d, i, 72 + i * 24)
        self.assertEqual(brain.best_hours(d), [])
        self.assertTrue(all(not x["enough"] for x in analytics.compare(d, "format")))
        self.assertIsNone(analytics.health(channel_db("none"), channel())["score"])


class CommentTest(unittest.TestCase):
    def test_new_comments_stop_at_the_first_known_one(self):
        items = [{"snippet": {"topLevelComment": {"id": i, "snippet": {"textDisplay": i}}}} for i in ("c3", "c2", "c1")]
        service = mock.Mock()
        service.commentThreads.return_value.list.return_value.execute.return_value = {"items": items}
        yt = youtube.YouTube.__new__(youtube.YouTube)
        with mock.patch.object(youtube.YouTube, "_yt", lambda self: service):
            self.assertEqual([c["comment_id"] for c in yt.new_comments("v", {"c2"})], ["c3"])
            self.assertEqual(len(yt.new_comments("v", [])), 3)
        self.assertEqual(service.commentThreads.return_value.list.call_args.kwargs["order"], "time")


class TrendTest(unittest.TestCase):
    NOW = dt.datetime(2026, 12, 22, tzinfo=dt.timezone.utc)

    def video(self, i, hours, views):
        at = (self.NOW - dt.timedelta(hours=hours)).isoformat().replace("+00:00", "Z")
        return {"youtube_id": i, "title": "acid rain trick", "published_at": at, "seconds": 30, "views": views,
                "likes": 0, "comments": 0, "tags": ""}

    def test_small_channel_beats_big_one(self):
        def make(key, top, usual):
            return {"id": key, "title": key, "videos": [self.video(f"{key}0", 48, top)] +
                    [self.video(f"{key}{i}", 200 + i, usual) for i in range(1, 7)]}
        few = {"id": "f", "title": "New", "videos": [self.video("f0", 48, 900000)]}
        rows = trends.rank([make("b", 900000, 1000000), make("s", 40000, 1000), few],
                           {"niche": "chemistry acid rain", "trend_queries": []}, now=self.NOW)
        self.assertEqual([r["youtube_id"] for r in rows], ["s0"])

    def test_fit_and_repeats(self):
        ch = {"niche": "chemistry acids reactions", "trend_queries": []}
        self.assertGreater(trends.fit("Acids reaction myth", "", ch, set()), trends.fit("Cute cat dancing", "", ch, set()))
        old = [{"topic": "Virtual RAM on phones", "title": "Virtual RAM is a scam"}]
        self.assertTrue(trends.repeats({"topic": "Why your phone's virtual RAM doesn't help", "title": "Stop"}, old))
        self.assertIsNone(trends.repeats({"topic": "How a phone vibrates", "title": "The tiny motor"}, old))

    def test_hooks(self):
        good = "Your body makes 25 million new cells every second"
        self.assertEqual(hooks.best(["This is an amazing video about cells", good])[0], good)
        self.assertEqual(hooks.swap("Old start. Second one.", "New start"), "New start. Second one.")

    def test_publish_hours_stay_apart(self):
        for n in range(1, 7):
            got = upload_times("TR", n, [19, 20, 3])
            m = [int(x[:2]) * 60 + int(x[3:]) for x in got]
            self.assertEqual(len(got), n)
            self.assertTrue(n == 1 or min((b - a) % 1440 for a, b in zip(m, m[1:] + m[:1])) >= 120)


class VoiceTest(unittest.TestCase):
    def test_letter_times_become_captions(self):
        text = "Your phone is wet. Now what happens inside it today?"
        n = len(text)
        cues = edit.parse_srt(tts.to_srt({
            "characters": list(text), "character_start_times_seconds": [i * .1 for i in range(n)],
            "character_end_times_seconds": [(i + 1) * .1 for i in range(n)]}))
        self.assertEqual([c["text"] for c in cues], ["Your phone is wet.", "Now what happens inside it", "today?"])

    def test_free_voice_when_the_paid_one_fails(self):
        engine = mock.Mock()
        engine.narration.return_value = (Path("a.mp3"), "srt")
        cfg, ch = {"media": {"elevenlabs_api_key": "k"}}, {"voice_engine": "elevenlabs", "eleven_voice": "v"}
        with mock.patch.object(tts, "speak", side_effect=RuntimeError("no credit")), \
                mock.patch.object(tts.errors, "record"):
            self.assertEqual(tts.narration(cfg, engine, ch, "x", Path(tempfile.gettempdir())), (Path("a.mp3"), "srt"))

    def test_another_voice_when_one_is_refused(self):
        ch, used = {"content_language": "en", "voice_gender": "male"}, []

        def speak(c, ok_after):
            used.append(c["voice_name"])
            if len(used) <= ok_after:
                raise RuntimeError("Rendering failed at audio: failed to synthesize audio")
            return "ok"
        self.assertEqual(tts.with_voice(ch, lambda c: speak(c, 2), wait=0), "ok")
        self.assertNotEqual(used[1], used[2])
        with self.assertRaises(tts.VoiceBusy):
            tts.with_voice(ch, lambda c: speak(c, 99), wait=0)


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
class VideoTest(unittest.TestCase):
    def test_logo_and_end_card(self):
        ffmpeg, work = shutil.which("ffmpeg"), Path(tempfile.mkdtemp())
        logo = work / "logo.png"
        video = work / "in.mp4"
        for args in (["-f", "lavfi", "-i", "color=red:s=200x200", "-frames:v", "1", str(logo)],
                     ["-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=5", "-f", "lavfi", "-i",
                      "sine=d=5", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "-shortest", str(video)]):
            subprocess.run([ffmpeg, "-loglevel", "error", "-y", *args], check=True, timeout=120)
        before = video.read_bytes()
        with mock.patch.object(edit, "logo_path", lambda *a: logo):
            self.assertTrue(edit.brand({}, channel(watermark=True, outro=True), video, "Lab"))
        self.assertNotEqual(video.read_bytes(), before)
        self.assertAlmostEqual(edit.duration(ffmpeg, video), 5, delta=1)

    def test_logo_url_must_be_https(self):
        self.assertIsNone(edit.logo_path(channel(), "file:///etc/passwd"))


if __name__ == "__main__":
    unittest.main()
