"""Fast offline unit tests (no keys, no network):  python -m unittest discover -s tests"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SHORTSBOT_HOME", tempfile.mkdtemp(prefix="sgs_test_"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shortsbot import actions, comments, config, longform, news, originality, policy, schema  # noqa: E402


class SchemaTest(unittest.TestCase):
    def test_defaults_are_valid(self):
        self.assertEqual(schema.check(config.load()), [])

    def test_bad_values(self):
        ch = dict(config.CHANNEL_DEFAULTS, upload_times=["25:61"], tone="angry", brand_color="red",
                  timezone="Mars/Base", approve_first=-3)
        errs = schema.check_channel(ch)
        self.assertGreaterEqual(len(errs), 4, errs)


class PolicyTest(unittest.TestCase):
    def test_sensitive(self):
        self.assertEqual(policy.sensitive_kind("This pill cures diabetes"), "health")
        self.assertEqual(policy.sensitive_kind("Why cats purr"), "")

    def test_banned(self):
        ch = dict(config.CHANNEL_DEFAULTS, banned_terms=["crypto", "gambling"])
        self.assertEqual(policy.banned_found(ch, "Top CRYPTO coins"), ["crypto"])

    def test_platform_mark(self):
        self.assertEqual(policy.platform_mark({"comment": "made with CapCut"}), "CapCut")
        self.assertEqual(policy.platform_mark({"title": "my video"}), "")


class OriginalityTest(unittest.TestCase):
    def test_jaccard(self):
        a = originality.shingles("the quick brown fox jumps over the lazy dog today")
        b = originality.shingles("the quick brown fox jumps over the lazy dog now")
        c = originality.shingles("completely different words about ocean life and whales")
        self.assertGreater(originality.jaccard(a, b), 0.5)
        self.assertLess(originality.jaccard(a, c), 0.1)

    def test_hamming(self):
        self.assertEqual(originality.hamming("b", "1"), 2)
        self.assertGreater(originality.hamming("zz", "1"), 32)  # bad input never counts as "same"


class NewsTest(unittest.TestCase):
    RSS = ("<rss><channel><item><title>Apple unveils M5 chip - Reuters</title><link>https://www.reuters.com/a</link>"
           "</item><item><title>Apple unveils new M5 chip - The Verge</title><link>https://www.theverge.com/b</link>"
           "</item></channel></rss>")

    def test_parse_and_cluster(self):
        items = news.parse_feed(self.RSS)
        self.assertEqual(len(items), 2)
        self.assertTrue(news.same_story(items[0]["title"], items[1]["title"]))
        self.assertGreater(news.trust("reuters.com"), news.trust("unknown-blog.xyz"))

    def test_atom(self):
        atom = ('<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Hello - Site</title>'
                '<link href="https://site.com/x"/><updated>2026-12-20T10:00:00Z</updated></entry></feed>')
        self.assertEqual(news.parse_feed(atom)[0]["url"], "https://site.com/x")


class LongformTest(unittest.TestCase):
    def test_chapters(self):
        self.assertEqual(longform.chapter_lines(["Intro", "Main", "End"], [12, 30, 15]),
                         "0:00 Intro\n0:12 Main\n0:42 End")

    def test_short_chapters_merge(self):
        out = longform.chapter_lines(["A", "B", "C", "D"], [12, 5, 15, 20])
        self.assertTrue(out.startswith("0:00 A"))
        self.assertEqual(len(out.splitlines()), 3)

    def test_too_few(self):
        self.assertEqual(longform.chapter_lines(["A", "B"], [30, 30]), "")

    def test_crop_expression(self):
        expr = longform.crop_x_expr([0.2, 0.5, 0.9], 0.316)
        self.assertTrue(expr.startswith("iw*(if("))
        self.assertEqual(longform.crop_x_expr([], 0.3), "(iw-ow)/2")


class CommentsTest(unittest.TestCase):
    def test_spam(self):
        self.assertEqual(comments.local_category("free money at http://x.io check my channel"), "spam")
        self.assertEqual(comments.local_category("great video, thanks!"), "")


class ActionsTest(unittest.TestCase):
    def test_countdown(self):
        self.assertEqual(actions.countdown(3 * 86400 + 7200), "3d 2h")
        self.assertEqual(actions.countdown(125 * 60), "2h 05m")
        self.assertEqual(actions.countdown(-5), "0")

    def test_publish_times(self):
        ch = dict(config.CHANNEL_DEFAULTS, timezone="America/New_York")
        t = actions.publish_times(ch, "2030-01-01T15:00:00Z")
        self.assertEqual(t["audience"], "01.01 10:00")


if __name__ == "__main__":
    unittest.main()
