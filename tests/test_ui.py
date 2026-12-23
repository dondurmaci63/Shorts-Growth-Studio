"""The window: every page builds for four seeded channels, both languages, figures match.

Run with a display (`xvfb-run -a python -m unittest tests.test_ui`); skipped without one.
"""

from __future__ import annotations

import datetime as dt
import os
import random
import shutil
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

HOME = Path(tempfile.mkdtemp(prefix="sg-ui-"))
os.environ.setdefault("SHORTSBOT_HOME", str(HOME))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import tkinter as tk  # noqa: E402

from shortsbot import autostart, community, config, db, figures, profile, todo  # noqa: E402
from shortsbot.ui import data, texts, window  # noqa: E402
from shortsbot.ui.todo import open_todo  # noqa: E402

CHANNELS = [("Bilim Kutusu", "tr", "TR", 3.1), ("Tarih Sırları", "tr", "TR", 1.6),
            ("Tech Byte", "en", "US", 0.9), ("Ocean Facts", "en", "US", 0.35)]
TITLES = ["Ahtapotun üç kalbi neden var?", "Uzayda ses duyulur mu?", "Bal neden hiç bozulmaz?",
          "Piramitler nasıl yapıldı?", "Why your phone battery ages", "The deepest fish ever filmed",
          "Roma betonu neden sağlam?", "Yıldırım kumu cama çevirir", "How QR codes survive damage",
          "Buz neden suda yüzer?"]


def seed(clip: str = "") -> dict:
    """Four channels with realistic numbers; the first two are connected."""
    random.seed(7)
    config.ensure_dirs()
    cfg = config.load()
    cfg["channels"] = [config.new_channel(n, content_language=lang, region_code=r, niche=n)
                       for n, lang, r, _ in CHANNELS]
    cfg["active_channel"] = cfg["channels"][0]["id"]
    cfg["ui"].update(language="tr", appearance="dark", scale=1.0)
    cfg["update"]["check_on_start"] = False
    cfg["llm"]["providers"] = {"gemini": {"api_key": "test-key", "model": ""}}
    cfg["stock"]["pixabay_api_key"] = "test"
    config.save(cfg)
    now = time.time()
    for i, ch in enumerate(cfg["channels"]):
        d, scale = db.for_channel(ch["id"]), CHANNELS[i][3]
        total = 0
        for k in range(40):
            age = (k * 1.6 + 0.3) * 86400
            up, yid, title = now - age, f"c{i}v{k:08d}", TITLES[(k + i * 3) % len(TITLES)]
            d.execute("INSERT INTO videos(created_at,topic,title,status,youtube_id,uploaded_at,yt_state,score,style,"
                      "kind,file) VALUES(?,?,?,'uploaded',?,?,'public',?,'pixel','short','')",
                      (up - 3600, title, title, yid, up, random.randint(68, 92)))
            final = int(random.lognormvariate(6.4, 0.8) * scale)
            total += final
            for share, hours in ((0.35, 12), (0.6, 30), (0.75, 52), (0.9, 168), (1.0, age / 3600 - 1)):
                if up + hours * 3600 < now:
                    d.execute("INSERT INTO stats VALUES(?,?,?,?,?,?,?,?)",
                              (yid, up + hours * 3600, int(final * share), int(final * share * 0.05),
                               int(final * share * 0.006), 21.0, random.uniform(55, 86), 2))
        for k, (status, error) in enumerate((("review", None), ("failed", "quota: daily limit reached"),
                                             ("ready", None))):
            if i < 2 or status != "failed":
                d.execute("INSERT INTO videos(created_at,topic,title,status,error,kind,file,description) "
                          "VALUES(?,?,?,?,?,'short',?,?)",
                          (now - 3600 * (k + 1), TITLES[k], TITLES[k], status, error, clip, "Kısa açıklama"))
        subs = int(1552 * scale)
        d.kv_set("channel", {"title": ch["name"], "subscribers": subs, "views": total + 500})
        d.kv_set("subs_hist", {(dt.date.today() - dt.timedelta(days=n)).isoformat(): subs - int(n * 7 * scale)
                               for n in range(100)})
        d.kv_set("last_stats", now - 1800)
        for k, (text, draft) in enumerate((("Bu videoyu çok sevdim, devamı gelsin mi?",
                                            "Teşekkürler! Devamı bu hafta geliyor."),
                                           ("Kaynak nedir?", "Açıklamada paylaştık."),
                                           ("Harika anlatım", "Çok sağ ol!"))):
            d.execute("INSERT INTO comments(comment_id,youtube_id,author,text,likes,published_at,fetched_at,category,"
                      "draft,draft_status) VALUES(?,?,?,?,3,?,?,'question',?,'pending')",
                      (f"cm{i}{k}", f"c{i}v{0:08d}", f"@izleyici{k}", text,
                       dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), now, draft))
        d.execute("INSERT INTO topics_queue(topic,source,added_at) VALUES('Kediler neden mırlar?','you',?)", (now,))
        for k in range(8):
            d.execute("INSERT INTO trends(youtube_id,scanned_at,title,channel,query,views,age_hours,views_per_hour,"
                      "score) VALUES(?,?,?,'Other','facts',?,30,?,?)",
                      (f"t{i}{k}", now - 600, TITLES[k], 120000 - k * 9000, 4000 - k * 300, 9 - k * 0.5))
        if i < 2:
            (config.channel_dir(ch["id"]) / "token.json").write_text("{}", encoding="utf-8")
    seed_pages(cfg)
    return cfg


