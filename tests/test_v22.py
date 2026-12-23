"""2.2: the channel page is filled in by the app, community posts, and the pictures."""

import copy
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("SHORTSBOT_HOME", tempfile.mkdtemp(prefix="sgs_test_"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PIL import Image, ImageChops  # noqa: E402

from shortsbot import community, config, db, profile, profile_art  # noqa: E402
from shortsbot.youtube import PostsClosed, PostUnclear, YouTube, YouTubeError  # noqa: E402

DESCRIPTION = "We explain how everyday technology really works, in short and clear videos for curious people."


class FakeYT:
    def __init__(self, **page):
        self.page = {"id": "UC1", "title": "Tech Unboxed", "description": "Mail me: me@example.com", "keywords": "",
                     "country": "", "language": "", "trailer": "", "made_for_kids": False, "banner": "", **page}
        self.calls, self.posted, self.fail, self.rows = [], [], None, []

    def branding(self):
        return dict(self.page)

    def update_branding(self, **changes):
        self.calls.append(("branding", changes))
        self.page.update(changes)

    def set_made_for_kids(self, value):
        self.page["made_for_kids"] = value

    def set_banner(self, path):
        self.calls.append(("banner", path))
        self.page["banner"] = "https://img/new"

    def set_watermark(self, path):
        self.calls.append(("watermark", path))

    def sections(self):
        return list(self.rows)

    def add_section(self, type, playlist_id=None):  # noqa: A002
        self.rows.append({"type": type, "playlists": [playlist_id] if playlist_id else []})

    def video_health(self, ids):
        return {i: {"privacy": "public", "publish_at": None} for i in ids}

    def post(self, text, image=None):
        if self.fail:
            raise self.fail
        self.posted.append(text)
        return f"post{len(self.posted)}"


class FakeLLM:
    def __init__(self, *answers):
        self.answers, self.count = list(answers), 0

    def ready(self):
        return True

    def json(self, system, prompt, schema, **kw):
        self.count += 1
        return copy.deepcopy(self.answers[0] if len(self.answers) == 1 else self.answers.pop(0))


PAGE = {"description": DESCRIPTION + " Visit http://evil.example.net now", "keywords": ["technology", "how it works"],
        "tagline": "How it works", "why_description": "w", "why_keywords": "w"}


def setup():
    cfg = copy.deepcopy(config.DEFAULTS)
    cfg.setdefault("ui", {})["language"] = "en"
    ch = config.new_channel("Tech Unboxed", niche="technology and gadgets", content_language="en")
    cfg["channels"] = [ch]
    return cfg, ch, db.DB(Path(tempfile.mkdtemp()) / "c.db")


def add_video(d, yt_state="public"):
    d.execute("INSERT INTO videos(created_at,topic,title,status,youtube_id,uploaded_at,yt_state) "
              "VALUES(?,?,?,'uploaded','abcdefghijk',?,?)", (time.time(), "t", "Chips", time.time(), yt_state))


class ProfileTest(unittest.TestCase):
    def test_run_fills_the_page_once_and_keeps_owner_contacts(self):
        cfg, ch, d = setup()
        add_video(d)
        yt, llm = FakeYT(), FakeLLM(PAGE)
        done = profile.run(cfg, ch, d, yt, "en", llm=llm)
        self.assertTrue({"description", "keywords", "banner", "watermark"} <= set(done))
        self.assertIn("me@example.com", yt.page["description"])
        self.assertNotIn("evil.example", yt.page["description"])
        self.assertEqual(yt.page["keywords"], 'technology "how it works"')
        self.assertEqual(yt.page["trailer"], "abcdefghijk")
        self.assertEqual(d.kv_get("profile_backup")["description"], "Mail me: me@example.com")
        self.assertIn("popularUploads", [r["type"] for r in yt.rows])
        calls, rows = len(yt.calls), len(yt.rows)
        self.assertEqual(profile.run(cfg, ch, d, yt, "en", llm=llm), [])
        self.assertEqual((len(yt.calls), len(yt.rows), llm.count), (calls, rows, 1))

    def test_a_change_on_youtube_locks_the_field(self):
        cfg, ch, d = setup()
        yt = FakeYT()
        profile.run(cfg, ch, d, yt, "en", llm=FakeLLM(PAGE))
        yt.page["description"] = "My own words"
        profile.run(cfg, ch, d, yt, "en", llm=FakeLLM(PAGE))
        self.assertIn("description", ch["profile_locked"])
        self.assertEqual(yt.page["description"], "My own words")

    def test_owner_values_are_checked_locked_and_can_be_undone(self):
        cfg, ch, d = setup()
        yt = FakeYT()
        with self.assertRaises(ValueError):
            profile.apply(cfg, ch, d, yt, {"description": "a <b>"})
        with self.assertRaises(ValueError):
            profile.apply(cfg, ch, d, yt, {"country": "Turkey"})
        self.assertEqual(profile.apply(cfg, ch, d, yt, {"country": "tr", "made_for_kids": True}),
                         ["country", "made_for_kids"])
        self.assertTrue(ch["made_for_kids"])
        self.assertIn("country", ch["profile_locked"])
        profile.restore(cfg, ch, d, yt)
        self.assertEqual(yt.page["country"], "")
        self.assertFalse(ch["profile_auto"])
        profile.unlock(ch, "country")
        self.assertNotIn("country", ch["profile_locked"])

    def test_auto_off_changes_nothing(self):
        cfg, ch, d = setup()
        ch["profile_auto"] = False
        yt = FakeYT()
        self.assertEqual(profile.run(cfg, ch, d, yt, "en", llm=FakeLLM(PAGE)), [])
        self.assertEqual(yt.calls, [])
        self.assertTrue(profile.files(ch)["banner"].exists())


class BackupAndRowsTest(unittest.TestCase):
    def test_a_banner_put_on_the_same_day_is_left_alone(self):
        cfg, ch, d = setup()
        yt = FakeYT()
        profile.run(cfg, ch, d, yt, "en", llm=FakeLLM(PAGE))
        yt.page["banner"] = "https://img/owner"
        with mock.patch("shortsbot.profile.time.time", return_value=time.time() + 86400):
            profile.run(cfg, ch, d, yt, "en", llm=FakeLLM(PAGE))
        self.assertIn("banner", ch["profile_locked"])

    def test_refused_steps_are_not_repeated(self):
        class Refused(Exception):
            resp, content = mock.Mock(status=404), b""

        cfg, ch, d = setup()
        add_video(d)
        d.kv_set("pl_map", {"Gone": "PL1"})
        yt = FakeYT()
        add, tried = yt.add_section, []

        def section(type, playlist_id=None):  # noqa: A002
            tried.append(type)
            if playlist_id:
                raise Refused("no")
            add(type)

        yt.add_section, yt.set_watermark = section, mock.Mock(side_effect=Refused("no"))
        with self.assertRaises(Refused):  # reported once
            profile.run(cfg, ch, d, yt, "en", llm=FakeLLM(PAGE))
        profile.run(cfg, ch, d, yt, "en", llm=FakeLLM(PAGE))
        self.assertEqual(tried, ["popularUploads", "singlePlaylist", "recentUploads"])
        self.assertEqual(yt.set_watermark.call_count, 1)

    def test_only_unknown_links_are_removed(self):
        text = profile.clean_description({"niche": "tech"}, DESCRIPTION + " https://example.com/shop or example.com, "
                                         "not spam.com.", "Shop: https://example.com/shop")
        self.assertIn("https://example.com/shop or example.com,", text)
        self.assertNotIn("spam.com", text)

    def test_backup_is_taken_once_and_owner_rows_stay(self):
        cfg, ch, d = setup()
        add_video(d)
        d.kv_set("pl_map", {"Chips": "PL1"})
        yt = FakeYT()
        yt.rows = [{"type": "popularUploads", "playlists": []}]
        profile.apply(cfg, ch, d, yt, {"keywords": "first"})
        profile.apply(cfg, ch, d, yt, {"keywords": "second"})
        self.assertEqual(d.kv_get("profile_backup")["keywords"], "")
        profile.run(cfg, ch, d, yt, "en", llm=FakeLLM(PAGE))
        self.assertEqual([r["type"] for r in yt.rows], ["popularUploads", "singlePlaylist", "recentUploads"])
        self.assertEqual(yt.page["keywords"], "second")


class CommunityTest(unittest.TestCase):
    TEXT = {"text": "Which gadget would you take apart first? www.spam.example.com", "options": ["Phone", "Watch"]}

    def test_first_post_is_a_poll_that_waits_for_the_owner(self):
        cfg, ch, d = setup()
        self.assertEqual(len(community.plan(cfg, ch, d, FakeLLM(self.TEXT), "en")), 1)
        post = community.waiting(d)[0]
        self.assertEqual((post["kind"], post["options"]), ("poll", ["Phone", "Watch"]))
        self.assertNotIn("spam", post["text"])
        self.assertEqual(community.plan(cfg, ch, d, FakeLLM(self.TEXT), "en"), [])  # not its turn yet
        yt = FakeYT()
        self.assertEqual(community.publish_due(cfg, ch, d, yt), [])
        self.assertTrue(community.to_tell(ch, d))
        self.assertFalse(community.to_tell(ch, d))
        self.assertIn("\nPhone\nWatch", community.clipboard(post))
        with self.assertRaises(ValueError):
            community.edit(d, post["id"], "x", ["only one"])

    def one_text_post(self):
        cfg, ch, d = setup()
        d.execute("INSERT INTO posts(kind,text,options,status,created_at,due_at) VALUES('text','Hi','[]','ready',?,?)",
                  (time.time(), time.time() - 1))
        return cfg, ch, d

    def test_publish_once(self):
        cfg, ch, d = self.one_text_post()
        yt = FakeYT()
        self.assertEqual(len(community.publish_due(cfg, ch, d, yt)), 1)
        self.assertEqual(community.publish_due(cfg, ch, d, yt), [])
        self.assertEqual(yt.posted, ["Hi"])

    def test_closed_api_keeps_the_post_for_the_owner(self):
        cfg, ch, d = self.one_text_post()
        yt = FakeYT()
        yt.fail = PostsClosed("403")
        self.assertEqual(community.publish_due(cfg, ch, d, yt), [])
        self.assertTrue(community.needs_owner(ch, d, community.waiting(d)[0]))

    def test_unclear_answer_is_never_sent_again(self):
        cfg, ch, d = self.one_text_post()
        yt = FakeYT()
        yt.fail = PostUnclear("500")
        community.publish_due(cfg, ch, d, yt)
        self.assertEqual(community.waiting(d), [])

    def test_clean_failure_is_tried_again(self):
        cfg, ch, d = self.one_text_post()
        yt = FakeYT()
        yt.fail = YouTubeError("offline")
        with self.assertRaises(YouTubeError):
            community.publish_due(cfg, ch, d, yt)
        yt.fail = None
        self.assertEqual(len(community.publish_due(cfg, ch, d, yt)), 1)

    def test_kinds_vary_nothing_repeats_and_posts_are_spaced(self):
        cfg, ch, d = setup()
        texts = ["Which gadget would you take apart first?", "Batteries dislike the cold more than you think.",
                 "What should the next video explain?", "Keyboards hide a tiny grid under every key.",
                 "Screens or speakers, which matters more to you?"]
        llm = FakeLLM(*[{"text": x, "options": ["Yes", "No"]} for x in texts])
        for _ in range(4):
            community.plan(cfg, ch, d, llm, "en", force=True)
            d.execute("UPDATE posts SET status='done'")
        rows = d.query("SELECT kind, due_at FROM posts ORDER BY id")
        self.assertEqual(len(rows), 4)
        self.assertEqual([r["kind"] for r in rows].count("poll"), 2)
        self.assertTrue(all(b["due_at"] - a["due_at"] >= 86400 - 1 for a, b in zip(rows, rows[1:])))
        same = FakeLLM({"text": texts[0], "options": ["Yes", "No"]})
        self.assertEqual(community.plan(cfg, ch, d, same, "en", force=True), [])

    def test_kids_channels_get_none(self):
        cfg, ch, d = setup()
        ch["made_for_kids"] = True
        self.assertEqual(community.plan(cfg, ch, d, FakeLLM(self.TEXT), "en", force=True), [])


class ApiTest(unittest.TestCase):
    def test_branding_update_keeps_the_other_settings(self):
        yt = YouTube(Path("none"))
        api = mock.MagicMock()
        api.channels().list().execute.return_value = {"items": [{"id": "UC1", "brandingSettings": {"channel": {
            "title": "read only", "description": "old", "country": "TR"}}}]}
        with mock.patch.object(yt, "_yt", return_value=api):
            yt.update_branding(keywords="a b")
        body = api.channels().update.call_args.kwargs["body"]["brandingSettings"]["channel"]
        self.assertEqual(body, {"description": "old", "country": "TR", "keywords": "a b"})

    def test_post_answers(self):
        yt = YouTube(Path("none"))
        yt._cid = "UC1"
        creds = mock.Mock(token="x")
        for code, error in ((403, PostsClosed), (429, PostsClosed), (500, PostUnclear), (401, YouTubeError)):
            answer = mock.Mock(status_code=code, json=mock.Mock(return_value={"error": {"status": "NO"}}))
            with mock.patch.object(yt, "_credentials", return_value=creds), \
                    mock.patch("requests.post", return_value=answer), self.assertRaises(error):
                yt.post("hello")


class ArtTest(unittest.TestCase):
    def test_sizes_subjects_and_safe_area(self):
        for niche, kind in (("gadgets and software", "tech"), ("biology and animals", "biology"),
                            ("chemistry", "chemistry"), ("tarih ve imparatorluklar", "history"),
                            ("science, space, history, animals and the human body", "generic")):
            _cfg, ch, d = setup()
            ch.update(name="Kanal", niche=niche, content_language="tr", youtube_title="")
            self.assertEqual(profile_art.subject(ch), kind)
            paths = profile.draw(ch, d)
            for key, size in (("logo", (800, 800)), ("banner", (2560, 1440)), ("watermark", (150, 150))):
                with Image.open(paths[key]) as img:
                    self.assertEqual(img.size, size)
            self.assertLess(paths["watermark"].stat().st_size, 1024 * 1024)
        long = "Şaşırtıcı İlginç Gerçekler ve Büyük Keşifler Dünyası"
        full = profile_art.banner(ch, long, "Geçmişten hikayeler her gün burada")
        bare = profile_art.background(ch, long).resize(profile_art.BANNER, Image.NEAREST)
        x0, y0, x1, y1 = ImageChops.difference(full, bare).getbbox()
        sx0, sy0, sx1, sy1 = profile_art.SAFE
        self.assertTrue(x0 >= sx0 and y0 >= sy0 and x1 <= sx1 and y1 <= sy1, (x0, y0, x1, y1))


class EngineTest(unittest.TestCase):
    def test_jobs_become_due_for_four_channels(self):
        from shortsbot import engine
        cfg = copy.deepcopy(config.DEFAULTS)
        cfg["channels"] = [config.new_channel(f"c{i}") for i in range(4)]
        e, seen, now = engine.Engine(cfg), set(), time.time()
        with mock.patch.object(engine.Engine, "is_connected", return_value=True), \
                mock.patch.object(e, "submit", side_effect=lambda cid, job, *a: seen.add((cid, job)) or True):
            for step in range(8):
                for ch in cfg["channels"]:
                    e._due_jobs(ch, now + step * 700)
                e._started.clear()
        for job in ("profile", "community"):
            self.assertEqual(len([1 for _c, j in seen if j == job]), 4, job)

    def test_old_config_gets_the_new_keys(self):
        old = config._merge(config.CHANNEL_DEFAULTS, {"id": "a", "name": "Old"})
        self.assertEqual((old["community_auto"], old["profile_auto"]), (True, True))

    def test_config_and_jobs(self):
        ch = config.new_channel("x")
        self.assertEqual((ch["profile_auto"], ch["profile_locked"], ch["community_per_week"]), (True, [], 3))
        from shortsbot import engine, planner
        for job in ("profile", "community"):
            self.assertIn(job, engine.YT_JOBS)
            self.assertIn(job, planner.SPREAD)
            self.assertTrue(callable(getattr(engine.Engine, job)))


if __name__ == "__main__":
    unittest.main()
