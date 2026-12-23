"""Ayarlar (three boxes) and the first-run setup, built from the same fields."""

from __future__ import annotations

import json
import shutil
import time
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, ttk

from .. import __version__, autostart, config, db, drive, languages, topics, tts
from ..llm import PROVIDERS
from . import data, theme, tools
from .page import Page, Picker
from .texts import CREATOR, LANGS, tx

STOCK_URL = "https://pixabay.com/api/docs/"


class Form:
    """Label + widget rows inside a box; values are read back by name."""

    def __init__(self, parent, title: str):
        self.box = ttk.Frame(parent, style="Card.TFrame", padding=12)
        self.box.columnconfigure(1, weight=1)
        ttk.Label(self.box, text=title, style="Card.Head.TLabel").grid(row=0, column=0, columnspan=3, sticky="w",
                                                                       pady=(0, 6))
        self.row = 1
        self.get: dict = {}

    def _place(self, label: str, widget, extra=None) -> None:
        theme.wrap(ttk.Label(self.box, text=label, style="Card.TLabel", width=18, justify="left")).grid(
            row=self.row, column=0, sticky="w", pady=3, padx=(0, 8))
        widget.grid(row=self.row, column=1, sticky="ew", pady=3, columnspan=1 if extra else 2)
        if extra:
            extra.grid(row=self.row, column=2, sticky="e", padx=(6, 0))
        self.row += 1

    def entry(self, name: str, value: str, secret: bool = False, url: str = "") -> ttk.Entry:
        w = ttk.Entry(self.box, show="*" if secret else "", width=18, font="SG")
        w.insert(0, value or "")
        extra = ttk.Button(self.box, text=tx("get_key"), command=lambda: webbrowser.open(url)) if url else None
        self._place(tx(name), w, extra)
        self.get[name] = lambda: w.get().strip()
        return w

    def pick(self, name: str, items: list[tuple], key, command=None) -> Picker:
        w = Picker(self.box, items, key, command=command, width=16)
        self._place(tx(name), w)
        self.get[name] = w.key
        return w

    def check(self, name: str, value: bool) -> None:
        var = tk.BooleanVar(self.box, bool(value))
        w = ttk.Checkbutton(self.box, text=tx(name), variable=var, style="Card.TCheckbutton")
        w.grid(row=self.row, column=0, columnspan=3, sticky="w", pady=3)
        self.row += 1
        self.get[name] = var.get

    def buttons(self, items: list[tuple]) -> list[ttk.Button]:
        """(text key, command, style); wrapped two to a line so nothing is cut off."""
        out = []
        row = ttk.Frame(self.box, style="Card.TFrame", borderwidth=0)
        row.grid(row=self.row, column=0, columnspan=3, sticky="ew", pady=(6, 0))
        self.row += 1
        row.columnconfigure((0, 1), weight=1, uniform="b")
        for i, (key, cmd, style) in enumerate(items):
            b = ttk.Button(row, text=tx(key), command=cmd, style=style)
            b.grid(row=i // 2, column=i % 2, sticky="ew", padx=(0, 6), pady=2)
            out.append(b)
        return out

    def note(self) -> ttk.Label:
        w = theme.wrap(ttk.Label(self.box, style="Card.Muted.TLabel", width=1, anchor="w", justify="left"))
        w.grid(row=self.row, column=0, columnspan=3, sticky="ew", pady=(4, 0))
        self.row += 1
        return w


def channel_fields(f: Form, ch: dict) -> None:
    f.entry("name", ch.get("name", ""))
    f.entry("topic", ch.get("niche", ""))
    f.pick("language", [(k, v["name"]) for k, v in languages.CONTENT_LANGUAGES.items()], ch.get("content_language"))
    f.pick("region", [(r, r) for r in languages.REGIONS], ch.get("region_code"))


def apply_channel(ch: dict, f: Form) -> None:
    v = {k: get() for k, get in f.get.items()}
    lang, gender = v.get("language", ch.get("content_language")), v.get("gender", ch.get("voice_gender"))
    if lang != ch.get("content_language") or gender != ch.get("voice_gender"):
        ch.update(voice_name="", eleven_voice="")  # a voice of the new language / type
    old = ch.get("niche", "")
    ch.update(name=v["name"][:60] or ch["name"], niche=v["topic"] or ch.get("niche", ""), content_language=lang,
              region_code=v["region"], voice_gender=gender)
    if ch["niche"] != old:
        topics.changed_by_owner(ch)
    if "per_day" in v:
        ch.update(videos_per_day=int(v["per_day"]), review_before_publish=bool(v["approval"]), voice_engine=v["voice"])


def key_fields(f: Form, cfg: dict) -> None:
    providers = cfg["llm"].get("providers", {})
    f.entry("gemini_key", providers.get("gemini", {}).get("api_key", ""), secret=True,
            url=PROVIDERS["gemini"]["key_url"])
    f.entry("pixabay_key", cfg["stock"].get("pixabay_api_key", ""), secret=True, url=STOCK_URL)


def apply_keys(cfg: dict, f: Form) -> None:
    providers = cfg["llm"].setdefault("providers", {})
    for name, p in (("gemini_key", "gemini"), ("claude_key", "claude")):
        if name in f.get:
            providers.setdefault(p, {})["api_key"] = f.get[name]()
    cfg["stock"]["pixabay_api_key"] = f.get["pixabay_key"]()


def pick_secret(app) -> None:
    path = filedialog.askopenfilename(parent=app.root, filetypes=[("JSON", "*.json")])
    if not path:
        return
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        ok = isinstance(raw, dict) and ("installed" in raw or "web" in raw)
    except (OSError, ValueError):
        ok = False
    if not ok:
        app.info(tx("bad_secret"))
        return
    config.ensure_dirs()
    shutil.copy2(path, config.CLIENT_SECRET_PATH)
    app.say(f"{tx('secret_file')}: {tx('secret_ok')}")
    app.changed()


class SettingsPage(Page):
    read = staticmethod(data.settings)

    def build(self) -> None:
        self.cid = self.app.cfg.get("active_channel") or self.app.cfg["channels"][0]["id"]
        self.title("nav_settings")
        scroll = theme.ScrollFrame(self, self.c["bg"])
        scroll.pack(fill="both", expand=True)
        self.host = scroll.body
        self.wide = theme.SCALE < 1.1  # with large text the boxes go under each other
        self.host.columnconfigure((0, 1) if self.wide else 0, weight=1, uniform="s")
        self.left = self.right = self.tools = None
        self._channel_box()
        self._common_box()
        self._tools_box()

    def args(self) -> dict:
        return {"channel": self.cid, "is_connected": self.app.engine.is_connected}

    def set_args(self, channel: str = "") -> None:
        if channel:
            self.cid = channel
            self._channel_box()

    def _channel_box(self) -> None:
        app = self.app
        ch = app.channel(self.cid)
        self.cid = ch["id"]
        if self.left is not None:
            self.left.box.destroy()
        f = self.left = Form(self.host, tx("box_channel"))
        f.box.grid(row=0, column=0, sticky="new", padx=(0, 6))
        top = Picker(f.box, [(c["id"], c["name"]) for c in app.cfg["channels"]], self.cid, width=16)
        top.bind("<<ComboboxSelected>>", lambda e: (self.set_args(top.key()), app.changed()))
        f._place(tx("channel"), top)
        channel_fields(f, ch)
        f.pick("per_day", [("0", tx("automatic"))] + [(str(n), str(n)) for n in range(1, 6)],
               str(ch.get("videos_per_day", 0)))
        f.pick("voice", [("free", tx("voice_free")), ("elevenlabs", tx("voice_paid"))], ch.get("voice_engine", "free"))
        f.pick("gender", [("male", tx("male")), ("female", tx("female"))], ch.get("voice_gender", "male"))
        f.check("approval", ch.get("review_before_publish"))
        self.listen_btn = f.buttons([("save", self._save_channel, "Accent.TButton"),
                                     ("listen", self._listen, "TButton")])[1]
        self.yt_note = f.note()
        self.connect_btn, self.disconnect_btn, _ = f.buttons(
            [("b_connect", lambda: app.connect_youtube(self.cid), "TButton"), ("disconnect", self._disconnect, "TButton"),
             ("delete_channel", self._delete, "TButton")])

    def _common_box(self) -> None:
        app, cfg = self.app, self.app.cfg
        ui = cfg["ui"]
        if self.right is not None:
            self.right.box.destroy()
        f = self.right = Form(self.host, tx("box_common"))
        if self.wide:
            f.box.grid(row=0, column=1, rowspan=2, sticky="new", padx=(6, 6))
        else:
            f.box.grid(row=2, column=0, sticky="new", padx=(0, 6), pady=(10, 0))
        key_fields(f, cfg)
        providers = cfg["llm"].get("providers", {})
        f.entry("claude_key", providers.get("claude", {}).get("api_key", ""), secret=True,
                url=PROVIDERS["claude"]["key_url"])
        now = cfg["llm"].get("provider", "gemini")
        choices = [(p, PROVIDERS[p]["name"]) for p in dict.fromkeys(["gemini", "claude", now]) if p in PROVIDERS]
        f.pick("ai", choices, now)
        f.entry("eleven_key", cfg["media"].get("elevenlabs_api_key", ""), secret=True, url=tts.KEY_URL)
        f.entry("github_token", cfg["update"].get("github_token", ""), secret=True)
        f.pick("ui_language", list(LANGS.items()), ui.get("language", "tr"))
        f.pick("theme", [("dark", tx("dark")), ("light", tx("light"))], ui.get("appearance", "dark"))
        f.pick("size", [("1.0", "100%"), ("1.15", "115%"), ("1.3", "130%")], str(float(ui.get("scale", 1.0))))
        f.check("autostart", autostart.enabled())
        f.check("to_tray", ui.get("close_to_tray", True))
        f.check("drive_backup", cfg["storage"].get("enabled", True))
        f.buttons([("save", self._save_common, "Accent.TButton"), ("secret_file", lambda: pick_secret(app), "TButton")])
        self.secret_note = f.note()

    def _tools_box(self) -> None:
        app = self.app
        if self.tools is not None:
            self.tools.box.destroy()
        f = self.tools = Form(self.host, tx("box_tools"))
        f.box.grid(row=1, column=0, sticky="new", padx=(0, 6), pady=(10, 0))
        f.buttons([("logs", lambda: tools.log_window(app), "TButton"),
                   ("report_bug", lambda: tools.bug_window(app), "TButton"),
                   ("check_update", lambda: tools.check_update(app), "TButton"),
                   ("release_notes", lambda: tools.release_notes(app), "TButton"),
                   ("backup_now", self._backup, "TButton"),
                   ("drive_connect", self._drive_connect, "TButton"),
                   ("drive_open", self._drive_open, "TButton"),
                   ("disconnect", self._drive_disconnect, "TButton")])
        self.drive_note = f.note()
        f.note().configure(text=f"{tx('version', v=__version__)}  -  {tx('made_by')}: {CREATOR}")

    def show(self, d: dict) -> None:
        super().show(d)
        self.yt_note.configure(text=tx("yt_connected", name=d["title"]) if d["connected"] else tx("p_connect"))
        self.connect_btn.state(["disabled" if d["connected"] else "!disabled"])
        self.disconnect_btn.state(["!disabled" if d["connected"] else "disabled"])
        self.secret_note.configure(text=f"{tx('secret_file')}: {tx('secret_ok')}" if d["secret"] else tx("p_secret"))
        self.drive_note.configure(text=tx("drive_on", name=d["drive_name"]) if d["drive"] else tx("drive_off"))

    # ------------------------------------------------------------ actions
    def _save_channel(self) -> None:
        apply_channel(self.app.channel(self.cid), self.left)
        self.app.save()
        self._channel_box()
        self.app.say(tx("saved"))
        self.app.changed()

    def _save_common(self) -> None:
        app, cfg, f = self.app, self.app.cfg, self.right
        v = {k: get() for k, get in f.get.items()}
        look = (cfg["ui"].get("language"), cfg["ui"].get("appearance"), float(cfg["ui"].get("scale", 1.0)))
        apply_keys(cfg, f)
        cfg["llm"]["provider"] = v["ai"]
        cfg["media"]["elevenlabs_api_key"] = v["eleven_key"]
        cfg["update"]["github_token"] = v["github_token"]
        cfg["ui"].update(language=v["ui_language"], appearance=v["theme"], scale=float(v["size"]),
                         close_to_tray=bool(v["to_tray"]))
        cfg["storage"]["enabled"] = bool(v["drive_backup"])
        app.save()
        app.background(lambda: autostart.set_enabled(bool(v["autostart"])))
        app.say(tx("saved"))
        if look != (v["ui_language"], v["theme"], float(v["size"])):
            app.root.after(10, app.rebuild)

    def _listen(self) -> None:
        self._save_channel()
        app, button = self.app, self.listen_btn
        ch = dict(app.channel(self.cid))
        text = languages.SAMPLES.get(ch["content_language"], languages.SAMPLES["en"])
        button.configure(text=tx("preparing"), state="disabled")

        def reset():
            if button.winfo_exists():
                button.configure(text=tx("listen"), state="normal")

        def done(path):
            reset()
            tools.open_path(path)
        app.background(lambda: str(tts.preview(app.cfg, app.engine.mpt, ch, text, config.USER_DIR / "voice_preview.mp3")),
                       done, lambda e: (reset(), app.fail(e)))

    def _disconnect(self) -> None:
        app = self.app
        token = config.channel_dir(self.cid) / "token.json"
        if token.exists() and app.ask(tx("confirm_disconnect")):
            token.unlink()
            app.engine.forget_connection(self.cid)
            app.channel(self.cid)["youtube_title"] = ""
            app.save()

    def _delete(self) -> None:
        app = self.app
        ch = app.channel(self.cid)
        if len(app.cfg["channels"]) == 1:
            app.info(tx("last_channel"))
            return
        if app.engine.busy(ch["id"]):
            app.info(tx("busy_wait"))
            return
        if not app.ask(tx("confirm_delete", name=ch["name"])):
            return
        for _cid, job in [x for x in app.engine.queued() if x[0] == ch["id"]]:
            app.engine.cancel_job(ch["id"], job)
        app.cfg["channels"] = [c for c in app.cfg["channels"] if c["id"] != ch["id"]]
        app.cfg["active_channel"] = app.cfg["channels"][0]["id"]
        app.save()
        db.close(ch["id"])
        src = config.CHANNELS_DIR / ch["id"]
        if src.exists():  # keep the data, just move it aside
            try:
                shutil.move(str(src), str(config.CHANNELS_DIR / f"_deleted_{ch['id']}_{int(time.time())}"))
            except OSError as e:
                app.say(str(e))
        app.rebuild()

    def _backup(self) -> None:
        for ch in self.app.cfg["channels"]:
            self.app.submit(ch["id"], "backup")

    def _drive_connect(self) -> None:
        app = self.app

        def work():
            info = drive.connect(app.cfg)
            drive.root_id(app.cfg)
            return info

        def done(info):
            app.cfg["storage"]["account_email"] = (info or {}).get("email", "")
            app.save()
        app.background(work, done)

    def _drive_disconnect(self) -> None:
        drive.disconnect(self.app.cfg)
        self.app.save()

    def _drive_open(self) -> None:
        rid = self.app.cfg["storage"].get("root_id")
        webbrowser.open(drive.link(rid) if rid else "https://drive.google.com")


class SetupPage(Page):
    """First run: the channel, two free keys and the Google file."""

    def build(self) -> None:
        app, cfg = self.app, self.app.cfg
        scroll = theme.ScrollFrame(self, self.c["bg"])
        scroll.pack(fill="both", expand=True)
        host = scroll.body
        theme.wrap(ttk.Label(host, text=tx("setup_title"), style="Title.TLabel", width=1, anchor="w")).pack(
            fill="x", pady=(0, 10))
        self.channel_form = Form(host, tx("setup_1"))
        channel_fields(self.channel_form, app.channel(cfg["active_channel"]))
        self.channel_form.box.pack(fill="x", pady=(0, 10), padx=(0, 6))
        self.key_form = Form(host, tx("setup_2"))
        key_fields(self.key_form, cfg)
        self.key_form.box.pack(fill="x", pady=(0, 10), padx=(0, 6))
        last = Form(host, tx("setup_3"))
        last.buttons([("secret_file", lambda: pick_secret(app), "TButton"),
                      ("b_connect", self._connect, "TButton"),
                      ("setup_save", self._save, "Accent.TButton"),
                      ("setup_skip", lambda: app.open("home"), "TButton")])
        last.box.pack(fill="x", padx=(0, 6))

    def _apply(self) -> None:
        apply_channel(self.app.channel(self.app.cfg["active_channel"]), self.channel_form)
        apply_keys(self.app.cfg, self.key_form)
        self.app.save()

    def _connect(self) -> None:
        self._apply()
        self.app.connect_youtube(self.app.cfg["active_channel"])

    def _save(self) -> None:
        self._apply()
        self.app.open("home")
