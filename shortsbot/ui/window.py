"""The app window: header, left menu, one page at a time, and the one background reader.

The reader thread loads the data of the visible page and posts it to a queue; only the UI thread touches tk.
Nothing is read while the window is hidden, and a page is redrawn only when its data changed.
"""

from __future__ import annotations

import copy
import gc
import logging
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from .. import __version__, community as community_posts, config, engine as engine_mod, errors, lock, topics
from . import data, theme, tools
from .channel import ChannelPage
from .comments import CommentsPage
from .community import CommunityPage
from .compare import ComparePage
from .home import HomePage
from .ideas import IdeasPage
from .settings import SettingsPage, SetupPage
from .texts import CREATOR, set_language, tx
from .videos import VideosPage

log = logging.getLogger("shortsbot")
APP_NAME = "SG Studio"
NAV = tuple(k for k in ("home", "compare", "channel", "videos", "ideas", "comments", "community", "settings")
            if k != "community" or community_posts.ENABLED)
PAGES = {"home": HomePage, "compare": ComparePage, "videos": VideosPage, "ideas": IdeasPage,
         "channel": ChannelPage, "comments": CommentsPage, "community": CommunityPage, "settings": SettingsPage, "setup": SetupPage}
READ_EVERY = 2.0     # seconds between looks at the data of the visible page
TICK_MS = 1000       # how often the UI empties its queue when nothing is expected


