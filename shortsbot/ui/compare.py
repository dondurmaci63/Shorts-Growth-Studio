"""Karşılaştır: all channels side by side, one chart, and one channel's videos."""

from __future__ import annotations

import datetime as dt
import tkinter as tk
from tkinter import ttk

from . import data, theme, tools
from .page import Page, Picker
from .texts import num, pct, tx

DASHES = ((), (6, 3), (2, 2), (8, 3, 2, 3), (4, 4), (1, 3))


class ComparePage(Page):
    read = staticmethod(data.compare)

    def build(self) -> None:
        top = self.title("nav_compare")
        self.days = tk.IntVar(self, 7)
        ttk.Button(top, text=tx("refresh_numbers"), command=self._refresh).pack(side="right")
        for n in (90, 28, 7):
            ttk.Radiobutton(top, text=tx("days_n", n=n), value=n, variable=self.days,
                            command=self.app.changed).pack(side="right", padx=6)
        scroll = theme.ScrollFrame(self, self.c["bg"])
        scroll.pack(fill="both", expand=True)
        body = scroll.body
        ttk.Label(body, text=tx("best_note"), style="Muted.TLabel").pack(anchor="w")
        self.table = None
        self.table_host = ttk.Frame(body)
        self.table_host.pack(fill="x", padx=(0, 6))
        self.names: list = []

        ttk.Label(body, text=tx("chart_title"), style="Head.TLabel").pack(anchor="w", pady=(14, 2))
        self.legend = tk.Canvas(body, height=theme.px(22), highlightthickness=0, background=self.c["bg"], width=10)
        self.legend.pack(fill="x")
        self.chart = tk.Canvas(body, height=theme.px(220), highlightthickness=0, background=self.c["card"], width=10)
        self.chart.pack(fill="x", padx=(0, 6))
        self._drawn = None
        self._redraw = None
        self.chart.bind("<Configure>", self._resized)

        row = ttk.Frame(body)
        row.pack(fill="x", pady=(14, 4), padx=(0, 6))
        ttk.Label(row, text=tx("detail_title"), style="Head.TLabel").pack(side="left")
        self.pick = Picker(row, [(c["id"], c["name"]) for c in self.app.cfg["channels"]], command=self.app.changed,
                           width=24)
        self.pick.pack(side="left", padx=10)
        ttk.Button(row, text=tx("channel_report"),
                   command=lambda: tools.channel_report(self.app, self.pick.key())).pack(side="right")
        ttk.Button(row, text=tx("video_detail"), command=self._detail).pack(side="right", padx=6)
        self.videos = theme.tree(body, [("title", tx("title"), 360), ("date", tx("date"), 80), ("views", tx("views"), 100, "e"),
                                        ("watched", tx("watched"), 100, "e"), ("result", tx("result"), 90)], height=10)
        self.videos.master.pack(fill="x", padx=(0, 6))
        self.videos.bind("<Double-1>", lambda e: self._detail())

    def args(self) -> dict:
        return {"days": self.days.get(), "detail": self.pick.key()}

    def _refresh(self) -> None:
        for ch in self.app.cfg["channels"]:
            self.app.submit(ch["id"], "stats")

    def _detail(self) -> None:
        sel = self.videos.selection()
        row = next((v for v in (self.data or {}).get("videos", []) if sel and v["youtube_id"] == sel[0]), None)
        if row:
            tools.video_detail(self.app, self.data["detail"], row)
        else:
            self.app.say(tx("select_row"))

    def show(self, d: dict) -> None:
        super().show(d)
        rows = d["rows"]
        names = [r["name"] for r in rows]
        if names != self.names:  # columns are the channels
            self.names = names
            if self.table is not None:
                self.table.master.destroy()
            cols = [("metric", tx("metric"), 180, "w", False)] + [(f"c{i}", n if len(n) <= 20 else n[:19].rstrip() + "…", 170, "e") for i, n in enumerate(names)]
            self.table = theme.tree(self.table_host, cols, height=len(data.METRICS), show="tree headings", xscroll=True)
            self.table.master.pack(fill="x")
            for i, r in enumerate(rows):
                self.table.heading(f"c{i}", command=lambda cid=r["id"]: self._choose(cid))
            self.pick.set_items([(r["id"], r["name"]) for r in rows], d["detail"])
        theme.fill(self.table, [(key, cells, tx("m_" + key)) for key, cells in data.compare_table(rows)])
        theme.fill(self.videos, [(v["youtube_id"], (
            v["title"] or "", f"{dt.date.fromtimestamp(v['live_at']):%d.%m}" if v.get("live_at") else "",
            num(v.get("views")), pct(v.get("avg_view_pct") or None), tx("v_" + v["verdict"]))) for v in d["videos"]])
        self._draw()

    def _choose(self, cid: str) -> None:
        if cid in self.pick.ids:
            self.pick.current(self.pick.ids.index(cid))
            self.app.changed()

    def _resized(self, _event) -> None:
        if self._redraw:
            self.after_cancel(self._redraw)
        self._redraw = self.after(150, self._draw)

    def _draw(self) -> None:
        """A still line chart of views per day, one line per channel; redrawn only when data or width changes."""
        self._redraw = None
        rows = (self.data or {}).get("rows") or []
        width, height = self.chart.winfo_width(), int(self.chart.cget("height"))
        series = [(r["name"], [x["views"] for x in r.get("daily") or []], [x["day"] for x in r.get("daily") or []])
                  for r in rows]
        key = (width, series)
        if key == self._drawn or width < 100:
            return
        self._drawn = key
        cv, c = self.chart, self.c
        cv.delete("all")
        self.legend.delete("all")
        x, mid, line = 0, theme.px(11), theme.px(22)
        for i, (name, _v, _d) in enumerate(series):
            color = c["series"][i % len(c["series"])]
            self.legend.create_line(x, mid, x + 28, mid, fill=color, width=3, dash=DASHES[i % len(DASHES)])
            t = self.legend.create_text(x + 34, mid, text=name, anchor="w", fill=c["text"], font="SGSmall")
            end = self.legend.bbox(t)[2]
            if x and end > width:  # no room left on this line: move the entry to the next one
                end, x, mid = end - x, 0, mid + line
                self.legend.coords(t, 34, mid)
                self.legend.coords(self.legend.find_all()[-2], 0, mid, 28, mid)
            x = end + 18
        self.legend.configure(height=mid + theme.px(11))
        top = max((max(v) for _n, v, _d in series if v), default=0)
        count = max((len(v) for _n, v, _d in series), default=0)
        if not top or count < 2:
            cv.create_text(width / 2, height / 2, text=tx("chart_empty"), fill=c["muted"], font="SG")
            return
        label = cv.create_text(0, 0, text=num(top), font="SGSmall", anchor="w")
        left = cv.bbox(label)[2] - cv.bbox(label)[0] + 14
        cv.delete(label)
        right, up, down = width - 12, 12, height - theme.px(24)
        for k in (0, 0.5, 1):
            y = down - (down - up) * k
            cv.create_line(left, y, right, y, fill=c["line"])
            cv.create_text(left - 6, y, text=num(round(top * k)), anchor="e", fill=c["muted"], font="SGSmall")
        for i, (_name, values, days) in enumerate(series):
            if len(values) < 2:
                continue
            step = (right - left) / (count - 1)
            start = count - len(values)
            pts = [p for j, v in enumerate(values) for p in (left + step * (start + j), down - (down - up) * v / top)]
            cv.create_line(*pts, fill=c["series"][i % len(c["series"])], width=2, dash=DASHES[i % len(DASHES)])
        days = max((d for _n, _v, d in series), key=len)
        for day, at, anchor in ((days[0], left, "w"), (days[-1], right, "e")):
            cv.create_text(at, height - theme.px(10), text=f"{dt.date.fromisoformat(day):%d.%m}", anchor=anchor,
                           fill=c["muted"], font="SGSmall")