ABOUT = ("Bilim Kutusu: her gün kısa videolarla doğanın, uzayın ve insan bedeninin şaşırtan sorularını yanıtlıyoruz. "
         "Merak ettiğin konuyu yorumlara yaz, bir sonraki videoda anlatalım.")


def seed_pages(cfg: dict) -> None:
    """Channel page state of the first channel and community posts of the first two."""
    now = time.time()
    first, second = cfg["channels"][:2]
    d = db.for_channel(first["id"])
    d.kv_set("profile", {"id": "UCbilimkutusu", "title": first["name"], "description": ABOUT,
                         "keywords": 'bilim "ilginç bilgiler" uzay doğa deney', "country": "TR", "language": "tr",
                         "trailer": "c0v00000000", "made_for_kids": False, "banner": ""})
    d.kv_set("profile_applied", {"description": now - 7200, "banner": now - 3600})
    d.kv_set("profile_backup", {"description": "", "at": now - 7200})
    first["profile_locked"] = ["keywords"]
    profile.draw(first, d)
    add = ("INSERT INTO posts(kind,text,options,image,video_id,status,created_at,due_at,done_at) "
           "VALUES(?,?,?,'',NULL,?,?,?,?)")
    d.execute(add, ("poll", "Sıradaki video ne hakkında olsun?",
                    '["Kara delikler", "Derin deniz canlıları", "Beynimiz nasıl hatırlar?"]', "ready", now, now, None))
    d.execute(add, ("text", "Ahtapotların üç kalbi olduğunu biliyor muydunuz? Sizi en çok şaşırtan hayvan hangisi?",
                    "[]", "ready", now, now + 86400, None))
    for k, (kind, status) in enumerate((("news", "published"), ("poll", "done"), ("text", "skipped"))):
        d.execute(add, (kind, f"{TITLES[k]} Yeni videomuz yayında, izleyip fikrini yaz.", "[]", status,
                        now - (k + 2) * 86400, now, now - (k + 2) * 86400))
    db.for_channel(second["id"]).execute(add, ("poll", "Hangi dönemi anlatalım?", '["Roma", "Osmanlı", "Mısır"]',
                                               "ready", now, now, None))
    config.save(cfg)


def make_app():
    """The real engine, not started: nothing is produced and nothing goes to the network.
    The first two channels count as connected."""
    app = window.App(start_engine=False)
    app.engine.is_connected = lambda cid, max_age=600: cid in [c["id"] for c in app.cfg["channels"][:2]]
    return app


def pump(app, seconds: float = 0.1) -> None:
    end = time.time() + seconds
    while time.time() < end:
        app.root.update()
        time.sleep(0.005)


def load(app, key: str, **args):
    """Open a page and wait until its data arrived."""
    app.open(key, **args)
    page = app.pages[key]
    end = time.time() + 10
    while (hasattr(page, "read") and page.read is not None) and app._pending and time.time() < end:
        pump(app, 0.02)
    pump(app)
    return page


