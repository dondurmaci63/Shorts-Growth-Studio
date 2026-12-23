"""Fikirler: your own topics, trend topics, ideas from comments and follow-ups to hits."""

from __future__ import annotations

import time
from tkinter import ttk

from .. import db
from . import data, theme
from .page import Page, Picker
from .texts import num, tx


class IdeasPage(Page):
    read = staticmethod(data.ideas)

    def build(self) -> None:
        top = self.title("nav_ideas")
        self.pick = Picker(top, [(c["id"], c["name"]) for c in self.app.cfg["channels"]], command=self.app.changed,
                           width=24)
        self.pick.pack(side="right")

        self.hit = ttk.Frame(self, style="Card.TFrame", padding=10)
        ttk.Button(self.hit, text=tx("make_followup"), style="Accent.TButton", command=self._follow_up).pack(side="right")
        self.hit_lbl = theme.wrap(ttk.Label(self.hit, style="Card.TLabel", width=1, anchor="w", justify="left"))
        self.hit_lbl.pack(side="left", fill="x", expand=True)

        add = self.add_row = ttk.Frame(self)
        add.pack(fill="x")
        ttk.Label(add, text=tx("topic_hint"), style="Muted.TLabel").pack(anchor="w")
        ttk.Button(add, text=tx("add_topic"), style="Accent.TButton", command=self._add).pack(side="right")
        self.entry = ttk.Entry(add, font="SG")
        self.entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.entry.bind("<Return>", lambda e: self._add())

        cols = ttk.Frame(self)
        cols.pack(fill="both", expand=True, pady=(10, 0))
        cols.columnconfigure((0, 1), weight=1, uniform="i")
        cols.rowconfigure(0, weight=3)
        cols.rowconfigure(1, weight=2)
        self.queue = self._box(cols, "queue", 0, 0, [("topic", tx("title"), 300), ("source", tx("source"), 80, "w", False)],
                               [("remove", self._remove)])
        self.trends = self._box(cols, "trends", 0, 1, [("title", tx("title"), 280), ("rate", tx("per_hour"), 150, "e", False)],
                                [("to_queue", self._from_trend), ("scan_now", self._scan)])
        self.ideas = self._box(cols, "comment_ideas", 1, 0, [("text", tx("title"), 600), ("votes", tx("votes"), 60, "e", False)],
                               [("to_queue", self._from_idea)], span=2)

    def _box(self, parent, key, row, col, columns, buttons, span=1):
        box = ttk.Frame(parent)
        box.grid(row=row, column=col, columnspan=span, sticky="nsew", padx=(0 if col == 0 else 10, 0), pady=(0, 8))
        ttk.Label(box, text=tx(key), style="Head.TLabel").pack(anchor="w", pady=(0, 3))
        bar = ttk.Frame(box)
        bar.pack(side="bottom", fill="x", pady=(4, 0))
        for name, cmd in buttons:
            ttk.Button(bar, text=tx(name), command=cmd).pack(side="left", padx=(0, 6))
        t = theme.tree(box, columns, height=3)
        t.master.pack(fill="both", expand=True)
        return t

    def args(self) -> dict:
        return {"channel": self.pick.key()}

    def show(self, d: dict) -> None:
        super().show(d)
        theme.fill(self.queue, [(str(r["id"]), (r["topic"], tx("src_" + {"sen": "you"}.get(r["source"], r["source"]))
                                                if r["source"] in ("you", "sen", "followup", "trend", "comment")
                                                else r["source"] or "")) for r in d["queue"]])
        theme.fill(self.trends, [(r["youtube_id"], (r["title"] or "", num(None if r["views_per_hour"] is None
                                                                        else round(r["views_per_hour"]))))
                                 for r in d["trends"]])
        theme.fill(self.ideas, [(str(r["id"]), (r["text"], r["votes"])) for r in d["ideas"]])
        if d["hit"]:
            self.hit_lbl.configure(text=tx("hit", title=d["hit"]["title"]))
            self.hit.pack(fill="x", pady=(0, 8), before=self.add_row)
        else:
            self.hit.pack_forget()

    def _db(self):
        return db.for_channel(self.pick.key())

    def _queue(self, topic: str, source: str) -> None:
        self._db().execute("INSERT INTO topics_queue(topic,source,added_at) VALUES(?,?,?)",
                           (topic[:300], source, time.time()))
        self.app.say(tx("queued_ok"))
        self.app.changed()

    def _add(self) -> None:
        text = self.entry.get().strip()
        if text:
            self.entry.delete(0, "end")
            self._queue(text, "you")

    def _remove(self) -> None:
        for iid in self.queue.selection():
            self._db().execute("DELETE FROM topics_queue WHERE id=?", (int(iid),))
        self.app.changed()

    def _from_trend(self) -> None:
        for iid in self.trends.selection():
            self._queue(self.trends.set(iid, "title"), "trend")

    def _from_idea(self) -> None:
        for iid in self.ideas.selection():
            self._queue(self.ideas.set(iid, "text"), "comment")
            self._db().execute("UPDATE ideas SET used=1 WHERE id=?", (int(iid),))

    def _scan(self) -> None:
        self.app.submit(self.pick.key(), "trends")

    def _follow_up(self) -> None:
        hit = (self.data or {}).get("hit")
        if not hit:
            return
        d = self._db()
        d.kv_set("followups", (d.kv_get("followups") or []) + [hit["youtube_id"]])
        self._queue(f"A follow-up to our most watched video \"{hit['title']}\": same subject, a new surprising side "
                    "of it, no repeated facts", "followup")
        self.app.make_video(self.pick.key())
