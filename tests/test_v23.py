"""2.3: topics are not repeated, the format fits the topic, clean titles, update checks, silent channels."""

import copy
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

from shortsbot import brain, config, db, planner, trends, upkeep  # noqa: E402
from shortsbot import engine as mod  # noqa: E402

PLAN = {"topic": "How keyboards sense keys", "angle": "a", "format": "myth_vs_fact", "hook": "Your keyboard is a grid.",
        "script": "Your keyboard is a grid. Every key closes one tiny crossing.", "title": "How Keyboards Sense Keys #Tech",
        "title_b": "Your Keyboard Is a Grid #Shorts", "description": "d", "hashtags": ["#shorts", "#keyboard"],
        "tags": ["keyboard"], "why": "w", "search_terms": ["keyboard typing"], "backup_terms": [], "comment_question": "q?",
        "series": "", "part": 0, "hook_text": "A GRID", "emphasis": [], "sensitive": "none", "hooks": [],
        "visual_style": "stock", "scenes": []}


class FakeLLM:
    def __init__(self, *answers):
        self.answers, self.prompts = list(answers), []

    def json(self, system, prompt, schema, **kw):
        self.prompts.append(prompt)
        return copy.deepcopy(self.answers.pop(0) if len(self.answers) > 1 else self.answers[0])


class Base(unittest.TestCase):
    def setUp(self):
        self.d = db.DB(Path(tempfile.mkdtemp()) / "t.db")
        self.ch = dict(copy.deepcopy(config.CHANNEL_DEFAULTS), id="t", name="Konserve Technology",
                       niche="surprising facts about everyday technology")

    def old(self, *titles, views=None, hours=72):
        up = time.time() - hours * 3600
        for t in titles:
            vid = self.d.execute("INSERT INTO videos(created_at,topic,title,status,uploaded_at,yt_state) "
                                 "VALUES(?,?,?,'uploaded',?,'public')", (up, t, t, up)).lastrowid
            self.d.execute("UPDATE videos SET youtube_id=? WHERE id=?", (f"v{vid}", vid))
            if views is not None:
                self.d.execute("INSERT INTO stats(youtube_id,taken_at,views) VALUES(?,?,?)", (f"v{vid}", time.time(), views))

    def ask(self, topic, source):
        self.d.execute("INSERT INTO topics_queue(topic,source,added_at) VALUES(?,?,?)", (topic, source, time.time()))

    def waiting(self):
        return [r["topic"] for r in self.d.query("SELECT topic FROM topics_queue WHERE used=0 ORDER BY id")]


