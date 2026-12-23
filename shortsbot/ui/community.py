"""Topluluk: posts that wait for the owner, and what was published."""

from __future__ import annotations

import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import ttk

from .. import community, db
from . import data, theme
from .channel import reveal
from .page import Page, Picker
from .texts import tx, when
from .todo import open_todo


class PostCard(ttk.Frame):
    def __init__(self, page, post: dict):
        super().__init__(page.host, style="Card.TFrame", padding=10)
        self.page, self.post = page, post
        self.columnconfigure(0, weight=1)
        self.head = theme.wrap(ttk.Label(self, style="Card.Head.TLabel", width=1, anchor="w", justify="left"))
        self.head.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.note = ttk.Label(self, style="Card.Muted.TLabel")
        self.note.grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 4))
        lines = sum(1 + len(x) // 75 for x in post["text"].split("\n"))
        self.text = theme.text_box(self, page.c, height=max(2, min(7, lines)))
        self.text.grid(row=2, column=0, sticky="ew")
        theme.set_text(self.text, post["text"])
        self.text.bind("<FocusOut>", lambda e: self._keep())
        self.options = []
        for i, option in enumerate(post["options"]):
            row = ttk.Frame(self, style="Card.TFrame", borderwidth=0)
            row.grid(row=3 + i, column=0, sticky="ew", pady=(4, 0))
            ttk.Label(row, text=f"{i + 1}.", style="Card.TLabel", width=3).pack(side="left")
            entry = ttk.Entry(row, font="SG", width=20)
            entry.insert(0, option)
            entry.pack(side="left", fill="x", expand=True)
            entry.bind("<FocusOut>", lambda e: self._keep())
            self.options.append(entry)
        self.image = tk.PhotoImage(master=self, data=post["picture"]) if post["picture"] else None
        if self.image:
            ttk.Label(self, image=self.image, style="Card.TLabel").grid(row=2, column=1, rowspan=6, sticky="ne",
                                                                        padx=(10, 0))
        bar = ttk.Frame(self, style="Card.TFrame", borderwidth=0)
        bar.grid(row=8, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Button(bar, text=tx("copy_open"), style="Accent.TButton", command=self._copy).pack(side="left")
        ttk.Button(bar, text=tx("posted"), command=lambda: self._mark("done")).pack(side="left", padx=8)
        ttk.Button(bar, text=tx("dismiss"), command=lambda: self._mark("skipped")).pack(side="left")
        if post["image"]:
            ttk.Button(bar, text=tx("show_image"), command=lambda: reveal(Path(post["image"]))).pack(side="left", padx=8)
        self.loaded = self.typed()
        self.update_info(post)

    def typed(self) -> tuple:
        return self.text.get("1.0", "end-1c"), [e.get() for e in self.options]

    def update_info(self, post: dict) -> None:
        self.head.configure(text=f"{post['channel']} - {tx('kind_' + post['kind'])}")
        self.note.configure(text=tx("post_you") if post["needs"] else tx("post_auto", at=when(post["due_at"])))
        if self.typed() == self.loaded and (post["text"], post["options"]) != self.loaded:
            theme.set_text(self.text, post["text"])
            for entry, option in zip(self.options, post["options"]):
                entry.delete(0, "end")
                entry.insert(0, option)
            self.loaded = self.typed()
        self.post = post

    def save(self) -> None:
        """Keep the owner's wording (ValueError with a text for the owner)."""
        now = self.typed()
        if now != self.loaded:
            community.edit(db.for_channel(self.post["cid"]), self.post["id"], now[0],
                           now[1] if self.options else None, self.page.app.cfg["ui"]["language"])
            self.loaded = now

    def _keep(self) -> None:
        try:
            self.save()
        except ValueError as e:
            self.page.app.say(str(e))

    def _still_waiting(self) -> bool:
        now = community.get(db.for_channel(self.post["cid"]), self.post["id"])
        if now and now["status"] == "ready":
            return True
        self.page.app.changed()
        return False

    def _copy(self) -> None:
        app, post = self.page.app, self.post
        if not self._still_waiting():
            return
        try:
            self.save()
        except ValueError as e:
            app.info(str(e))
            return
        text, options = self.typed()
        app.root.clipboard_clear()
        app.root.clipboard_append(community.clipboard({"text": text.strip(), "options": options}))
        webbrowser.open(community.studio_url(app.channel(post["cid"]), db.for_channel(post["cid"])))
        app.say(tx("copied"))

    def _mark(self, status: str) -> None:
        if not self._still_waiting():
            return
        if status == "done":
            self._keep()
        community.mark(db.for_channel(self.post["cid"]), self.post["id"], status)
        self.page.app.changed()


class CommunityPage(Page):
    read = staticmethod(data.community_page)

    def build(self) -> None:
        app = self.app
        top = self.title("nav_community")
        self.pick = Picker(top, self._channels(), "", command=app.changed, width=24)
        self.pick.pack(side="right")
        ttk.Button(top, text=tx("new_post"), style="Accent.TButton", command=self._new).pack(side="right", padx=8)
        ttk.Button(top, text=tx("todo_go"), command=lambda: open_todo(app)).pack(side="right")

        self.scroll = theme.ScrollFrame(self, self.c["bg"])
        self.scroll.pack(fill="both", expand=True)
        body = self.scroll.body

        head = ttk.Frame(body, style="Card.TFrame", padding=10)
        head.pack(fill="x", padx=(0, 6))
        row = ttk.Frame(head, style="Card.TFrame", borderwidth=0)
        row.pack(fill="x")
        self.auto = tk.BooleanVar(self)
        self.auto_box = ttk.Checkbutton(row, text=tx("post_auto_on"), variable=self.auto, style="Card.TCheckbutton",
                                        command=self._toggle)
        self.auto_box.pack(side="left")
        self.per_week = Picker(row, [], width=12, command=self._set_per_week)

        def wheel(e):
            return "break"
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.per_week.bind(seq, wheel)
        self.per_week.pack(side="right")
        ttk.Label(row, text=tx("per_week"), style="Card.TLabel").pack(side="right", padx=8)
        theme.wrap(ttk.Label(head, text=tx("poll_why"), style="Card.Muted.TLabel", width=1, anchor="w",
                             justify="left")).pack(fill="x", pady=(4, 0))

        self.notes = ttk.Frame(body)
        self.notes.pack(fill="x", padx=(0, 6))
        self.off = ttk.Frame(self.notes, style="Card.TFrame", padding=10)
        self.off_btn = ttk.Button(self.off, text=tx("go_settings"), command=self._settings)
        self.off_btn.pack(side="right", padx=(10, 0))
        self.off_lbl = theme.wrap(ttk.Label(self.off, style="Card.Warn.TLabel", width=1, anchor="w", justify="left"))
        self.off_lbl.pack(side="left", fill="x", expand=True)
        self.kids_lbl = theme.wrap(ttk.Label(self.notes, style="Warn.TLabel", width=1, anchor="w", justify="left"))

        self.host = ttk.Frame(body)
        self.host.pack(fill="x", padx=(0, 6))
        self.empty = ttk.Label(self.host, text=tx("no_posts"), style="Muted.TLabel")
        self.cards: dict = {}
        self.order: list = []

        ttk.Label(body, text=tx("post_history"), style="Head.TLabel").pack(anchor="w", pady=(12, 4))
        self.history = theme.tree(body, [("date", tx("date"), 100, "w", False), ("channel", tx("channel"), 130),
                                         ("kind", tx("kind"), 90), ("state", tx("status"), 150),
                                         ("text", tx("text"), 380)], height=6)
        self.history.master.pack(fill="x", padx=(0, 6))

    def _channels(self) -> list[tuple]:
        return [("", tx("all")), *((c["id"], c["name"]) for c in self.app.cfg["channels"])]

    def _chosen(self) -> list[dict]:
        return [c for c in self.app.cfg["channels"] if not self.pick.key() or c["id"] == self.pick.key()]

    def args(self) -> dict:
        return {"channel": self.pick.key(), "is_connected": self.app.engine.is_connected, "scale": theme.SCALE}

    def set_args(self, channel: str = "") -> None:
        self.pick.set_items(self._channels(), channel)

    def show(self, d: dict) -> None:
        if d["channel"] != self.pick.key():
            return
        super().show(d)
        self.pick.set_items(self._channels(), d["channel"])
        self.auto.set(d["auto"] is True)
        self.auto_box.state(["alternate" if d["auto"] is None else "!alternate"])
        choices = [(0, tx("automatic")), *((n, str(n)) for n in range(1, 8))]
        if d["per_week"] is None:
            choices.append((None, tx("mixed")))
        self.per_week.set_items(choices, d["per_week"])

        self.off.pack_forget()
        self.kids_lbl.pack_forget()
        if d["offline"]:
            self.off_lbl.configure(text=tx("com_offline", names=", ".join(n for _, n in d["offline"])))
            self.off.pack(fill="x", pady=(8, 0))
        if d["kids"]:
            self.kids_lbl.configure(text=tx("com_kids", names=", ".join(d["kids"])))
            self.kids_lbl.pack(fill="x", pady=(8, 0))
        if not d["offline"] and not d["kids"]:
            self.notes.configure(height=1)  # an emptied frame would keep its old height

        keys = [p["key"] for p in d["posts"]]
        for key in [k for k in self.cards if k not in keys]:
            self.cards.pop(key).destroy()
        for p in d["posts"]:
            if p["key"] in self.cards:
                self.cards[p["key"]].update_info(p)
            else:
                self.cards[p["key"]] = PostCard(self, p)
        if keys != self.order:
            for card in self.cards.values():
                card.pack_forget()
            for key in keys:
                self.cards[key].pack(fill="x", pady=(8, 0))
            self.order = keys
        if keys:
            self.empty.pack_forget()
        else:
            self.empty.pack(anchor="w", pady=(10, 0))
        theme.fill(self.history, [(p["key"], (when(p["at"]), p["channel"], tx("kind_" + p["kind"]),
                                              tx("ps_" + p["state"]), " ".join(p["text"].split())))
                                  for p in d["history"]])

    # ------------------------------------------------------------ actions
    def _toggle(self) -> None:
        for ch in self._chosen():
            ch["community_auto"] = bool(self.auto.get())
        self.app.save()

    def _set_per_week(self) -> None:
        n = self.per_week.key()
        if n is None:
            return
        for ch in self._chosen():
            ch["community_per_week"] = n
        self.app.save()

    def _new(self) -> None:
        app = self.app
        chosen = [c for c in self._chosen() if not community.kids(c, db.for_channel(c["id"]))]
        if not chosen:
            app.info(tx("com_kids", names=", ".join(c["name"] for c in self._chosen())))
            return
        added = [app.engine.submit(c["id"], "community", {"force": True}) for c in chosen]
        app.say(tx("queued_ok") if any(added) else tx("already_queued"))
        app.changed()

    def _settings(self) -> None:
        offline = (self.data or {}).get("offline")
        if offline:
            self.app.open("settings", channel=offline[0][0])
