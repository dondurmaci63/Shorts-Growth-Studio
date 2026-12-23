"""Videolar: approve, watch, fix the title, retry - for all channels."""

from __future__ import annotations

import os
import webbrowser
from tkinter import ttk

from .. import db
from . import data, theme, tools
from .page import Page, Picker
from .texts import job, tx, when

GROUPS = ("review", "upcoming", "published", "failed")


class VideosPage(Page):
    read = staticmethod(data.videos)

    def build(self) -> None:
        top = self.title("nav_videos")
        items = [("", tx("all"))] + [(c["id"], c["name"]) for c in self.app.cfg["channels"]]
        self.pick = Picker(top, items, command=self.app.changed, width=24)
        self.pick.pack(side="right")
        self.rows: dict = {}

        detail = ttk.Frame(self, style="Card.TFrame", padding=10)
        detail.pack(side="bottom", fill="x", pady=(8, 0))
        self.head = theme.wrap(ttk.Label(detail, style="Card.Head.TLabel", text=tx("select_row"), width=1, anchor="w"))
        self.head.pack(fill="x")
        self.details = theme.wrap(ttk.Label(detail, style="Card.Muted.TLabel", width=1, anchor="nw", justify="left"))
        self.details.pack(fill="x")
        bar = ttk.Frame(detail, style="Card.TFrame", borderwidth=0)
        bar.pack(fill="x", pady=(6, 0))
        self.buttons = {k: ttk.Button(bar, text=tx(k), style="Accent.TButton" if k == "approve" else "TButton",
                                      command=getattr(self, "_" + k))
                        for k in ("approve", "open_file", "edit_title", "reject", "open_youtube", "retry", "cancel_job",
                                  "script", "cancel_publish")}

        self.tree = theme.tree(self, [("title", tx("title"), 420), ("channel", tx("channel"), 150),
                                      ("state", tx("status"), 150), ("when", tx("date"), 120, "w", False)],
                               height=8, show="tree headings")
        self.tree.master.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._selected())
        self.tree.bind("<Double-1>", lambda e: self._double())

    def args(self) -> dict:
        return {"channel": self.pick.key()}

    def set_args(self, channel: str = "") -> None:
        self.pick.set_items([("", tx("all"))] + [(c["id"], c["name"]) for c in self.app.cfg["channels"]], channel)

    def show(self, d: dict) -> None:
        super().show(d)
        self.rows = {r["key"]: r for g in GROUPS for r in d[g]}
        theme.fill(self.tree, [("g:" + g, ("", "", ""), f"{tx('g_' + g)} ({len(d[g])})") for g in GROUPS])
        for g in GROUPS:
            theme.fill(self.tree, [(r["key"], (r["channel"], tx("vs_" + r["state"]) if r["state"] != "scheduled"
                                               else tx("vs_scheduled"), when(r["at"]) if r["at"] else ""),
                                    r["title"] or job(r.get("job", ""))) for r in d[g]], "g:" + g)
        self._selected()

    def row(self) -> dict | None:
        sel = self.tree.selection()
        return self.rows.get(sel[0]) if sel else None

    def _selected(self) -> None:
        r = self.row()
        for b in self.buttons.values():
            b.pack_forget()
        if not r:
            self.head.configure(text=tx("select_row" if self.rows else "empty_videos"))
            self.details.configure(text="")
            return
        self.head.configure(text=r["title"] or job(r.get("job", "")))
        lines = [r["channel"]]
        if r.get("error"):
            lines.append(tx("reason", x=r["error"][:400]))
        if r.get("notes"):
            lines.append(tx("notes", x=r["notes"][:400]))
        if r.get("description"):
            lines.append(r["description"][:240].replace("\n", " "))
        self.details.configure(text="\n".join(lines))
        show = []
        if r["state"] == "review":
            show = ["approve", "open_file", "script", "edit_title", "reject"]
        elif r.get("job"):
            show = ["cancel_job"]
        else:
            show = ["open_file"] if r["file"] else []
            if r["youtube_id"]:
                show.append("open_youtube")
            if r["state"] in ("failed", "interrupted"):
                show.append("retry")
            if r["state"] in ("ready", "waiting"):
                show.append("edit_title")
            if r["state"] == "scheduled" and r["youtube_id"]:
                show.append("cancel_publish")
            if r["script"]:
                show.append("script")
        for k in show:
            self.buttons[k].pack(side="left", padx=(0, 6))

    def _double(self) -> None:
        r = self.row()
        if r and r.get("file"):
            self._open_file()
        elif r and r.get("youtube_id"):
            self._open_youtube()

    def _engine(self, name: str) -> None:
        r, app = self.row(), self.app
        if r:
            app.background(lambda: getattr(app.engine, name)(r["cid"], r["vid"]), lambda _: app.changed())

    def _approve(self) -> None:
        self._engine("approve")

    def _retry(self) -> None:
        self._engine("retry")

    def _reject(self) -> None:
        if self.row() and self.app.ask(tx("confirm_reject")):
            self._engine("reject")

    def _open_file(self) -> None:
        r = self.row()
        if r and r["file"] and os.path.isfile(r["file"]):
            tools.open_path(r["file"])
        else:
            self.app.info(tx("no_file"))

    def _open_youtube(self) -> None:
        r = self.row()
        if r and r["youtube_id"]:
            webbrowser.open(f"https://www.youtube.com/shorts/{r['youtube_id']}")

    def _edit_title(self) -> None:
        r = self.row()
        if not r:
            return
        self._save_title(r, self.app.ask_text(tx("new_title"), r["title"]))

    def _save_title(self, r: dict, title: str) -> None:
        title = title.replace("<", "").replace(">", "").strip()[:100]
        if title and title != r["title"]:
            db.for_channel(r["cid"]).execute("UPDATE videos SET title=? WHERE id=?", (title, r["vid"]))
            r["title"] = title
            self.app.changed()

    def _script(self):
        """The script, read-only; a video waiting for approval can be retitled and approved right here."""
        r = self.row()
        if not r:
            return None
        win, box = tools.text_window(self.app, tx("script"), r["script"] or tx("no_script"))
        top = ttk.Frame(win, padding=(8, 8, 8, 0))
        top.pack(side="top", fill="x", before=box)
        ttk.Label(top, text=tx("title")).pack(side="left", padx=(0, 8))
        entry = ttk.Entry(top, font="SG")
        entry.insert(0, r["title"])
        entry.pack(side="left", fill="x", expand=True)
        if r["state"] != "review":
            entry.configure(state="readonly")
            return win

        def approve():
            self._save_title(r, entry.get())
            win.destroy()
            self.app.background(lambda: self.app.engine.approve(r["cid"], r["vid"]), lambda _: self.app.changed())
        ttk.Button(top, text=tx("approve"), style="Accent.TButton", command=approve).pack(side="left", padx=(8, 0))
        win.approve, win.entry = approve, entry
        return win

    def _cancel_publish(self) -> None:
        r, app = self.row(), self.app
        if r and app.ask(tx("confirm_cancel_publish")):
            def done(ok):
                if not ok:
                    app.info(tx("too_late"))
                app.changed()
            app.background(lambda: app.engine.cancel_scheduled(r["cid"], r["vid"]), done)

    def _cancel_job(self) -> None:
        r = self.row()
        if r:
            self.app.engine.cancel_job(r["cid"], r["job"])
            self.app.changed()