class TopicTest(Base):
    def test_real_repeats_are_caught(self):
        for new, old in (("Why Virtual RAM Wears Out Your Phone", "Does Virtual RAM Secretly Slow Down Your Phone?"),
                         ("3 Phone Settings to Turn Off Now", "3 Settings You Must Turn Off on Your Phone"),
                         ("Unlock Your Phone's Secret Hardware Test Menu", "Unlock Your Phone's Secret Diagnostic Menu"),
                         ("The Boiling Liquid Inside Your Phone", "The Hidden Liquid Boiling Inside Your Phone")):
            self.assertEqual(trends.repeats({"topic": "", "title": new}, [{"topic": "", "title": old}]), old, new)

    def test_near_ignores_filler_and_niche_words(self):
        old = [{"title": "How NFC Chips Work Without Any Battery Inside"}, {"title": "The Secret Chemistry of Superglue"}]
        self.assertEqual(trends.near({"title": "Unlock NFC Magic"}, old), old[0]["title"])
        self.assertIsNone(trends.near({"title": "What Really Works Inside Your Router"}, old))
        self.assertIsNone(trends.near({"title": "The Secret Chemistry of Ice Melters"}, old, "everyday chemistry"))

    def test_ordinary_words_are_not_a_shared_subject(self):
        for new, old in (("Why You Don't Feel Your Brain", "Why Cats Don't Like Water"),
                         ("Salt Makes Ice Colder", "Coffee Makes You Alert"),
                         ("What Your Liver Does Overnight", "How Sharks Sleep Overnight")):
            self.assertIsNone(trends.near({"title": new}, [{"title": old}]), new)
        self.assertIsNone(trends.repeats({"topic": "", "title": "What Happens to Your Body When You Sleep"},
                                         [{"topic": "", "title": "What Happens to Your Body When You Fast"}]))

    def test_our_first_comment_is_not_a_viewer(self):
        self.old("Glass")
        self.d.execute("UPDATE videos SET first_comment='✓Which one surprised you?'")
        for cid, text in (("a", "Which one surprised you?"), ("b", "Do plastic next")):
            self.d.execute("INSERT INTO comments(comment_id,youtube_id,author,text,likes,fetched_at) VALUES(?,'v1','@x-q1',?,0,?)",
                           (cid, text, time.time()))
        brain.mark_own(self.d)
        self.assertEqual([r["comment_id"] for r in self.d.query("SELECT comment_id FROM comments WHERE category='own'")], ["a"])

    def test_interrupted_owner_idea_is_kept(self):
        self.old("Why Virtual RAM Is Slowing Down Your Phone")
        for source in ("strategy", "owner"):
            self.d.execute("INSERT INTO videos(created_at,topic,title,status,plan_json) VALUES(?,?,?,'interrupted',?)",
                           (time.time(), "Virtual RAM", "Virtual RAM once more",
                            json.dumps(dict(PLAN, topic="Virtual RAM", title="Virtual RAM once more", source=source))))
        kept = mod.Engine._resumable(None, self.d)
        self.assertEqual(json.loads(kept["plan_json"])["source"], "owner")

    def test_repeat_far_back_is_found(self):
        self.old("Virtual RAM is a lie", *[f"Subject{chr(97 + i % 26)}{chr(97 + i // 26)} alone" for i in range(120)])
        self.assertTrue(brain.too_similar({"topic": "Why virtual RAM hurts", "title": ""}, self.d))

    def test_viewer_request_made_before_is_skipped_and_owner_comes_first(self):
        self.old("Why Virtual RAM Is Slowing Down Your Phone")
        self.ask("Virtual RAM explained", "comment")
        self.ask("How e-ink displays work", "comment")
        self.ask("Virtual RAM once more", "you")
        plans = [brain.plan_video(FakeLLM(PLAN), self.ch, self.d, "tr") for _ in range(3)]
        self.assertEqual([p["source"] for p in plans], ["owner", "comment", "strategy"])
        self.assertEqual(self.waiting(), [])

    def test_report_queues_only_new_requests_and_skips_our_own_comments(self):
        self.old("Why Virtual RAM Is Slowing Down Your Phone", views=50)
        for i, (text, cat) in enumerate((("our own question", "own"), ("buy followers", "spam"), ("do e-ink", "suggestion"))):
            self.d.execute("INSERT INTO comments(comment_id,youtube_id,text,likes,fetched_at,category) VALUES(?,?,?,?,?,?)",
                           (f"c{i}", "v1", text, 0, time.time(), cat))
        ai = FakeLLM({"headline": "h", "summary": "s", "wins": [], "problems": [], "audience_voice": "", "actions": [],
                      "strategy": {"focus_themes": [], "avoid_themes": [], "hook_styles": [], "title_formulas": [],
                                   "script_tips": [], "next_experiment": "",
                                   "viewer_requests": ["Virtual RAM truth", "How e-ink works"]}})
        brain.daily_report(ai, self.ch, self.d, None, "tr")
        self.assertEqual(self.waiting(), ["How e-ink works"])
        self.assertIn("do e-ink", ai.prompts[0])
        self.assertNotIn("our own question", ai.prompts[0])
        self.assertNotIn("buy followers", ai.prompts[0])
        self.d.execute("UPDATE topics_queue SET used=1")
        ai = FakeLLM(PLAN)
        brain.plan_video(ai, self.ch, self.d, "tr")
        self.assertNotIn("Virtual RAM truth", ai.prompts[0])


class PlanTest(Base):
    def test_format_is_chosen_by_the_ai_but_not_twice_in_a_row(self):
        self.assertEqual(brain.plan_video(FakeLLM(PLAN), self.ch, self.d, "tr")["format"], "myth_vs_fact")
        self.assertEqual(brain.plan_video(FakeLLM(dict(PLAN, format="How To")), self.ch, self.d, "tr")["format"], "how_to")
        brain.remember_format(self.d, "myth_vs_fact")
        for bad in ("myth_vs_fact", "nonsense", None):
            got = brain.plan_video(FakeLLM(dict(PLAN, format=bad)), self.ch, self.d, "tr")["format"]
            self.assertIn(got, brain.format_choices(self.d))

    def test_titles_carry_no_hashtags(self):
        for raw, want in (("Glass Is Not a Liquid #Shorts #science", "Glass Is Not a Liquid"),
                          ("The #1 Mistake in C# Code", "The #1 Mistake in C# Code"), ("#Glass", "Glass")):
            self.assertEqual(brain.clean_title(raw), want)
        md = brain.finalize_metadata(PLAN)
        self.assertEqual(md["title"], "How Keyboards Sense Keys")
        self.assertIn("#shorts", md["description"])
        self.assertEqual(brain.plan_video(FakeLLM(PLAN), self.ch, self.d, "tr")["title_b"], "Your Keyboard Is a Grid")

    def test_worn_title_words(self):
        self.old("Why Glass Bends", "The Secret Technology of Tape", "Why Ice Cracks", "Secret Tunnels", "Why Rust Spreads",
                 "The Secret Technology of Glue", "A Secret Technology")
        self.assertEqual(brain.worn_title_words(self.ch, self.d), ["secret", "why"])