def widgets(w):
    yield w
    for child in w.winfo_children():
        yield from widgets(child)


def wait(app, done, seconds: float = 5) -> None:
    end = time.time() + seconds
    while not done() and time.time() < end:
        pump(app, 0.02)


class TextTests(unittest.TestCase):
    def test_both_languages(self):
        for key, pair in texts.T.items():
            self.assertEqual(len(pair), 2, key)
            self.assertTrue(all(isinstance(t, str) and t for t in pair), key)
        for metric in data.METRICS:
            self.assertIn("m_" + metric, texts.T)

    def test_turkish_numbers(self):
        texts.set_language("tr")
        self.assertEqual(texts.num(1552), "1.552")
        self.assertEqual(texts.num(None), texts.tx("not_yet"))


class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            tk.Tk().destroy()
        except tk.TclError as e:
            raise unittest.SkipTest(f"no display: {e}")
        if config.USER_DIR != HOME:
            raise unittest.SkipTest("run this file in its own process: config was loaded for another folder")
        cls.patch = mock.patch.object(autostart, "enabled", lambda: False)
        cls.patch.start()
        cls.cfg = seed()
        cls.app = make_app()

    @classmethod
    def tearDownClass(cls):
        cls.app.quit()
        cls.patch.stop()
        for ch in cls.cfg["channels"]:
            db.close(ch["id"])
        shutil.rmtree(HOME, ignore_errors=True)

    def test_every_page_in_both_languages(self):
        for lang, i in (("en", 1), ("tr", 0)):
            self.app.cfg["ui"]["language"] = lang
            self.app.rebuild()
            for key in window.NAV + ("setup",):
                page = load(self.app, key)
                self.assertEqual(type(page), window.PAGES[key], f"{key} failed to build")
                self.assertEqual(page.problem.winfo_manager(), "", f"{key}: {page.problem.cget('text')}")
            shown = {str(w.cget("text")) for w in widgets(self.app.root) if "text" in w.keys()}
            for key in ("nav_home", "nav_settings", "make_now", "box_tools"):
                self.assertIn(texts.T[key][i], shown)

    def test_home_shows_all_channels(self):
        page = load(self.app, "home")
        self.assertEqual(len(page.cards), 4)
        self.assertEqual({c.name.cget("text") for c in page.cards.values()}, {c[0] for c in CHANNELS})

    def test_comparison_equals_figures(self):
        page = load(self.app, "compare")
        for days in (7, 28, 90):
            page.days.set(days)
            load(self.app, "compare")
            want = figures.channels(self.app.cfg, days)
            for i, row in enumerate(want):
                self.assertEqual(page.table.set("subscribers", f"c{i}").lstrip("★ "), texts.num(row["subscribers"]))
                self.assertEqual(page.table.set("period", f"c{i}").lstrip("★ "), texts.num(row["period"]))
                self.assertEqual(page.table.set("likes", f"c{i}").lstrip("★ "), texts.num(row["likes"]))
        self.assertTrue(page.videos.get_children())

    def test_broken_page_does_not_stop_the_app(self):
        with mock.patch.object(window.PAGES["ideas"], "build", side_effect=RuntimeError("boom")):
            self.app.pages.pop("ideas", None)
            self.app.current = ""
            self.app.rebuild()
            self.app.open("ideas")
        self.assertIsNotNone(load(self.app, "home").data)
        self.app.rebuild()

    def test_make_video_and_approve(self):
        cid = self.app.cfg["channels"][0]["id"]
        self.app.make_video(cid)
        self.assertIn((cid, "produce"), self.app.engine.queued())
        page = load(self.app, "videos")
        first = page.tree.get_children("g:review")[0]
        page.tree.selection_set(first)
        page._approve()
        row = page.rows[first]
        end = time.time() + 5
        while time.time() < end and self._status(row) == "review":
            pump(self.app, 0.02)
        self.assertEqual(self._status(row), "ready")

    @staticmethod
    def _status(row) -> str:
        return db.for_channel(row["cid"]).one("SELECT status FROM videos WHERE id=?", (row["vid"],))["status"]

    def test_cancel_scheduled(self):
        cid = self.app.cfg["channels"][0]["id"]
        d = db.for_channel(cid)
        vid = d.execute("INSERT INTO videos(created_at,topic,title,status,youtube_id,uploaded_at,yt_state,yt_publish_at,"
                        "script,kind) VALUES(?,'z','Zamanlı','uploaded','sched1',?,'scheduled','2099-01-01T10:00:00Z',"
                        "'Metin burada.','short')", (time.time(), time.time())).lastrowid
        api = mock.MagicMock()
        videos = api._yt.return_value.videos.return_value
        videos.list.return_value.execute.return_value = {"items": [{"status": {
            "privacyStatus": "private", "publishAt": "2099-01-01T10:00:00Z"}}]}
        with mock.patch.object(self.app.engine, "youtube_for", return_value=api):
            page = load(self.app, "videos")
            page.tree.selection_set(f"{cid}:{vid}")
            page._selected()
            self.assertEqual(page.buttons["cancel_publish"].winfo_manager(), "pack")
            with mock.patch.object(self.app, "ask", return_value=False):
                page._cancel_publish()
            videos.update.assert_not_called()
            self.assertTrue(self.app.engine.cancel_scheduled(cid, vid))
        self.assertEqual(videos.update.call_args.kwargs["body"]["status"], {"privacyStatus": "private"})
        self.assertEqual(d.one("SELECT yt_state FROM videos WHERE id=?", (vid,))["yt_state"], "private")
        self.assertFalse(self.app.engine.cancel_scheduled(cid, vid))
        d.execute("DELETE FROM videos WHERE id=?", (vid,))

    def test_script_and_approve_with_new_title(self):
        cid = self.app.cfg["channels"][1]["id"]
        d = db.for_channel(cid)
        vid = d.execute("INSERT INTO videos(created_at,topic,title,status,script,kind,file) "
                        "VALUES(?,'e','Eski','review','Metin burada.','short','')", (time.time(),)).lastrowid
        plan = data.home(self.app.cfg, self.app.engine, {})["plan"]
        self.assertEqual([p["state"] for p in plan if p["video_id"] == vid and p["channel_id"] == cid], ["review"])
        page = load(self.app, "videos")
        page.tree.selection_set(f"{cid}:{vid}")
        win = page._script()
        self.assertIn("Metin burada.", [w.get("1.0", "end-1c") for w in widgets(win) if isinstance(w, tk.Text)])
        win.entry.delete(0, "end")
        win.entry.insert(0, "Yeni başlık")
        with mock.patch.object(self.app.engine, "approve", wraps=self.app.engine.approve) as approve:
            win.approve()
            end = time.time() + 5
            while time.time() < end and not approve.called:
                pump(self.app, 0.02)
        pump(self.app, 0.2)
        row = d.one("SELECT title, status FROM videos WHERE id=?", (vid,))
        self.assertEqual((row["title"], row["status"]), ("Yeni başlık", "ready"))
        d.execute("DELETE FROM videos WHERE id=?", (vid,))

    def test_no_star_when_values_look_equal(self):
        rows = [{"like_rate": 5.04, "quality": 83.4, "likes": 9}, {"like_rate": 4.96, "quality": 82.6, "likes": 3}]
        table = dict(data.compare_table(rows))
        self.assertFalse(any("★" in c for c in table["like_rate"] + table["quality"]))
        self.assertTrue(table["likes"][0].startswith("★"))

    def test_make_button_off_until_fixed(self):
        page = load(self.app, "home")
        for card in page.cards.values():
            blocked = card.shown["problem"][0] in ("key", "connect", "secret", "stock")
            self.assertEqual(card.make.instate(["disabled"]), blocked)

    def test_one_and_six_long_names(self):
        keep = self.app.cfg["channels"]
        long = "Çok Uzun Bir Kanal Adı Bilim ve Tarih Hikayeleri Her Gün"
        six = keep + [config.new_channel(f"{long} {n}", niche=long) for n in (5, 6)]
        try:
            for channels in (six, six[-1:]):
                self.app.cfg["channels"] = channels
                self.app.rebuild()
                for key in window.NAV:
                    self.assertEqual(load(self.app, key).problem.winfo_manager(), "", key)
                self.assertEqual(len(load(self.app, "home").cards), len(channels))
        finally:
            self.app.cfg["channels"] = keep
            self.app.rebuild()

    def test_comparison_does_not_block(self):
        real, threads = figures.channels, []

        def slow(*a, **kw):  # the real figures, on a slow disk
            threads.append(threading.current_thread())
            time.sleep(1.0)
            return real(*a, **kw)
        with mock.patch.object(figures, "channels", slow):
            self.app.pages.pop("compare", None)
            self.app.current = ""
            self.app.rebuild()
            start = time.time()
            self.app.open("compare")
            self.app.root.update()
            self.assertLess(time.time() - start, 0.6)
            page = load(self.app, "compare")
        self.assertIsNotNone(page.table)
        self.assertNotIn(threading.main_thread(), threads)

    def test_topic(self):
        page = load(self.app, "ideas")
        page.entry.insert(0, "Yeni konu")
        page._add()
        load(self.app, "ideas")
        self.assertIn("Yeni konu", [page.queue.set(i, "topic") for i in page.queue.get_children()])

    def test_channel_page(self):
        app = self.app
        ch = app.cfg["channels"][0]
        page = load(app, "channel", channel=ch["id"])
        self.assertEqual(page.main.winfo_manager(), "pack")
        self.assertEqual(page.value("description"), ABOUT)
        self.assertEqual(page.value("country"), "TR")
        self.assertIsNotNone(page.images["banner"])
        self.assertEqual(page.counters["description"].cget("text"), f"{len(ABOUT)}/1000")
        self.assertEqual(page.marks["keywords"].cget("text"), texts.tx("by_hand"))
        self.assertEqual(page.resets["keywords"].winfo_manager(), "grid")
        self.assertEqual(page.resets["description"].winfo_manager(), "")

        page._put_value("description", "Yazıyorum")
        db.for_channel(ch["id"]).kv_set("note", time.time())  # something changed: the page is read again
        app.changed()
        load(app, "channel")
        self.assertEqual(page.value("description"), "Yazıyorum", "a refresh overwrote the owner's typing")
        other = app.cfg["channels"][1]["id"]
        load(app, "channel", channel=other)
        self.assertNotEqual(page.value("description"), "Yazıyorum")
        load(app, "channel", channel=ch["id"])
        self.assertEqual(page.value("description"), "Yazıyorum")

        with mock.patch.object(profile, "apply", return_value=["description"]) as apply, \
                mock.patch.object(app.engine, "youtube_for"):
            page._save()
            wait(app, lambda: not page.working)
        self.assertEqual(apply.call_args.args[4], {"description": "Yazıyorum"})  # only what was typed
        with mock.patch.object(app, "info") as info, mock.patch.object(profile, "apply") as apply:
            page._put_value("description", "x" * 1001)
            page._save()
        info.assert_called_once()
        apply.assert_not_called()
        page._unlock("keywords")
        self.assertNotIn("keywords", app.channel(ch["id"])["profile_locked"])
        app.channel(ch["id"])["profile_locked"] = ["keywords"]
        with mock.patch.object(app, "ask", return_value=False), mock.patch.object(profile, "restore") as restore:
            page._restore()
        restore.assert_not_called()

    def test_not_connected_channel(self):
        page = load(self.app, "channel", channel=self.app.cfg["channels"][3]["id"])
        self.assertEqual(page.off.winfo_manager(), "pack")
        self.assertEqual(page.main.winfo_manager(), "")
        page = load(self.app, "community", channel=self.app.cfg["channels"][3]["id"])
        self.assertEqual(page.off.winfo_manager(), "pack")
        load(self.app, "community", channel="")

    @mock.patch.object(community, "ENABLED", True)
    def test_community_page(self):
        app = self.app
        ch = app.cfg["channels"][0]
        d = db.for_channel(ch["id"])
        keep = d.query("SELECT * FROM posts")
        page = load(app, "community", channel=ch["id"])
        self.assertEqual(len(page.cards), 2)
        self.assertEqual(len(page.history.get_children()), 3)
        card = next(c for c in page.cards.values() if c.post["kind"] == "poll")
        card.options[0].delete(0, "end")
        card.options[0].insert(0, "Yıldızlar")
        app.changed()
        load(app, "community")
        self.assertEqual(card.options[0].get(), "Yıldızlar")
        with mock.patch("webbrowser.open") as browser:
            card._copy()
        self.assertIn("UCbilimkutusu/community", browser.call_args.args[0])
        self.assertEqual(app.root.clipboard_get().split("\n")[:2], ["Sıradaki video ne hakkında olsun?", "Yıldızlar"])
        self.assertEqual(community.get(d, card.post["id"])["options"][0], "Yıldızlar")
        card._mark("done")
        load(app, "community")
        self.assertEqual(len(page.cards), 1)
        next(iter(page.cards.values()))._mark("skipped")
        load(app, "community")
        self.assertEqual(page.empty.winfo_manager(), "pack")
        page._new()
        self.assertIn((ch["id"], "community"), app.engine.queued())
        app.engine.cancel_job(ch["id"], "community")
        d.execute("DELETE FROM posts")
        for r in keep:
            d.execute(f"INSERT INTO posts({','.join(r)}) VALUES({','.join('?' * len(r))})", tuple(r.values()))

    def test_home_says_posts_wait(self):
        page = load(self.app, "home")
        self.assertEqual(page.todo_bar.winfo_manager(), "pack")
        self.assertEqual(page.todo_lbl.cget("text"), texts.tx("todo_wait", n=len(todo.items(self.app.cfg))))

    def test_community_is_off(self):
        """2.2.3: no menu entry, and waiting posts are not asked for."""
        self.assertNotIn("community", self.app.nav)
        self.assertTrue(db.for_channel(self.app.cfg["channels"][0]["id"]).query("SELECT 1 FROM posts WHERE status='ready'"))
        self.assertFalse([i for i in todo.items(self.app.cfg) if i["kind"] in ("post", "poll")])

    @mock.patch.object(community, "ENABLED", True)
    def test_todo_window_walks_through_the_jobs(self):
        app, folder = self.app, Path(tempfile.mkdtemp())
        ch = app.cfg["channels"][2]
        d = db.for_channel(ch["id"])
        d.kv_set("profile", {"id": "UCtech", "title": "Tech Dünyası"})
        poll = d.execute("INSERT INTO posts(kind,text,options,status,created_at,due_at) VALUES('poll','Which one?',"
                         "'[\"Phone\", \"Watch\"]','ready',?,?)", (time.time(), time.time()))
        self.addCleanup(d.execute, "DELETE FROM posts")
        self.addCleanup(d.execute, "DELETE FROM kv WHERE key IN ('profile','todo_done')")
        jobs = [i for i in todo.items(app.cfg) if i["cid"] == ch["id"]]
        self.assertEqual([i["kind"] for i in jobs], ["logo", "name", "poll"])
        (folder / "logo.png").write_bytes(b"x")
        with mock.patch.object(todo, "items", return_value=jobs), mock.patch("webbrowser.open") as browser, \
                mock.patch("shortsbot.ui.todo.reveal") as reveal, \
                mock.patch.object(profile, "draw", return_value={"logo": folder / "logo.png"}):
            open_todo(app)
            wait(app, lambda: getattr(app, "todo", None))
            box, first = app.todo, app.todo
            open_todo(app)
            self.assertIs(app.todo, first)
            box.go()
            wait(app, lambda: browser.called)
            reveal.assert_called_once_with(folder / "logo.png")
            self.assertEqual(browser.call_args.args[0], "https://studio.youtube.com/channel/UCtech/editing/images")
            box.finish(True)
            box.go()
            self.assertEqual(app.root.clipboard_get(), "Tech World")
            self.assertEqual(browser.call_args.args[0], "https://studio.youtube.com/channel/UCtech/editing/details")
            box.finish(False)
            box.go()
            self.assertEqual(app.root.clipboard_get(), "Which one?")
            self.assertIn("/channel/UCtech/community", browser.call_args.args[0])
            box._copy(box.item["options"][1])
            self.assertEqual(app.root.clipboard_get(), "Watch")
            box.finish(True)
        self.assertFalse(box.win.winfo_exists())
        self.assertEqual(d.one("SELECT status FROM posts")["status"], "done")
        self.assertEqual([i for i in todo.items(app.cfg) if i["cid"] == ch["id"]], [])


if __name__ == "__main__":
    unittest.main()
