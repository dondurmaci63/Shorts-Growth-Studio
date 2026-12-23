"""Yorumlar: new comments of all channels and their reply drafts."""

from __future__ import annotations

from tkinter import ttk

from . import data, theme
from .page import Page
from .texts import tx


class CommentsPage(Page):
    read = staticmethod(data.comments)

    def build(self) -> None:
        self.title("nav_comments")
        self.rows: dict = {}
        self.shown = ""
        box = ttk.Frame(self, style="Card.TFrame", padding=10)
        box.pack(side="bottom", fill="x", pady=(8, 0))
        self.full = theme.wrap(ttk.Label(box, style="Card.TLabel", text="", width=1, anchor="w", justify="left"))
        self.full.pack(fill="x")
        ttk.Label(box, text=tx("reply_text"), style="Card.Muted.TLabel").pack(anchor="w", pady=(6, 2))
        self.reply = theme.text_box(box, self.c, height=3)
        self.reply.pack(fill="x")
        bar = ttk.Frame(box, style="Card.TFrame", borderwidth=0)
        bar.pack(fill="x", pady=(6, 0))
        ttk.Button(bar, text=tx("send_reply"), style="Accent.TButton", command=self._send).pack(side="left")
        ttk.Button(bar, text=tx("dismiss"), command=self._dismiss).pack(side="left", padx=6)
        self.empty = ttk.Label(self, text=tx("no_comments"), style="Muted.TLabel")
        self.tree = theme.tree(self, [("channel", tx("channel"), 130), ("author", tx("author"), 120),
                                      ("text", tx("comment"), 420), ("state", tx("status"), 120)], height=6)
        self.tree.master.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._selected())

    def show(self, rows: list) -> None:
        super().show(rows)
        self.rows = {r["key"]: r for r in rows}
        theme.fill(self.tree, [(r["key"], (r["channel"], r["author"], " ".join(r["text"].split()), tx("c_" + r["state"])))
                               for r in rows])
        if rows:
            self.empty.pack_forget()
            if not self.tree.selection():
                self.tree.selection_set(rows[0]["key"])
        else:
            self.empty.pack(anchor="w", before=self.tree.master)
        self._selected()

    def row(self) -> dict | None:
        sel = self.tree.selection()
        return self.rows.get(sel[0]) if sel else None

    def _selected(self) -> None:
        r = self.row()
        key = r["key"] if r else ""
        if key == self.shown:  # keep what the owner is typing
            return
        self.shown = key
        self.full.configure(text=f"{r['channel']} - {r['video']}\n{r['author']}: {r['text'][:600]}" if r else "")
        theme.set_text(self.reply, r["draft"] if r else "")

    def _send(self) -> None:
        r, app = self.row(), self.app
        text = self.reply.get("1.0", "end").strip()[:500]
        if r and text:
            app.say(tx("sent"))
            app.background(lambda: app.engine.reply(r["cid"], r["id"], text), lambda _: app.changed())

    def _dismiss(self) -> None:
        r, app = self.row(), self.app
        if r:
            app.background(lambda: app.engine.dismiss_reply(r["cid"], r["id"]), lambda _: app.changed())