class EngineTest(Base):
    def checked(self, *plans):
        self.ch.update(fact_check=False, quality_loop=False, originality=False)
        e = mock.Mock(lang="tr")
        with mock.patch.object(brain, "plan_video", side_effect=[{**PLAN, "source": "strategy", **p} for p in plans]) as m:
            plan, _ = mod.Engine._plan_checked(e, self.ch, self.d, None)
        return plan, m.call_args_list

    def test_same_thing_again_is_planned_once_more_only(self):
        self.old("How NFC Chips Work Without Any Battery")
        nfc = {"topic": "NFC stickers", "title": "NFC Stickers Run on Air"}
        plan, calls = self.checked(nfc, {})
        self.assertEqual((plan["topic"], len(calls)), (PLAN["topic"], 2))
        self.assertIn("NFC", calls[1].kwargs["avoid"])
        plan, calls = self.checked(nfc, nfc)
        self.assertEqual((plan["topic"], len(calls), plan["_repeat"]), ("NFC stickers", 2, None))

    def test_a_viewer_request_that_repeats_is_replaced(self):
        self.old("Why Virtual RAM Is Slowing Down Your Phone")
        ram = {"topic": "Virtual RAM", "title": "Virtual RAM Wears Out Your Phone"}
        plan, calls = self.checked(dict(ram, source="comment"), {})
        self.assertEqual(len(calls), 2)
        self.assertEqual(plan["topic"], PLAN["topic"])


class CareTest(Base):
    def test_silent_channel_is_told_once(self):
        self.old(*[f"t{i}" for i in range(8)], views=1)
        self.assertEqual(len(upkeep.no_views(self.ch, self.d, "tr")), 1)
        self.assertEqual(upkeep.no_views(self.ch, self.d, "tr"), [])

    def test_seen_new_or_unmeasured_channels_are_left_alone(self):
        self.old(*[f"t{i}" for i in range(8)], views=30)
        self.assertEqual(upkeep.no_views(self.ch, self.d, "tr"), [])
        self.setUp()
        self.old(*[f"t{i}" for i in range(8)], views=0, hours=5)
        self.assertEqual(upkeep.no_views(self.ch, self.d, "tr"), [])
        self.setUp()
        self.old(*[f"t{i}" for i in range(8)])
        self.assertEqual(upkeep.no_views(self.ch, self.d, "tr"), [])

    def test_biology_is_not_tech(self):
        self.assertFalse(planner.is_tech({"name": "Konserve Biology", "niche": "how the body works", "category_id": "28"}))
        self.assertTrue(planner.is_tech({"name": "Konserve Technology", "niche": "", "category_id": "28"}))


class UpdateWatchTest(unittest.TestCase):
    def app(self, **kw):
        a = mock.Mock(cfg={"update": {"check_on_start": True}}, closed=threading.Event(), hidden=True, update_info=None, **kw)
        a.background = lambda fn, done=None, failed=None: done(fn())
        return a

    def test_checks_again_and_tells_each_version_once(self):
        from shortsbot.ui import tools
        a, info = self.app(), {"available": True, "latest_sha": "1", "version": "9.0"}
        with mock.patch.object(tools.updater, "check", side_effect=[OSError("offline"), info, info, dict(info, latest_sha="2")]):
            for wait, told in ((tools.RETRY, 0), (tools.CHECK_EVERY, 1), (tools.CHECK_EVERY, 1), (tools.CHECK_EVERY, 2)):
                tools.watch_updates(a)
                self.assertEqual((a.root.after.call_args[0][0], a.tray.notify.call_count), (wait, told))
        self.assertEqual(a.update_info["latest_sha"], "2")
        a.closed.set()
        a.root.after.reset_mock()
        tools.watch_updates(a)
        a.root.after.assert_not_called()


if __name__ == "__main__":
    unittest.main()