class App:
    def __init__(self, start_hidden: bool = False, root: tk.Tk | None = None, start_engine: bool = True):
        self.cfg = config.load()
        theme.set_dpi_awareness()
        self.root = root or tk.Tk()
        self.root.title(f"{APP_NAME} v{__version__}")
        self.base_scaling = float(self.root.tk.call("tk", "scaling"))
        icon = config.APP_DIR / "icon.ico"
        if sys.platform == "win32" and icon.exists():
            try:
                self.root.iconbitmap(default=str(icon))
            except tk.TclError:
                pass
        w = min(1280, self.root.winfo_screenwidth())
        h = min(760, self.root.winfo_screenheight())
        self.root.geometry(f"{w}x{h}")
        self.root.minsize(min(1000, w), min(640, h))
        self.root.report_callback_exception = self._tk_error

        self.engine = engine_mod.Engine(self.cfg)
        self.inbox: queue.Queue = queue.Queue()   # everything background threads want the UI to do
        self.want: tuple | None = None            # (generation, page key, args, config copy)
        self.gen = 0
        self.wake = threading.Event()
        self.closed = threading.Event()
        self.hidden = False
        self.tray = None
        self.pages: dict = {}
        self.current = ""
        self.message = ""
        self.update_info: dict | None = None
        self._pending = False

        self.build_window()
        self.open("setup" if data.needs_setup(self.cfg) else "home")
        if start_engine:
            try:
                self.engine.start()
            except Exception as e:  # noqa: BLE001 - the window must open even then
                self._report("engine start", e)
        self.reader = threading.Thread(target=self._read_loop, daemon=True, name="ui-reader")
        self.reader.start()
        self.root.protocol("WM_DELETE_WINDOW", self.close_requested)
        self._tick_id = self.root.after(100, self._tick)
        self.root.after(1500, lambda: tools.startup_tasks(self))
        if start_hidden:
            self.root.after(200, self.hide)

    def run(self) -> None:
        self.root.mainloop()

    # ---------------------------------------------------------------- window
    def build_window(self) -> None:
        """(Re)build everything; used at start and after the language, theme or size changed."""
        ui = self.cfg["ui"]
        set_language(ui.get("language", "tr"))
        try:
            scale = max(0.8, min(1.6, float(ui.get("scale", 1.0))))
        except (TypeError, ValueError):
            scale = 1.0
        self.root.tk.call("tk", "scaling", self.base_scaling * scale)
        self.colors = theme.apply(self.root, ui.get("appearance", "dark"))
        theme.bind_wheel(self.root)
        for w in self.root.winfo_children():
            w.destroy()
        self.pages = {}
        self.current = ""
        gc.collect()  # tk variables of the old pages must be freed here, not by the reader thread

        head = ttk.Frame(self.root, style="Panel.TFrame", padding=(14, 8))
        head.pack(side="top", fill="x")
        ttk.Label(head, text=APP_NAME, style="Panel.Head.TLabel").pack(side="left")
        ttk.Label(head, text=f"{tx('made_by')}: {CREATOR}", style="Panel.Muted.TLabel").pack(side="right")
        self.update_btn = ttk.Button(head, text=tx("update_ready"), style="Accent.TButton",
                                     command=lambda: tools.do_update(self))
        self.status_lbl = ttk.Label(head, text=self.message, style="Panel.Muted.TLabel", anchor="w", width=1)
        self.status_lbl.pack(side="left", fill="x", expand=True, padx=16)
        if self.update_info:
            self.show_update_button()

        side = ttk.Frame(self.root, style="Panel.TFrame", padding=(8, 10))
        side.pack(side="left", fill="y")
        self.nav = {}
        for key in NAV:
            b = ttk.Button(side, text=tx("nav_" + key), style="Nav.TButton", width=13,
                           command=lambda k=key: self.open(k))
            b.pack(fill="x", pady=1)
            self.nav[key] = b
        self.area = ttk.Frame(self.root, padding=(14, 10))
        self.area.pack(side="left", fill="both", expand=True)

    def rebuild(self) -> None:
        here = self.current or "home"
        self.build_window()
        self.open(here)

    def open(self, key: str, **args) -> None:
        page = self.pages.get(key)
        try:
            if page is None:
                page = PAGES[key](self, self.area)
                self.pages[key] = page
            if args:
                page.set_args(**args)
        except Exception as e:  # noqa: BLE001 - one broken page must not take the app down
            self._report(f"page {key}", e)
            page = self.pages[key] = ttk.Frame(self.area)
            ttk.Label(page, text=tx("page_error", e=str(e)[:200]), style="Warn.TLabel").pack(anchor="w")
        if self.current != key:
            old = self.pages.get(self.current)
            if old is not None:
                old.pack_forget()
            page.pack(fill="both", expand=True)
            self.current = key
        for k, b in self.nav.items():
            b.configure(style="NavOn.TButton" if k == key else "Nav.TButton")
        self.changed()

    def changed(self) -> None:
        """Ask the reader for fresh data of the visible page."""
        page = self.pages.get(self.current)
        self.gen += 1
        if page is None or getattr(page, "read", None) is None:
            self.want = None
            return
        try:
            args = page.args()
        except Exception as e:  # noqa: BLE001
            self._report("page args", e)
            return
        self.want = (self.gen, self.current, args, copy.deepcopy(self.cfg))
        self._pending = True
        self.wake.set()
        if getattr(self, "_tick_id", None):
            self.root.after_cancel(self._tick_id)
            self._tick_id = self.root.after(60, self._tick)

    # ---------------------------------------------------------------- reading (background thread)
    def _signature(self, key: str, args: dict, cfg: dict) -> str:
        files = []
        for ch in cfg["channels"]:
            folder = config.CHANNELS_DIR / ch["id"]
            for name in ("shortsbot.db", "shortsbot.db-wal", "token.json"):
                try:
                    st = (folder / name).stat()
                    files.append((st.st_mtime_ns, st.st_size))
                except OSError:
                    files.append(None)
        e = self.engine
        return repr((key, sorted((k, v) for k, v in args.items() if not callable(v)), files, dict(e.status),
                     dict(e.progress), e.queued(), [e.busy(c["id"]) for c in cfg["channels"]], int(time.time() // 60)))

    def read_now(self, last: dict) -> None:
        """One pass of the reader: post the visible page's data if it differs from what it shows."""
        want = self.want
        if want is None or self.hidden:
            return
        gen, key, args, cfg = want
        try:
            sig = self._signature(key, args, cfg)
            if last.get("gen") == gen and last.get("sig") == sig:
                return
            value = PAGES[key].read(cfg, self.engine, args)
            fresh = last.get("gen") != gen or last.get("value") != value
            last.update(gen=gen, sig=sig, value=value)
            if fresh:
                self.inbox.put(("data", gen, key, value))
        except Exception as e:  # noqa: BLE001 - shown as one line on the page
            if last.get("error") != (gen, str(e)):
                last["error"] = (gen, str(e))
                log.exception("reading %s", key)
                errors.record("ui", e)
                self.inbox.put(("error", gen, key, str(e)[:200]))

    def _read_loop(self) -> None:
        last: dict = {}
        while not self.closed.is_set():
            self.wake.wait(READ_EVERY)
            self.wake.clear()
            if not self.closed.is_set():
                self.read_now(last)

    # ---------------------------------------------------------------- UI queue
    def post(self, fn) -> None:
        """Run fn on the UI thread (safe to call from any thread)."""
        self.inbox.put(("call", fn))

    def background(self, fn, done=None, failed=None) -> None:
        """Run fn off the UI thread; done(result) / failed(text) come back on it."""
        def work():
            try:
                result = fn()
            except Exception as e:  # noqa: BLE001 - told to the owner in plain words
                log.error("%s", e)
                errors.record("ui", e)
                text = str(e)[:300]
                self.post(lambda: (failed or self.fail)(text))
                return
            if done:
                self.post(lambda: done(result))
        threading.Thread(target=work, daemon=True, name="ui-job").start()

    def drain(self) -> None:
        while True:
            try:
                item = self.inbox.get_nowait()
            except queue.Empty:
                return
            try:
                if item[0] == "call":
                    item[1]()
                    continue
                kind, gen, key, value = item
                if gen != self.gen or key != self.current:
                    continue
                self._pending = False
                page = self.pages[key]
                if kind == "error":
                    page.error(value)
                else:
                    page.show(value)
                    page.error("")
            except Exception as e:  # noqa: BLE001
                self._report("page", e)

    def _tick(self) -> None:
        if self.closed.is_set():
            return
        try:
            self.hidden = self.root.state() in ("withdrawn", "iconic")
            self.drain()
            while self.engine.toasts:
                cid, kind, text = self.engine.toasts.popleft()
                ch = next((c["name"] for c in self.cfg["channels"] if c["id"] == cid), "")
                self.say(f"{ch}: {text}" if ch else text)
                if self.hidden and self.tray is not None and kind in ("error", "alert"):
                    self.tray.notify(text[:200], APP_NAME)
        except Exception as e:  # noqa: BLE001 - the loop must survive
            self._report("tick", e)
        if not self.closed.is_set():
            self._tick_id = self.root.after(100 if self._pending and not self.hidden else TICK_MS, self._tick)

    # ---------------------------------------------------------------- errors and messages
    def _report(self, where: str, exc: Exception) -> None:
        log.error("UI %s: %s", where, exc, exc_info=exc)
        errors.record("ui", exc)
        self.say(tx("ui_error", e=str(exc)[:150]))

    def _tk_error(self, exc_type, exc, tb) -> None:
        self._report("callback", exc.with_traceback(tb))

    def say(self, text: str) -> None:
        self.message = " ".join(str(text).split())
        self.status_lbl.configure(text=self.message)

    def fail(self, text: str) -> None:
        self.say(text)
        self.info(text)

    def info(self, text: str) -> None:
        messagebox.showinfo(APP_NAME, text, parent=self.root)

    def ask(self, text: str) -> bool:
        return messagebox.askyesno(APP_NAME, text, parent=self.root)

    def ask_text(self, text: str, initial: str = "") -> str:
        return (simpledialog.askstring(APP_NAME, text, initialvalue=initial, parent=self.root) or "").strip()

    def show_update_button(self) -> None:
        self.update_btn.pack(side="right", padx=10)

    # ---------------------------------------------------------------- actions shared by the pages
    def channel(self, cid: str) -> dict:
        return config.get_channel(self.cfg, cid)

    def save(self) -> None:
        config.save(self.cfg)
        try:
            self.engine.reload(self.cfg)
        except Exception as e:  # noqa: BLE001
            self._report("reload", e)
        self.changed()

    def submit(self, cid: str, job: str) -> None:
        self.say(tx("queued_ok") if self.engine.submit(cid, job) else tx("already_queued"))
        self.changed()

    def make_video(self, cid: str) -> None:
        self.submit(cid, "produce")

    def connect_youtube(self, cid: str) -> None:
        if not config.find_client_secret().exists():
            self.info(tx("p_secret"))
            self.open("settings", channel=cid)
            return
        self.submit(cid, "connect")  # the engine opens the browser and reports back with a notice

    def add_channel(self) -> None:
        others = self.cfg["channels"]
        name = self.ask_text(tx("new_channel_name"), topics.suggested_name(others))[:60]
        if not name:
            return
        ch = config.new_channel(name)
        label = topics.TOPICS[topics.assign(ch, others)][0]
        self.cfg["channels"].append(ch)
        self.cfg["active_channel"] = ch["id"]
        self.save()
        self.open("settings", channel=ch["id"])
        self.say(tx("topic_given").format(x=label))

    # ---------------------------------------------------------------- hide, tray, quit
    def hide(self) -> None:
        """To the tray (or the taskbar without pystray); the engine keeps working."""
        if self.tray is None:
            try:
                self.tray = tools.make_tray(self)
            except Exception as e:  # noqa: BLE001 - no tray on this system
                log.info("Tray not available: %s", e)
                self.root.iconify()
                self.hidden = True
                return
            if not self.cfg["ui"].get("tray_hint_shown"):
                self.cfg["ui"]["tray_hint_shown"] = True
                config.save(self.cfg)
        self.root.withdraw()
        self.hidden = True

    def show_window(self) -> None:
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        self.hidden = False
        self.changed()

    def busy(self) -> bool:
        return any(self.engine.busy(c["id"]) for c in self.cfg["channels"])

    def close_requested(self) -> None:
        if self.cfg["ui"].get("close_to_tray", True):
            self.hide()
        elif not self.busy() or self.ask(tx("quit_busy")):
            self.quit()

    def stop_background(self) -> None:
        """Before quit / update: reader, tray, engine and the single-copy lock."""
        self.closed.set()
        self.wake.set()
        if self.tray is not None:
            try:
                self.tray.stop()
            except Exception:  # noqa: BLE001
                pass
            self.tray = None
        try:
            self.engine.stop()
        finally:
            lock.release()

    def quit(self) -> None:
        self.stop_background()
        self.root.destroy()

    def restart(self) -> None:
        self.stop_background()
        py = sys.executable
        if sys.platform == "win32" and py.lower().endswith("python.exe"):
            pyw = py[:-10] + "pythonw.exe"
            py = pyw if os.path.exists(pyw) else py
        subprocess.Popen([py, str(config.APP_DIR / "app.py")], cwd=str(config.APP_DIR))
        self.root.destroy()
