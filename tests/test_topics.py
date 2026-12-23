"""2.2.1: a new channel gets its topic, pictures and share of the day by itself."""

import copy
import datetime as dt
import os
import sys
import tempfile
import time
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

os.environ.setdefault("SHORTSBOT_HOME", tempfile.mkdtemp(prefix="sgs_test_"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shortsbot import (config, db, engine, i18n, languages, planner, policy, profile, profile_art,  # noqa: E402
                       quota, todo, topic_art, topics)
from shortsbot.ui import settings, window  # noqa: E402


def four():
    return [config.new_channel("Konserve " + n) for n in ("Technology", "Biology", "Chemistry", "History")]


class TopicTest(unittest.TestCase):
    def test_new_channels_get_the_free_topics_in_order(self):
        channels, got = four(), []
        for _ in range(10):
            ch = config.new_channel(topics.suggested_name(channels))
            got.append(topics.assign(ch, channels))
            channels.append(ch)
        self.assertEqual(got, list(topics.TOPICS)[4:])
        self.assertEqual(channels[4]["name"], "Konserve Space")
        self.assertIn("planets", channels[4]["niche"])
        self.assertEqual(topics.assign(config.new_channel("Konserve 15"), channels), "tech")  # all taken: start again

    def test_a_name_without_or_with_a_topic(self):
        channels = four()
        neutral = config.new_channel("Konserve Daily")
        self.assertEqual(topics.assign(neutral, channels), "space")
        self.assertEqual(topics.of(neutral), "space")
        self.assertEqual(topics.assign(config.new_channel("Konserve Okyanus"), channels), "ocean")
        self.assertEqual(topics.suggested_name([]), "Konserve Technology")

    def test_every_topic_is_complete_safe_and_english(self):
        looks = set()
        for key, (name, niche, queries, _cat) in topics.TOPICS.items():
            self.assertEqual(profile_art.subject({"niche": niche}), key)
            self.assertEqual(profile_art.subject({"name": "Konserve " + name}), key)
            self.assertEqual(policy.sensitive_kind(niche, *queries), "", key)
            self.assertFalse(languages.looks_turkish(" ".join([niche, *queries])))
            tagline = i18n.t("tag_" + key, "en")
            self.assertTrue(profile_art.drawable(tagline) and not tagline.startswith("tag_"), key)
            ch = config.new_channel("x", niche=niche)
            looks.add(profile_art.logo(ch).tobytes())
            looks.add(profile_art.logo(ch, n=1).tobytes())
        self.assertEqual(len(looks), 2 * len(topics.TOPICS))
        self.assertEqual(set(topic_art.LOOKS), set(topic_art.ICONS))

    def test_the_youtube_name_wins_before_the_first_video(self):
        cfg = copy.deepcopy(config.DEFAULTS)
        for title, name, own, video, expected in (
                ("Konserve Ocean", "Konserve Space", "", False, "ocean"),
                ("Konserve Daily", "Konserve Space", "", False, "space"),
                ("Konserve Ocean", "Konserve Space", "my own space topic", False, None),
                ("Konserve Ocean", "Konserve Space", "", True, "space")):
            ch = config.new_channel(name)
            topics.assign(ch, [])
            if own:
                ch["niche"] = own
            cfg["channels"], d = [ch], db.for_channel(ch["id"])
            if video:
                d.execute("INSERT INTO videos(created_at,topic,status) VALUES (?,'t','uploaded')", (time.time(),))
            e = engine.Engine(cfg)
            yt = mock.Mock(connect=mock.Mock(return_value={"title": title}))
            with mock.patch.object(e, "_yt", return_value=yt), mock.patch.object(config, "save"):
                e.connect(ch)
            self.assertEqual(ch["niche"], topics.TOPICS[expected][1] if expected else own)

    def test_add_channel_and_changing_the_topic(self):
        app = mock.Mock(cfg={"channels": four()})
        app.ask_text.side_effect = lambda _text, initial="": initial
        window.App.add_channel(app)
        new = app.cfg["channels"][-1]
        self.assertEqual((len(app.cfg["channels"]), new["name"]), (5, "Konserve Space"))
        self.assertIn("Space", app.say.call_args[0][0])
        form = {"name": new["name"], "topic": "how whales and other ocean creatures live", "language": "en", "region": "US"}
        settings.apply_channel(new, mock.Mock(get={k: (lambda v=v: v) for k, v in form.items()}))
        self.assertEqual(new["trend_queries"], topics.TOPICS["ocean"][2])
        form["topic"] = "wooden toys"
        settings.apply_channel(new, mock.Mock(get={k: (lambda v=v: v) for k, v in form.items()}))
        self.assertEqual(new["trend_queries"], [])
        app.ask_text.side_effect = lambda *_a: ""
        window.App.add_channel(app)
        self.assertEqual(len(app.cfg["channels"]), 5)

    def test_old_channels_are_named_after_the_brand(self):
        def named(name, title="", niche="x"):
            return {**config.new_channel(name, niche=niche), "youtube_title": title}
        channels = [named("Tech", "Konserve Technology"), named("Biyoloji", "Konserve Biyoloji"),
                    named("Chem Lab", niche="chemistry"), named("Konserve Tarih", "Tarih Dünyası"),
                    named("My Cat"), named("Konserve Bio Lab", "Konserve Bio Lab"), named("Space A", "Space A"),
                    named("Space B", "Space B")]
        cfg = {**copy.deepcopy(config.DEFAULTS), "channels": channels}
        config._migrate(cfg, 22)
        self.assertEqual([c["name"] for c in channels],
                         ["Konserve Technology", "Konserve Biology", "Konserve Chemistry", "Konserve History", "My Cat",
                          "Konserve Bio Lab", "Konserve Space", "Space B"])
        self.assertEqual([topics.shown_name(c) for c in channels], [c["name"] for c in channels])
        self.assertFalse(languages.looks_turkish("Konserve Biology"))
        self.assertEqual(topics.shown_name(channels[1], "Konserve Life"), "Konserve Life")  # renamed on YouTube later
        self.assertEqual(topics.shown_name({**channels[1], "content_language": "tr"}), "Konserve Biyoloji")

    def test_banner_and_hallet_use_the_new_name(self):
        ch = {**config.new_channel("Konserve Biology", niche="biology"), "youtube_title": "Biyoloji Dünyası"}
        d = db.for_channel(ch["id"])
        d.kv_set("profile", {"id": "UCb", "title": "Biyoloji Dünyası"})
        with mock.patch.object(profile_art, "save") as save:
            profile.draw(ch, d)
        self.assertEqual(save.call_args.args[1], "Konserve Biology")
        jobs = {j["kind"]: j for j in todo.items({"channels": [ch]})}
        self.assertEqual((jobs["name"]["text"], jobs["name"]["title"]), ("Konserve Biology", "Biyoloji Dünyası"))
        d.kv_set("profile", {"id": "UCb", "title": "Konserve Biology"})
        self.assertNotIn("name", {j["kind"] for j in todo.items({"channels": [ch]})})


class ShareTest(unittest.TestCase):
    def tomorrow(self, n, limits=0):
        cfg = copy.deepcopy(config.DEFAULTS)
        cfg["channels"] = [config.new_channel(f"Channel {i}") for i in range(n)]
        for ch in cfg["channels"]:
            (config.channel_dir(ch["id"]) / "token.json").write_text("{}", encoding="utf-8")
        day = dt.date.today() + dt.timedelta(days=1)
        now = dt.datetime.combine(dt.date.today(), dt.time(0, 5)).timestamp()
        with mock.patch.object(quota, "llm_limits_yesterday", return_value=limits):
            got = Counter(p["channel_id"] for p in planner.plan(cfg, now) if dt.date.fromtimestamp(p["at"]) == day)
        return [got[ch["id"]] for ch in cfg["channels"]]

    def test_the_day_is_shared_evenly_in_any_time_zone(self):
        old = os.environ.get("TZ")
        try:
            for tz in ("Europe/Istanbul", "UTC", "America/New_York"):
                os.environ["TZ"] = tz
                time.tzset()
                self.assertEqual(self.tomorrow(5), [3] * 5, tz)
                self.assertEqual(self.tomorrow(8), [3] * 8, tz)
                self.assertEqual(self.tomorrow(10), [3] * 4 + [2] * 6, tz)
                self.assertEqual(self.tomorrow(5, limits=3), [3, 3, 3, 3, 2], tz)
        finally:
            os.environ.pop("TZ") if old is None else os.environ.update(TZ=old)
            time.tzset()


if __name__ == "__main__":
    unittest.main()
