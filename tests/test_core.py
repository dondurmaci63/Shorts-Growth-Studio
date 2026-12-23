"""Fast offline unit tests (no keys, no network):  python -m unittest discover -s tests"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SHORTSBOT_HOME", tempfile.mkdtemp(prefix="sgs_test_"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shortsbot import comments, config, originality, policy  # noqa: E402


class PolicyTest(unittest.TestCase):
    def test_sensitive(self):
        self.assertEqual(policy.sensitive_kind("This pill cures diabetes"), "health")
        self.assertEqual(policy.sensitive_kind("Why cats purr"), "")

    def test_banned(self):
        ch = dict(config.CHANNEL_DEFAULTS, banned_terms=["crypto", "gambling"])
        self.assertEqual(policy.banned_found(ch, "Top CRYPTO coins"), ["crypto"])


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


class CommentsTest(unittest.TestCase):
    def test_spam(self):
        self.assertEqual(comments.local_category("free money at http://x.io check my channel"), "spam")
        self.assertEqual(comments.local_category("great video, thanks!"), "")


if __name__ == "__main__":
    unittest.main()
