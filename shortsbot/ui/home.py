"""Kanallar: every channel on one screen, the master switch and today's plan."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from . import data, theme, tools
from .page import Page
from .texts import job, tx, when
from .todo import open_todo

FIX = {"key": "b_key", "connect": "b_connect", "secret": "b_secret", "stock": "b_key", "failed": "b_retry",
       "other": "b_logs"}


class Card(ttk.Frame):
    def __init__(self, page, cid: str):
        super().__init__(page.grid_host, style="Card.TFrame", padding=10)
        self.page, self.cid, self.shown = page, cid, None
        app = page.app
        self.columnconfigure(0, weight=1)
        self.name = theme.wrap(ttk.Label(self, style="Card.Head.TLabel", anchor="w", justify="left", width=1))
        self.name.grid(row=0, column=0, sticky="ew")
        self.on = tk.BooleanVar(self)
        self.switch = ttk.Checkbutton(self, style="Card.TCheckbutton", variable=self.on, command=self._toggle)
        self.switch.grid(row=0, column=1, sticky="e")
        self.lines = []
        for i in range(3):
            lbl = theme.wrap(ttk.Label(self, style="Card.TLabel" if i < 2 else "Card.Muted.TLabel", anchor="w",
                                       justify="left", width=1))
            lbl.grid(row=1 + i, column=0, columnspan=2, sticky="ew", pady=1)
            self.lines.append(lbl)
        self.bar = ttk.Progressbar(self, maximum=1.0)
        self.issue = theme.wrap(ttk.Label(self, style="Card.Warn.TLabel", anchor="w", justify="left", width=1))
        self.fix = ttk.Button(self, command=self._fix)
        row = ttk.Frame(self, style="Card.TFrame", borderwidth=0)
        row.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        self.make = ttk.Button(row, text=tx("make_now"), style="Accent.TButton",
                               command=lambda: app.make_video(self.cid))
        self.make.pack(side="left")
        self.waiting = ttk.Button(row, command=lambda: app.open("videos", channel=self.cid))

    def _toggle(self) -> None:
        self.page.app.channel(self.cid)["autopilot"] = bool(self.on.get())
        self.page.app.save()

    def _fix(self) -> None:
        kind, _detail, vid = self.shown["problem"]
        app = self.page.app
        if kind in ("key", "stock", "secret"):
            app.open("settings", channel=self.cid)
        elif kind == "connect":
            app.connect_youtube(self.cid)
        elif kind == "failed":
            app.background(lambda: app.engine.retry(self.cid, vid), lambda _: app.changed())
        else:
            tools.log_window(app)

    def show(self, c: dict) -> None:
        if c == self.shown:
            return
        self.shown = c
        self.name.configure(text=c["name"])
        self.on.set(c["on"])
        self.switch.configure(text=tx("on" if c["on"] else "off"))
        if c["busy"]:
            now = c["status"] or job(c["busy"])
        elif not c["on"]:
            now = tx("channel_off")
        elif c["paused"]:
            now = tx("stopped")
        elif c["queued"]:
            now = tx("in_queue", x=job(c["queued"]))
        else:
            now = tx("idle")
        nxt = when(c["next_at"]) if c["on"] and not c["paused"] else "-"
        for lbl, text in zip(self.lines, (tx("now", x=now), tx("next_video", x=nxt),
                                          tx("today_count", done=c["done"], total=c["total"]))):
            lbl.configure(text=text)
        if c["busy"] and c["progress"] is not None:
            self.bar.configure(value=c["progress"])
            self.bar.grid(row=4, column=0, columnspan=2, sticky="ew", pady=2)
        else:
            self.bar.grid_remove()
        kind, detail, _vid = c["problem"]
        self.make.state(["disabled" if kind in ("key", "connect", "secret", "stock") else "!disabled"])
        if kind:
            self.issue.configure(text=tx("p_failed", e=detail) if kind == "failed" else
                                 detail if kind == "other" else tx("p_" + kind))
            self.issue.grid(row=5, column=0, sticky="ew", pady=(4, 0))
            self.fix.configure(text=tx(FIX[kind]))
            self.fix.grid(row=5, column=1, sticky="ne", padx=(8, 0), pady=(4, 0))
        else:
            self.issue.grid_remove()
            self.fix.grid_remove()
        if c["waiting"]:
            self.waiting.configure(text=tx("waiting_n", n=c["waiting"]))
            self.waiting.pack(side="right")
        else:
            self.waiting.pack_forget()


class HomePage(Page):
    read = staticmethod(data.home)

    def build(self) -> None:
        top = self.title("nav_home")
        ttk.Button(top, text=tx("add_channel"), command=self.app.add_channel).pack(side="right")
        self.master_btn = ttk.Button(top, command=self._toggle_all)
        self.master_btn.pack(side="right", padx=8)
        self.master_lbl = ttk.Label(top, style="Muted.TLabel")
        self.master_lbl.pack(side="right")
        self._master()

        self.todo_bar = ttk.Frame(self, style="Card.TFrame", padding=10)
        ttk.Button(self.todo_bar, text=tx("todo_go"), style="Accent.TButton", command=lambda: open_todo(self.app)).pack(
            side="right", padx=(10, 0))
        self.todo_lbl = theme.wrap(ttk.Label(self.todo_bar, style="Card.Warn.TLabel", width=1, anchor="w",
                                              justify="left"))
        self.todo_lbl.pack(side="left", fill="x", expand=True)

        self.scroll = theme.ScrollFrame(self, self.c["bg"])
        self.scroll.pack(fill="both", expand=True)
        self.grid_host = ttk.Frame(self.scroll.body)
        self.grid_host.pack(fill="x", padx=(0, 6))
        self.grid_host.columnconfigure((0, 1), weight=1, uniform="card")
        self.cards: dict[str, Card] = {}
        self.order: list[str] = []
        ttk.Label(self.scroll.body, text=tx("plan_today"), style="Head.TLabel").pack(anchor="w", pady=(12, 4))
        self.plan = theme.tree(self.scroll.body, [("time", tx("time"), 70, "w", False), ("channel", tx("channel"), 170),
                                                  ("state", tx("status"), 110), ("title", tx("title"), 420)], height=5)
        self.plan.master.pack(fill="x", padx=(0, 6))
        self.empty = ttk.Label(self.scroll.body, text=tx("plan_empty"), style="Muted.TLabel")

    def _master(self) -> None:
        paused = bool(self.app.cfg["schedule"].get("paused"))
        self.master_lbl.configure(text=tx("auto_off" if paused else "auto_on"))
        self.master_btn.configure(text=tx("start_all" if paused else "stop_all"),
                                  style="Accent.TButton" if paused else "TButton")

    def _toggle_all(self) -> None:
        sch = self.app.cfg["schedule"]
        sch["paused"] = not sch.get("paused")
        self._master()
        self.app.save()

    def show(self, d: dict) -> None:
        super().show(d)
        self._master()
        if d["todo"]:
            self.todo_lbl.configure(text=tx("todo_wait", n=d["todo"]))
            self.todo_bar.pack(fill="x", pady=(0, 8), before=self.scroll)
        else:
            self.todo_bar.pack_forget()
        ids = [c["id"] for c in d["channels"]]
        if ids != self.order:
            for card in self.cards.values():
                card.destroy()
            self.cards = {}
            for i, cid in enumerate(ids):
                self.cards[cid] = Card(self, cid)
                self.cards[cid].grid(row=i // 2, column=i % 2, sticky="nsew", padx=(0, 8), pady=(0, 8))
            self.order = ids
        for c in d["channels"]:
            self.cards[c["id"]].show(c)
        names = {c["id"]: c["name"] for c in d["channels"]}
        theme.fill(self.plan, [(f"{p['channel_id']}@{int(p['at'])}",
                                (when(p["at"]).split()[-1], names.get(p["channel_id"], p["name"]),
                                 tx("st_" + p["state"]), p.get("title") or "")) for p in d["plan"]])
        self.plan.configure(height=max(3, min(14, len(d["plan"]))))
        if d["plan"]:
            self.empty.pack_forget()
        else:
            self.empty.pack(anchor="w")
