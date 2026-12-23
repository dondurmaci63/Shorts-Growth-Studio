"""The channel page job against real Google client code and a small local server standing in for YouTube."""

import gzip
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

os.environ.setdefault("SHORTSBOT_HOME", tempfile.mkdtemp(prefix="sgs_test_"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httplib2  # noqa: E402
from google.oauth2.credentials import Credentials  # noqa: E402

from shortsbot import config, db, profile  # noqa: E402
from shortsbot.youtube import YouTube  # noqa: E402

CHANNEL = {"id": "UC1", "snippet": {"title": "KonserveChemistry", "customUrl": "@KonserveChemistry"}, "status": {},
           "statistics": {"subscriberCount": "0"}, "brandingSettings": {"channel": {"title": "KonserveChemistry"}}}


class FakeYouTube(BaseHTTPRequestHandler):
    calls = []

    def _answer(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        path = self.path.split("?")[0]
        self.calls.append((self.command, path))
        empty = path.endswith(("watermarks/set", "setModerationStatus"))
        body = b"" if empty else gzip.compress(json.dumps({"items": [CHANNEL]} if self.command == "GET"
                                                          else {"url": "https://x"}).encode())
        self.send_response(204 if empty else 200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Encoding", "gzip")  # also on the empty answer
        if not empty:
            self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_GET = do_POST = do_PUT = _answer

    def log_message(self, *a):
        pass


class EmptyAnswers(unittest.TestCase):
    def setUp(self):
        self.server = HTTPServer(("127.0.0.1", 0), FakeYouTube)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        FakeYouTube.calls.clear()
        local, real = f"http://127.0.0.1:{self.server.server_port}/", httplib2.Http.request

        def request(http, uri, *a, **kw):
            return real(http, local + uri.split("/", 3)[3], *a, **kw)

        for p in (mock.patch.object(httplib2.Http, "request", request),
                  mock.patch.object(YouTube, "_credentials", lambda *a, **k: Credentials(token="test"))):
            p.start()
            self.addCleanup(p.stop)

    def _run(self, name: str, niche: str):
        cfg = config.load()
        ch = cfg["channels"][0]
        ch.update(name=name, niche=niche)
        d = db.for_channel(ch["id"])
        for key in ("profile_sent", "profile_art", "profile_refused", "profile_backup"):
            d.kv_set(key, None)
        yt = YouTube(ch["id"])
        done = profile.run(cfg, ch, d, yt, "tr")
        self.assertIn("banner", done)
        self.assertIn("watermark", done)
        return cfg, ch, d, yt

    def test_the_four_channels_get_banner_and_watermark(self):
        for name, niche in (("Konserve Technology", "technology facts"), ("Konserve Biology", "biology facts"),
                            ("Konserve Chemistry", "chemistry facts"), ("Konserve History", "history facts")):
            with self.subTest(name):
                self._run(name, niche)

    def test_the_watermark_is_not_sent_every_day_again(self):
        cfg, ch, d, yt = self._run("Konserve Chemistry", "chemistry facts")
        FakeYouTube.calls.clear()
        self.assertNotIn("watermark", profile.run(cfg, ch, d, yt, "tr"))
        self.assertFalse([p for _, p in FakeYouTube.calls if p.endswith("watermarks/set")])


if __name__ == "__main__":
    unittest.main()
