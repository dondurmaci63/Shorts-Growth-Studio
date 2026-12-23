"""Kanal: the channel page on YouTube (pictures and settings), filled in by the app or by hand."""

from __future__ import annotations

import subprocess
import sys
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import ttk

from .. import db, languages, profile
from . import data, theme, tools
from .page import Page, Picker
from .texts import tx, when

STUDIO = "https://studio.youtube.com"
ROWS = (("description", "f_description"), ("keywords", "f_keywords"), ("country", "region"),
        ("language", "f_language"), ("trailer", "f_trailer"), ("made_for_kids", "f_kids"))
LIMITS = {"description": profile.DESCRIPTION_MAX, "keywords": profile.KEYWORDS_MAX}


def reveal(path: Path) -> None:
    """Show a file to the owner: selected in Explorer, elsewhere its folder."""
    if sys.platform == "win32":
        subprocess.Popen(["explorer", "/select,", str(path)])
    else:
        tools.open_path(str(path.parent))


class ChannelPage(Page):
    read = staticmethod(data.channel_page)

    def build(self) -> None:
        app = self.app
        self.cid = app.cfg.get("active_channel") or app.cfg["channels"][0]["id"]
        self.loaded: dict = {}   # field -> what the app put in the box; anything else is the owner's typing
        self.drafts: dict = {}   # channel -> typing kept while another channel is shown
        self.working: set = set()
        top = self.title("nav_channel")
        self.pick = Picker(top, self._channels(), self.cid, command=self._switch, width=24)
        self.pick.pack(side="right")
        self.cid = self.pick.key()

        self.off = ttk.Frame(self, style="Card.TFrame", padding=12)
        ttk.Button(self.off, text=tx("go_settings"), style="Accent.TButton",
                   command=lambda: app.open("settings", channel=self.cid)).pack(side="right", padx=(10, 0))
        theme.wrap(ttk.Label(self.off, text=tx("ch_offline"), style="Card.Warn.TLabel", width=1, anchor="w",
                             justify="left")).pack(side="left", fill="x", expand=True)

        self.main = ttk.Frame(self)
        bar = ttk.Frame(self.main)
        bar.pack(side="bottom", fill="x", pady=(8, 0))
        self.save_btn = ttk.Button(bar, text=tx("save_youtube"), style="Accent.TButton", command=self._save)
        self.save_btn.pack(side="left")
        ttk.Button(bar, text=tx("best_now"), command=lambda: app.submit(self.cid, "profile")).pack(side="left", padx=8)
        self.restore_btn = ttk.Button(bar, text=tx("restore"), command=self._restore)
        self.restore_btn.pack(side="right")
        self.scroll = theme.ScrollFrame(self.main, self.c["bg"])
        self.scroll.pack(fill="both", expand=True)
        host = self.scroll.body

        head = ttk.Frame(host, style="Card.TFrame", padding=10)
        head.pack(fill="x", padx=(0, 6))
        self.auto = tk.BooleanVar(self)
        ttk.Checkbutton(head, text=tx("ch_auto"), variable=self.auto, style="Card.TCheckbutton",
                        command=self._toggle).pack(anchor="w")
        self.about = theme.wrap(ttk.Label(head, style="Card.Muted.TLabel", width=1, anchor="w", justify="left"))
        self.about.pack(fill="x", pady=(2, 0))

        art = ttk.Frame(host, style="Card.TFrame", padding=10)
        art.pack(fill="x", padx=(0, 6), pady=(8, 0))
        row = ttk.Frame(art, style="Card.TFrame", borderwidth=0)
        row.pack(anchor="w")
        self.pictures, self.images = {}, {}
        for i, name in enumerate(("banner", "logo", "watermark")):
            ttk.Label(row, text=tx("art_" + name), style="Card.Muted.TLabel").grid(row=0, column=i, sticky="w",
                                                                                   padx=(0, 16))
            self.pictures[name] = ttk.Label(row, style="Card.TLabel")
            self.pictures[name].grid(row=1, column=i, sticky="w", padx=(0, 16))
        buttons = ttk.Frame(art, style="Card.TFrame", borderwidth=0)
        buttons.pack(anchor="w", pady=(8, 0))
        self.put_btn = ttk.Button(buttons, text=tx("put_banner"), command=self._put)
        self.draw_btn = ttk.Button(buttons, text=tx("redraw"), command=self._redraw)
        self.logo_btn = ttk.Button(buttons, text=tx("put_logo"), command=self._logo)
        rename = ttk.Button(buttons, text=tx("rename_channel"),
                            command=lambda: webbrowser.open(self._studio("details")))
        for b in (self.put_btn, self.draw_btn, self.logo_btn, rename):
            b.pack(side="left", padx=(0, 8))
        theme.wrap(ttk.Label(art, text=tx("logo_steps"), style="Card.Muted.TLabel", width=1, anchor="w",
                             justify="left")).pack(fill="x", pady=(6, 0))

        form = ttk.Frame(host, style="Card.TFrame", padding=10)
        form.pack(fill="x", padx=(0, 6), pady=(8, 0))
        form.columnconfigure(1, weight=1)
        self.widgets, self.marks, self.resets, self.counters = {}, {}, {}, {}
        line = 0
        for field, label in ROWS:
            ttk.Label(form, text=tx(label), style="Card.TLabel").grid(row=line, column=0, sticky="nw", padx=(0, 10),
                                                                      pady=6)
            w = self._widget(form, field)
            w.grid(row=line, column=1, sticky="ew", pady=3)
            self.widgets[field] = w
            self.marks[field] = ttk.Label(form, style="Card.Muted.TLabel", width=8, anchor="w")
            self.marks[field].grid(row=line, column=2, sticky="nw", padx=(10, 0), pady=6)
            self.resets[field] = ttk.Button(form, text=tx("back_auto"), command=lambda f=field: self._unlock(f))
            self.resets[field].grid(row=line, column=3, sticky="ne", pady=3)
            line += 1
            if field in LIMITS:
                self.counters[field] = ttk.Label(form, style="Card.Muted.TLabel")
                self.counters[field].grid(row=line, column=1, sticky="e")
                line += 1
        theme.wrap(ttk.Label(form, text=tx("kids_warning"), style="Card.Warn.TLabel", width=1, anchor="w",
                             justify="left")).grid(row=line, column=1, columnspan=3, sticky="ew")
        form.columnconfigure(3, minsize=theme.px(150))  # the fields don't jump when a button appears
        self.main.pack(fill="both", expand=True)

    def _widget(self, form, field: str):
        if field == "description":
            w = theme.text_box(form, self.c, height=7)
            w.bind("<<Modified>>", lambda e: (self._count(field), w.edit_modified(False)))
            return w
        if field == "keywords":
            var = tk.StringVar(form)
            w = ttk.Entry(form, textvariable=var, font="SG", width=20)
            w.var = var
            var.trace_add("write", lambda *_: self._count(field))
            return w
        w = Picker(form, [], width=20)

        def wheel(e):  # scrolling the page must not change a setting under the mouse
            self.scroll.scroll(-1 if getattr(e, "num", 0) == 4 or getattr(e, "delta", 0) > 0 else 1)
            return "break"
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            w.bind(seq, wheel)
        return w

    # ------------------------------------------------------------ fields
    def value(self, field: str) -> str:
        w = self.widgets[field]
        if field == "description":
            return w.get("1.0", "end-1c")
        return w.get() if field == "keywords" else w.key()

    def _put_value(self, field: str, value: str, items: list | None = None) -> None:
        w = self.widgets[field]
        if field == "description":
            if w.get("1.0", "end-1c") != value:
                theme.set_text(w, value)
        elif field == "keywords":
            if w.get() != value:
                w.var.set(value)
        else:
            if value not in [k for k, _ in items]:
                items = [*items, (value, value)]
            w.set_items(items, value)

    def _count(self, field: str) -> None:
        if field in self.counters:
            n, limit = len(self.value(field).strip()), LIMITS[field]
            self.counters[field].configure(text=f"{n}/{limit}", style="Card.Warn.TLabel" if n > limit
                                           else "Card.Muted.TLabel")

    def _dirty(self) -> dict:
        return {f: self.value(f) for f in self.loaded if self.value(f) != self.loaded[f]}

    # ------------------------------------------------------------ data
    def _channels(self) -> list[tuple]:
        return [(c["id"], c["name"]) for c in self.app.cfg["channels"]]

    def args(self) -> dict:
        return {"channel": self.cid, "is_connected": self.app.engine.is_connected, "scale": theme.SCALE}

    def set_args(self, channel: str = "") -> None:
        if channel and channel != self.cid:
            self.pick.set_items(self._channels(), channel)
            self._switch()

    def _switch(self) -> None:
        self.drafts[self.cid] = self._dirty()
        self.cid, self.loaded, self.data = self.pick.key(), {}, None
        for field in LIMITS:  # nothing of the other channel stays while the new one is read
            self._put_value(field, "")
        self.app.changed()

    def show(self, d: dict) -> None:
        if d["channel"] != self.cid:
            return
        super().show(d)
        self.pick.set_items(self._channels(), self.cid)
        if d["connected"]:
            self.off.pack_forget()
            if not self.main.winfo_manager():
                self.main.pack(fill="both", expand=True)
        else:
            self.main.pack_forget()
            self.off.pack(fill="x")
        self.auto.set(d["auto"])
        last = when(d["last"])
        self.about.configure(text=tx("ch_managed" if d["auto"] else "ch_manual", last=last))
        items = {
            "country": [("", "-"), *((r, r) for r in languages.REGIONS)],
            "language": [("", "-"), *((k, v["name"]) for k, v in languages.CONTENT_LANGUAGES.items())],
            "trailer": [("", tx("no_trailer")), *d["videos"]],
            "made_for_kids": [("", tx("no")), ("1", tx("yes"))],
        }
        drafts = self.drafts.pop(self.cid, {})
        for field, _label in ROWS:
            value, seen = d["values"][field], field in self.loaded
            typed = drafts.get(field)
            if seen and self.value(field) != self.loaded[field]:
                typed = self.value(field)
            self._put_value(field, value if typed is None else typed, items.get(field))
            self.loaded[field] = value
            self._count(field)
            locked = field in d["locked"]
            kids = field == "made_for_kids"
            self.marks[field].configure(text=tx("by_hand" if locked or kids else "by_app"))
            if locked and not kids:
                self.resets[field].grid()
            else:
                self.resets[field].grid_remove()
        for name, label in self.pictures.items():
            png = d["pictures"][name]
            self.images[name] = tk.PhotoImage(master=label, data=png) if png else None
            label.configure(image=self.images[name] or "", text="" if png else tx("not_drawn"))
        self._buttons()

    def _buttons(self) -> None:
        d = self.data or {}
        for key, button, ok in (("save", self.save_btn, True), ("put", self.put_btn, True),
                                ("draw", self.draw_btn, True), ("restore", self.restore_btn, d.get("backup"))):
            button.state(["!disabled" if ok and key not in self.working else "disabled"])

    # ------------------------------------------------------------ actions
    def _run(self, key: str, fn, done) -> None:
        """One YouTube or drawing call off the UI thread; its button waits."""
        app = self.app
        self.working.add(key)
        self._buttons()

        def end():
            self.working.discard(key)
            if self.winfo_exists():
                self._buttons()

        def ok(result):
            end()
            done(result)

        def failed(text):
            end()
            app.save()  # a step may have changed settings before it failed
            app.fail(text)
        app.background(fn, ok, failed)

    def _job(self):
        app = self.app
        return app.cfg, app.channel(self.cid), db.for_channel(self.cid), self.cid

    def _toggle(self) -> None:
        self.app.channel(self.cid)["profile_auto"] = bool(self.auto.get())
        self.app.save()

    def _unlock(self, field: str) -> None:
        profile.unlock(self.app.channel(self.cid), field)
        if field in self.loaded:
            self._put_value(field, self.loaded[field], [(k, k) for k in getattr(self.widgets[field], "ids", [])]
                            if field not in LIMITS else None)
            self.loaded.pop(field)  # read again, names and all
        self.app.save()

    def _save(self) -> None:
        d, app = self.data, self.app
        if not d or not self.loaded:
            return
        typed = self._dirty()
        if not d["auto"]:  # nothing is sent by itself, so Save also takes the suggestions on screen
            typed.update({f: self.value(f) for f in d["suggested"]})
        if not typed:
            app.say(tx("nothing_changed"))
            return
        try:
            for field, value in typed.items():
                profile.check(field, value, app.cfg["ui"]["language"])
        except ValueError as e:
            app.info(str(e))
            return
        cfg, ch, store, cid = self._job()

        def done(_changed):
            if cid == self.cid:
                self.loaded.update(typed)
            app.save()
            app.say(tx("saved_youtube"))
        app.say(tx("saving"))
        self._run("save", lambda: profile.apply(cfg, ch, store, app.engine.youtube_for(cid), dict(typed)), done)

    def _put(self) -> None:
        cfg, ch, store, cid = self._job()
        app = self.app

        def done(_):
            app.save()
            app.say(tx("banner_on"))
        app.say(tx("saving"))
        self._run("put", lambda: profile.put(cfg, ch, store, app.engine.youtube_for(cid), "banner"), done)

    def _redraw(self) -> None:
        _cfg, ch, store, _cid = self._job()
        again = all(p.exists() for p in profile.files(ch).values())
        self._run("draw", lambda: profile.draw(ch, store, force=again), lambda _: self.app.changed())

    def _restore(self) -> None:
        app = self.app
        if not app.ask(tx("confirm_restore")):
            return
        cfg, ch, store, cid = self._job()

        def done(_):
            self.loaded = {}
            app.save()
            app.say(tx("restored"))
        app.say(tx("saving"))
        self._run("restore", lambda: profile.restore(cfg, ch, store, app.engine.youtube_for(cid)), done)

    def _studio(self, part: str) -> str:
        cid = (self.data or {}).get("youtube_id")
        return f"{STUDIO}/channel/{cid}/editing/{part}" if cid else STUDIO

    def _logo(self) -> None:
        _cfg, ch, store, _cid = self._job()
        url = self._studio("images")

        def done(paths):
            reveal(paths["logo"])
            webbrowser.open(url)
            self.app.changed()
        self.app.background(lambda: profile.draw(ch, store), done)
