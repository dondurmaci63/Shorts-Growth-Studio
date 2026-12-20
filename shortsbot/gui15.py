"""v1.5 screens: sidebar navigation, toasts, detailed Analytics, Account management, Inbox, Drive storage,
settings sub-tabs and the one-click Best settings.

A mixin for gui.App (like gui14). Nothing here blocks the window: network work runs in threads and the
result comes back with after().
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import statistics
import queue
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import messagebox

import customtkinter as ctk

from . import account, advisor, brain, charts, config, db, drive, inbox, storage
from .gui14 import APP_NAME, Studio14, open_path
from .i18n import LANGUAGE_NAMES_EN, num, pct

log = logging.getLogger("shortsbot")
MUTED = ("#5F6368", "#9AA0A6")
ACCENT2 = "#FF4D9D"
VIVID = ["#7C4DFF", "#FF4D9D", "#22D3EE", "#FFB020", "#34D399", "#F97316", "#60A5FA", "#E879F9"]

# sidebar: (tab key, icon); None = a gap with a small heading
NAV = [("g_create", None), ("tab_dashboard", "🏠"), ("tab_videos", "🎞"), ("tab_calendar", "🗓"),
       ("tab_analytics", "📈"),
       ("g_manage", None), ("tab_account", "💼"), ("tab_inbox", "✉"), ("tab_comments", "💬"),
       ("g_ideas", None), ("tab_trends", "🔥"), ("tab_reports", "🧠"), ("tab_topics", "📝"),
       ("g_setup", None), ("tab_channels", "📺"), ("tab_settings", "⚙"), ("tab_logs", "📜")]

# settings sub-tabs: page key -> section keys shown on it
CHANNEL_PAGES = [("cp_channel", ["sec_content", "sec_profile"]), ("cp_voice", ["sec_host"]),
                 ("cp_look", ["sec_style", "sec_captions"]), ("cp_video", ["sec_video"]),
                 ("cp_publish", ["sec_publish", "sec_long", "sec_news", "sec_platforms"]),
                 ("cp_quality", ["sec_quality", "sec_policy"]),
                 ("cp_community", ["sec_community", "sec_comments14"]), ("cp_account", ["sec_account15"])]
SETTINGS_PAGES = [("sp_general", ["sec_interface", "sec_background", "sec_updates", "sec_versions"]),
                  ("sp_ai", ["sec_ai"]), ("sp_media", ["sec_stock", "sec_media"]),
                  ("sp_accounts", ["sec_google", "sec_drive", "sec_platform_keys"]),
                  ("sp_notify", ["sec_notify", "sec_web"]), ("sp_engine", ["sec_engine", "sec_eco"])]


# ====================================================================== widgets
class NavView(ctk.CTkFrame):
    """Left sidebar + page area; the same calls as CTkTabview (add / tab / set / get)."""

    def __init__(self, master, app, **kw):
        super().__init__(master, fg_color="transparent", **kw)
        self.app = app
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.side = ctk.CTkScrollableFrame(self, width=196, fg_color=app.card_color, corner_radius=18)
        self.side.grid(row=0, column=0, sticky="ns", padx=(0, 8))
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.grid(row=0, column=1, sticky="nsew")
        self.pages: dict[str, ctk.CTkFrame] = {}
        self.buttons: dict[str, ctk.CTkButton] = {}
        self.labels: dict[str, str] = {}
        self.current = ""
        self.on_change = None
        self._anim = None

    def heading(self, text: str) -> None:
        ctk.CTkLabel(self.side, text=text.upper(), text_color=MUTED, anchor="w",
                     font=ctk.CTkFont(size=10, weight="bold")).pack(fill="x", padx=14, pady=(12, 2))

    def add(self, name: str, icon: str = "") -> ctk.CTkFrame:
        page = ctk.CTkFrame(self.body, fg_color="transparent")
        self.pages[name] = page
        self.labels[name] = f"{icon}  {name}" if icon else name
        b = ctk.CTkButton(self.side, text=self.labels[name], anchor="w", height=38, corner_radius=12,
                          fg_color="transparent", hover_color=self.app.hover_color, text_color=("#1F2430", "#DCE1F2"),
                          font=ctk.CTkFont(size=13), command=lambda n=name: self.set(n))
        b.pack(fill="x", padx=8, pady=1)
        self.buttons[name] = b
        if not self.current:
            self.set(name, animate=False)
        return page

    def tab(self, name: str) -> ctk.CTkFrame:
        return self.pages[name]

    def get(self) -> str:
        return self.current

    def badge(self, name: str, n: int) -> None:
        b = self.buttons.get(name)
        if b is not None:
            b.configure(text=self.labels[name] + (f"   ● {n}" if n else ""))

    def set(self, name: str, animate: bool = True) -> None:
        if name not in self.pages or name == self.current:
            return
        old = self.pages.get(self.current)
        if old is not None:
            old.place_forget()
            self.buttons[self.current].configure(fg_color="transparent", font=ctk.CTkFont(size=13),
                                                 text_color=("#1F2430", "#DCE1F2"))
        self.current = name
        self.buttons[name].configure(fg_color=self.app.accent, text_color="#FFFFFF",
                                     font=ctk.CTkFont(size=13, weight="bold"))
        page = self.pages[name]
        if self._anim:
            self.after_cancel(self._anim)
            self._anim = None
        if animate and self.app.cfg["ui"].get("animations", True):
            steps = [36, 22, 12, 6, 2, 0]

            def slide(i=0):
                page.place(relx=0, rely=0, relwidth=1, relheight=1, x=steps[i])
                if i + 1 < len(steps):
                    self._anim = self.after(14, lambda: slide(i + 1))
                else:
                    self._anim = None
            slide()
        else:
            page.place(relx=0, rely=0, relwidth=1, relheight=1)
        if self.on_change:
            self.on_change(name)


class Pager:
    """Settings split into sub-tabs. Form code keeps calling _section / _form_field as before."""

    def __init__(self, app, host, pages: list[tuple[str, list[str]]]):
        self.app = app
        self.sections = {sec: key for key, secs in pages for sec in secs}
        self.labels = {key: app.tr(key) for key, _ in pages}
        top = ctk.CTkFrame(host, fg_color="transparent")
        top.pack(fill="x", padx=6, pady=(6, 2))
        self.seg = ctk.CTkSegmentedButton(top, values=list(self.labels.values()), command=self._show,
                                          selected_color=app.accent, selected_hover_color=app.accent_hover,
                                          font=ctk.CTkFont(size=13, weight="bold"), height=34)
        self.seg.pack(side="left")
        self.area = ctk.CTkFrame(host, fg_color="transparent")
        self.area.pack(fill="both", expand=True)
        self.footer = ctk.CTkFrame(host, fg_color="transparent")
        self.footer.pack(fill="x", padx=8, pady=(4, 8))
        self.frames: dict[str, ctk.CTkScrollableFrame] = {}
        for key, _ in pages:
            f = ctk.CTkScrollableFrame(self.area, fg_color="transparent")
            f.grid_columnconfigure(0, minsize=360)
            f.grid_columnconfigure(1, weight=1)
            self.frames[key] = f
        self.key = pages[0][0]
        self.cur = self.frames[self.key]
        self._show(self.labels[self.key])

    def _show(self, label: str) -> None:
        key = next(k for k, v in self.labels.items() if v == label)
        for f in self.frames.values():
            f.pack_forget()
        self.frames[key].pack(fill="both", expand=True)
        self.seg.set(label)

    def switch_for(self, title: str) -> None:
        for sec, key in self.sections.items():
            if self.app.tr(sec) and self.app.tr(sec) in title:
                self.cur = self.frames[key]
                return

    def open(self, key: str) -> None:
        if key in self.labels:
            self._show(self.labels[key])


# ====================================================================== mixin
class Studio15(Studio14):
    # ------------------------------------------------------------ look & feel helpers
    def chart_theme(self) -> dict:
        dark = ctk.get_appearance_mode() == "Dark"
        bg = self.chart_bg
        return {"bg": bg, "fg": "#E8EAED" if dark else "#202124", "muted": "#9AA0A6" if dark else "#6B7280",
                "grid": charts.mix(bg, "#FFFFFF" if dark else "#000000", 0.07),
                "grid2": charts.mix(bg, "#FFFFFF" if dark else "#000000", 0.3),
                "accent": self.accent, "accent2": ACCENT2}

    def _canvas(self, parent, height=220):
        c = tk.Canvas(parent, bg=self.chart_bg, highlightthickness=0, height=height)
        c.pack(fill="both", expand=True, padx=10, pady=(4, 10))
        return charts.Chart(c, self.chart_theme(), animate=self.cfg["ui"].get("animations", True))

    def toast(self, text: str, actions: list | None = None, seconds: float = 6, kind: str = "ok") -> None:
        """A small card that slides in at the bottom right and goes away by itself."""
        color = {"ok": self.accent, "warn": "#F59E0B", "error": "#EF4444"}.get(kind, self.accent)
        for old in getattr(self, "_toasts_open", []):
            try:
                old.destroy()
            except tk.TclError:
                pass
        card = ctk.CTkFrame(self, fg_color=self.card_color, corner_radius=16, border_width=2, border_color=color)
        ctk.CTkLabel(card, text=text, wraplength=360, justify="left", anchor="w",
                     font=ctk.CTkFont(size=13)).pack(side="left", padx=(14, 8), pady=12)
        for label, fn in actions or []:
            ctk.CTkButton(card, text=label, width=90, height=30, fg_color=color,
                          command=lambda f=fn: (card.destroy(), f())).pack(side="left", padx=(0, 8))
        ctk.CTkButton(card, text="✕", width=28, height=28, fg_color="transparent", hover_color=self.hover_color,
                      command=card.destroy).pack(side="left", padx=(0, 8))
        self._toasts_open = [card]
        ys = [60, 40, 26, 16, 10, 6] if self.cfg["ui"].get("animations", True) else [6]

        def slide(i=0):
            if not card.winfo_exists():
                return
            card.place(relx=1.0, rely=1.0, anchor="se", x=-18, y=-18 + ys[i] - 6)
            if i + 1 < len(ys):
                self.after(16, lambda: slide(i + 1))
        slide()
        self.after(int(seconds * 1000), lambda: card.winfo_exists() and card.destroy())

    def _count_up(self, label, value: float | None, fmt) -> None:
        """Numbers roll up to their new value (only when they change)."""
        if value is None:
            label.configure(text="–")
            return
        old = getattr(label, "_value", None)
        label._value = value
        if old is None or old == value or not self.cfg["ui"].get("animations", True):
            label.configure(text=fmt(value))
            return
        steps = 12

        def step(i=1):
            if not label.winfo_exists():
                return
            v = old + (value - old) * charts.ease(i / steps)
            label.configure(text=fmt(round(v) if float(value).is_integer() else v))
            if i < steps:
                self.after(25, lambda: step(i + 1))
        step()

    # --- thread-safe UI calls: workers queue callables, the Tk thread runs them
    def _ui(self, fn):
        q = getattr(self, "_ui_q", None)
        if q is None:
            return
        q.put(fn)

    def _ui_pump(self):
        q = self._ui_q
        for _ in range(50):
            try:
                fn = q.get_nowait()
            except queue.Empty:
                break
            try:
                fn()
            except Exception as e:  # noqa: BLE001
                log.info("ui: %s", e)
        try:
            self.after(60, self._ui_pump)
        except tk.TclError:
            pass

    def _glow_tick(self):
        """The thin gradient line under the header moves while a job runs."""
        c = getattr(self, "glow", None)
        if c is None or not c.winfo_exists():
            return
        w = max(c.winfo_width(), 10)
        busy = self.engine.busy
        self._glow_x = (getattr(self, "_glow_x", 0) + 18) % (w + 300)
        c.delete("all")
        c.create_rectangle(0, 0, w, 4, fill=charts.mix(self.accent, self.chart_bg, 0.55), width=0)
        if busy:
            x = self._glow_x - 300
            for i, col in enumerate((self.accent, ACCENT2, "#22D3EE")):
                c.create_rectangle(x + i * 100, 0, x + (i + 1) * 100, 4, fill=col, width=0)
        else:
            third = w / 3
            for i, col in enumerate((self.accent, ACCENT2, "#22D3EE")):
                c.create_rectangle(i * third, 0, (i + 1) * third, 4, fill=charts.mix(col, self.chart_bg, 0.35), width=0)
        self.after(40 if busy else 1500, self._glow_tick)

    # ------------------------------------------------------------ poll hook
    def _poll15(self):
        while self.engine.toasts:
            text = self.engine.toasts.pop(0)
            if self.state() in ("iconic", "withdrawn") and getattr(self, "_tray", None) is not None:
                try:
                    self._tray.notify(text, APP_NAME)
                except Exception:  # noqa: BLE001
                    pass
            else:
                self.toast(text, seconds=8)
        self._poll15_n = getattr(self, "_poll15_n", 0) + 1
        if self._poll15_n % 20 == 1 and isinstance(self.tabs, NavView):
            try:
                d = self.d
                self.tabs.badge(self.tab_names["tab_inbox"], account.inbox_counts(d).get("important", 0))
                self.tabs.badge(self.tab_names["tab_account"], len(account.open_alerts(d)))
                self.tabs.badge(self.tab_names["tab_videos"],
                                d.one("SELECT COUNT(*) n FROM videos WHERE status='review'")["n"])
            except Exception as e:  # noqa: BLE001
                log.debug("badges: %s", e)

    # ------------------------------------------------------------ dashboard: today card
    def _refresh_morning15(self):
        latest = self.d.kv_get("morning_latest") or {}
        if latest.get("body") and time.time() - latest.get("at", 0) < 20 * 3600:
            body = latest["body"]
        else:
            _title, body = account.morning(self.cfg, self.ch, self.d, self.L)
        self.dash_report.delete("1.0", "end")
        self.dash_report.insert("1.0", body)

    # ============================================================ analytics (detailed)
    def _build_analytics(self, tab):
        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.pack(fill="x", padx=4, pady=(2, 4))
        self.an_view = ctk.CTkSegmentedButton(top, values=[self.tr("an_overview"), self.tr("an_details")],
                                              command=lambda v: self._an_show(v), height=32,
                                              font=ctk.CTkFont(size=13, weight="bold"))
        self.an_view.pack(side="left")
        self.an_period = ctk.CTkSegmentedButton(top, values=["7", "30", "90"], width=150,
                                                command=lambda _v: self._refresh_analytics15())
        self.an_period.set("30")
        self.an_period.pack(side="right")
        ctk.CTkLabel(top, text=self.tr("an_days"), text_color=MUTED).pack(side="right", padx=6)
        self.an_over = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        self.an_det = ctk.CTkFrame(tab, fg_color="transparent")
        Studio14._build_analytics(self, self.an_det)
        o = self.an_over
        o.grid_columnconfigure((0, 1), weight=1, uniform="an")
        # KPI strip
        strip = ctk.CTkFrame(o, fg_color="transparent")
        strip.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.an_kpi = {}
        for i, (key, icon, color) in enumerate([("views", "👁", VIVID[0]), ("per_video", "🎯", VIVID[1]),
                                                ("retention", "⏱", VIVID[2]), ("likes", "❤", VIVID[3]),
                                                ("subs", "👥", VIVID[4]), ("videos", "📤", VIVID[5])]):
            strip.grid_columnconfigure(i, weight=1, uniform="k")
            c = ctk.CTkFrame(strip, fg_color=self.card_color, corner_radius=16)
            c.grid(row=0, column=i, sticky="ew", padx=4, pady=4)
            ctk.CTkLabel(c, text=f"{icon}  {self.tr('ak_' + key)}", text_color=MUTED,
                         font=ctk.CTkFont(size=11)).pack(anchor="w", padx=12, pady=(8, 0))
            v = ctk.CTkLabel(c, text="–", font=ctk.CTkFont(size=22, weight="bold"), text_color=color)
            v.pack(anchor="w", padx=12)
            delta = ctk.CTkLabel(c, text="", font=ctk.CTkFont(size=11), text_color=MUTED)
            delta.pack(anchor="w", padx=12)
            spark = tk.Canvas(c, width=150, height=28, bg=self.card_color[1] if ctk.get_appearance_mode() == "Dark"
                              else self.card_color[0], highlightthickness=0)
            spark.pack(anchor="w", padx=10, pady=(0, 8))
            self.an_kpi[key] = (v, delta, spark, color)
        cards = [("views_daily", 1, 0, 2, 260), ("per_video", 2, 0, 1, 230), ("heatmap", 2, 1, 1, 230),
                 ("formats", 3, 0, 1, 230), ("retention_mix", 3, 1, 1, 230), ("scatter", 4, 0, 1, 240),
                 ("subs_videos", 4, 1, 1, 240)]
        self.an_charts = {}
        for key, row, col, span, h in cards:
            card = self._card(o, self.tr("ac_" + key), row=row, column=col, columnspan=span, sticky="nsew",
                              padx=4, pady=4)
            self.an_charts[key] = self._canvas(card, h)
        tcard = self._card(o, "🏆 " + self.tr("ac_top"), row=5, column=0, sticky="nsew", padx=4, pady=4)
        self.an_top = self._tree(tcard, [("n", "#", 36), ("title", self.tr("col_title"), 300),
                                         ("views", self.tr("col_views"), 70), ("vph", self.tr("col_vph"), 70),
                                         ("ret", self.tr("col_ret"), 70), ("like", "❤ %", 60),
                                         ("subs", self.tr("col_subs"), 60)], height=10)
        self.an_top.bind("<Double-1>", lambda e: self._open_video(self.an_top))
        icard = self._card(o, "💡 " + self.tr("ac_insights"), row=5, column=1, sticky="nsew", padx=4, pady=4)
        self.an_insights = ctk.CTkTextbox(icard, wrap="word", fg_color="transparent", font=ctk.CTkFont(size=13),
                                          height=260)
        self.an_insights.pack(fill="both", expand=True, padx=8, pady=8)
        self._an_show(self.tr("an_overview"))

    def _an_show(self, label):
        self.an_view.set(label)
        if label == self.tr("an_overview"):
            self.an_det.pack_forget()
            self.an_over.pack(fill="both", expand=True)
            self._refresh_analytics15()
        else:
            self.an_over.pack_forget()
            self.an_det.pack(fill="both", expand=True)
            Studio14._refresh_analytics(self)

    def _refresh_analytics(self):
        if getattr(self, "an_view", None) is not None and self.an_view.get() == self.tr("an_details"):
            Studio14._refresh_analytics(self)
        else:
            self._refresh_analytics15()

    def _refresh_analytics15(self):
        d, L, th = self.d, self.L, self.chart_theme()
        days = int(self.an_period.get() or 30)
        nodata = self.tr("an_nodata")
        fmt_n = lambda v: num(v, L, short=True)  # noqa: E731
        fmt_p = lambda v: pct(v, L)  # noqa: E731
        daily = account.daily_views(d, days * 2)
        cur, prev = daily[-days:], daily[:-days]
        rows = brain.performance_table(d, days)
        rows_prev = [r for r in brain.performance_table(d, days * 2) if r not in rows]
        withv = [r for r in rows if r.get("views") is not None]

        def kpi(key, value, old, fmt, spark):
            v, delta, canvas, color = self.an_kpi[key]
            self._count_up(v, value, fmt)
            if value is not None and old:
                ch = 100 * (value - old) / old
                delta.configure(text=("▲ " if ch >= 0 else "▼ ") + f"{abs(ch):.0f}% " + self.tr("an_vs_prev"),
                                text_color="#34D399" if ch >= 0 else "#F87171")
            else:
                delta.configure(text="")
            charts.sparkline(canvas, spark, color, canvas.cget("bg"))
        v_now, v_old = sum(x for _, x in cur), sum(x for _, x in prev)
        kpi("views", v_now, v_old, fmt_n, [x for _, x in cur])
        per = statistics.median([r["views"] or 0 for r in withv]) if withv else None
        per_old = [r["views"] or 0 for r in rows_prev if r.get("views") is not None]
        kpi("per_video", per, statistics.median(per_old) if per_old else None, fmt_n,
            [r["views"] or 0 for r in reversed(withv)][-20:])
        rets = [r["avg_view_pct"] for r in withv if r.get("avg_view_pct")]
        rets_old = [r["avg_view_pct"] for r in rows_prev if r.get("avg_view_pct")]
        kpi("retention", statistics.mean(rets) if rets else None, statistics.mean(rets_old) if rets_old else None,
            fmt_p, [r["avg_view_pct"] or 0 for r in reversed(withv)][-20:])
        likes = [r["like_rate_pct"] for r in withv if r.get("like_rate_pct") is not None]
        kpi("likes", statistics.mean(likes) if likes else None, None, lambda v: f"{v:.1f}%",
            [r.get("like_rate_pct") or 0 for r in reversed(withv)][-20:])
        subs = [v for _, v in account.subs_series(d, days)]
        known = [v for v in subs if v is not None]
        gained = sum((r.get("subs_gained") or 0) for r in withv) or (known[-1] - known[0] if len(known) > 1 else None)
        kpi("subs", gained, None, lambda v: ("+" if v >= 0 else "") + num(v, L, True),
            [v or 0 for v in subs])
        kpi("videos", len(rows), len(rows_prev) or None, lambda v: num(v, L),
            [sum(1 for r in rows if dt.date.fromtimestamp(r["live_at"]).isoformat() == day) for day, _ in cur])

        # big daily chart: views + 7-day average
        labels = [f"{day[8:10]}.{day[5:7]}" for day, _ in cur]
        vals = [x for _, x in cur]
        avg7 = [sum(vals[max(0, i - 6):i + 1]) / len(vals[max(0, i - 6):i + 1]) for i in range(len(vals))]
        self.an_charts["views_daily"].show(*charts.area(labels, [(self.tr("col_views"), vals, self.accent),
                                                                (self.tr("an_avg7"), avg7, "#22D3EE")], th, fmt_n, nodata))
        last = list(reversed(withv))[-24:]
        self.an_charts["per_video"].show(*charts.bars([f"#{i + 1}" for i in range(len(last))],
                                                      [r["views"] or 0 for r in last], th, fmt_n, nodata))
        # heatmap weekday x hour (views per hour of videos published then)
        zone = config.zone(self.ch.get("timezone"))
        grid: list[list[list[float]]] = [[[] for _ in range(24)] for _ in range(7)]
        for r in brain.performance_table(d, max(days, 60)):
            if r.get("views") is None:
                continue
            t0 = dt.datetime.fromtimestamp(r["live_at"], zone)
            grid[t0.weekday()][t0.hour].append(r["views_per_hour"])
        matrix = [[(sum(c) / len(c)) if c else None for c in row] for row in grid]
        days_lbl = [self.tr("day_" + k)[:3] for k in ("mon", "tue", "wed", "thu", "fri", "sat", "sun")]
        self.an_charts["heatmap"].show(*charts.heatmap(days_lbl, [f"{h:02d}" for h in range(24)], matrix, th,
                                                       lambda v: num(v, L, True) + "/h", nodata))
        from . import analytics
        comp = analytics.compare(d, "format")[:8]
        self.an_charts["formats"].show(*charts.bars([c["group"] or "–" for c in comp],
                                                    [c["median_vph"] or 0 for c in comp], th,
                                                    lambda v: num(v, L, True) + "/h", nodata, colors=VIVID,
                                                    horizontal=True))
        buckets = [("<30%", 0, 30), ("30–50%", 30, 50), ("50–70%", 50, 70), ("70–90%", 70, 90), ("90%+", 90, 1000)]
        parts = [(lab, sum(1 for x in rets if lo <= x < hi), VIVID[i]) for i, (lab, lo, hi) in enumerate(buckets)]
        self.an_charts["retention_mix"].show(*charts.donut(parts, th, fmt_p(statistics.mean(rets)) if rets else "–",
                                                           nodata))
        pts = [(r["avg_view_pct"], r["views"] or 0, r["title"] or "") for r in withv if r.get("avg_view_pct")]
        self.an_charts["scatter"].show(*charts.scatter(pts, th, self.tr("col_ret"), self.tr("col_views"),
                                                       fmt_p, fmt_n, nodata))
        top_subs = sorted([r for r in withv if r.get("subs_gained")], key=lambda r: -(r["subs_gained"] or 0))[:8]
        self.an_charts["subs_videos"].show(*charts.bars([(r["title"] or "")[:30] for r in top_subs],
                                                        [r["subs_gained"] for r in top_subs], th,
                                                        lambda v: "+" + num(v, L), nodata, colors=VIVID[2:] + VIVID[:2],
                                                        horizontal=True))
        best = sorted(withv, key=lambda r: -(r["views"] or 0))[:30]
        self._fill(self.an_top, [(f"t{i}:{r['youtube_id']}", (i + 1, r["title"], fmt_n(r["views"]),
                                                             fmt_n(r["views_per_hour"]),
                                                             fmt_p(r["avg_view_pct"]) if r.get("avg_view_pct") else "–",
                                                             f"{r['like_rate_pct']:.1f}" if r.get("like_rate_pct") is not None else "–",
                                                             num(r.get("subs_gained"), L)))
                                 for i, r in enumerate(best)])
        self.an_insights.delete("1.0", "end")
        self.an_insights.insert("1.0", "\n\n".join(self._insights(rows, withv, comp, matrix, days_lbl, v_now, v_old)))

    def _insights(self, rows, withv, comp, matrix, days_lbl, v_now, v_old) -> list[str]:
        tr, L = self.tr, self.L
        out = []
        if len(withv) < 3:
            return ["📭 " + tr("in_few")]
        if v_old:
            ch = 100 * (v_now - v_old) / v_old
            out.append(("📈 " if ch >= 0 else "📉 ") + tr("in_trend").format(p=f"{abs(ch):.0f}%",
                                                                             dir=tr("in_up") if ch >= 0 else tr("in_down")))
        if comp and len(comp) > 1 and comp[0].get("median_vph"):
            out.append("🏆 " + tr("in_format").format(name=comp[0]["group"], x=f"{comp[0]['median_vph'] / max(comp[-1]['median_vph'] or 1, 1):.1f}"))
        cells = [(v, i, j) for i, row in enumerate(matrix) for j, v in enumerate(row) if v]
        if len(cells) >= 4:
            v, i, j = max(cells)
            out.append("⏰ " + tr("in_time").format(day=days_lbl[i], hour=f"{j:02d}:00"))
        rets = [r["avg_view_pct"] for r in withv if r.get("avg_view_pct")]
        if rets:
            m = statistics.mean(rets)
            out.append("⏱ " + tr("in_ret_good" if m >= 70 else "in_ret_bad").format(p=pct(m, L)))
        if withv:
            top = max(withv, key=lambda r: r["views"] or 0)
            out.append("⭐ " + tr("in_best").format(title=(top["title"] or "")[:60], v=num(top["views"], L, True)))
        weak = account.refresh_candidates(self.d)
        if weak:
            out.append("🔄 " + tr("in_refresh").format(n=len(weak)))
        return out

    # ============================================================ account management
    def _build_account(self, tab):
        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.pack(fill="x", padx=4, pady=(2, 4))
        names = ["acp_today", "acp_growth", "acp_fans", "acp_sponsor", "acp_brand", "acp_security"]
        self.acc_pages = {self.tr(k): k for k in names}
        self.acc_seg = ctk.CTkSegmentedButton(top, values=list(self.acc_pages), height=32,
                                              font=ctk.CTkFont(size=13, weight="bold"),
                                              command=lambda v: self._acc_show(v))
        self.acc_seg.pack(side="left")
        self._btn(top, "⚡ " + self.tr("acc_run_now"), self._acc_run_now).pack(side="right")
        self.acc_frames = {}
        for k in names:
            f = ctk.CTkFrame(tab, fg_color="transparent")
            self.acc_frames[k] = f
            getattr(self, "_acc_build_" + k.split("_", 1)[1])(f)
        self._acc_show(self.tr("acp_today"))

    def _acc_show(self, label):
        self.acc_seg.set(label)
        key = self.acc_pages[label]
        for k, f in self.acc_frames.items():
            if k == key:
                f.pack(fill="both", expand=True)
            else:
                f.pack_forget()
        self._refresh_account15()

    def _acc_run_now(self):
        d = self.d
        for k in ("refresh_week", "community_week", "account_at"):
            d.kv_set(k, None)
        self.engine.submit(self.ch["id"], "account")
        self.engine.submit(self.ch["id"], "morning")
        self.toast("⚡ " + self.tr("acc_started"))

    # --- today
    def _acc_build_today(self, f):
        f.grid_columnconfigure((0, 1), weight=1, uniform="t")
        f.grid_rowconfigure(0, weight=1)
        m = self._card(f, "☀ " + self.tr("mo_card"), row=0, column=0, sticky="nsew", padx=4, pady=4)
        self.acc_morning = ctk.CTkTextbox(m, wrap="word", fg_color="transparent", font=ctk.CTkFont(size=14))
        self.acc_morning.pack(fill="both", expand=True, padx=8, pady=8)
        a = self._card(f, "🚨 " + self.tr("al_title"), row=0, column=1, sticky="nsew", padx=4, pady=4)
        self.acc_alerts = self._tree(a, [("lvl", "", 40), ("title", self.tr("col_title"), 330),
                                         ("date", self.tr("col_date"), 90)], height=12)
        self.acc_alerts.bind("<<TreeviewSelect>>", lambda e: self._alert_detail())
        self.acc_alert_text = ctk.CTkLabel(a, text="", wraplength=520, justify="left", anchor="w", text_color=MUTED)
        self.acc_alert_text.pack(fill="x", padx=12)
        bar = ctk.CTkFrame(a, fg_color="transparent")
        bar.pack(fill="x", padx=8, pady=(4, 10))
        self._btn(bar, "↗ " + self.tr("open"), self._alert_open).pack(side="left", padx=3)
        ctk.CTkButton(bar, text="✓ " + self.tr("al_done"), fg_color="#444", command=self._alert_done).pack(side="left", padx=3)
        ctk.CTkLabel(bar, text=self.tr("al_hint"), text_color=MUTED, font=ctk.CTkFont(size=11),
                     wraplength=360, justify="left").pack(side="left", padx=8)

    def _alert_sel(self):
        sel = self.acc_alerts.selection()
        return self.d.one("SELECT * FROM alerts WHERE id=?", (int(sel[0]),)) if sel else None

    def _alert_detail(self):
        a = self._alert_sel()
        self.acc_alert_text.configure(text=(a or {}).get("detail") or "")

    def _alert_open(self):
        a = self._alert_sel()
        if a and a.get("link"):
            webbrowser.open(a["link"])
        elif a and a["kind"] == "mail":
            self.tabs.set(self.tab_names["tab_inbox"])

    def _alert_done(self):
        for s in self.acc_alerts.selection():
            self.d.execute("UPDATE alerts SET done=1 WHERE id=?", (int(s),))
        self._refresh_account15()

    # --- growth
    def _acc_build_growth(self, f):
        f.grid_columnconfigure(0, weight=3, uniform="split")
        f.grid_columnconfigure(1, weight=2, uniform="split")
        f.grid_rowconfigure(0, weight=1)
        left = self._card(f, "💡 " + self.tr("sg_title"), row=0, column=0, sticky="nsew", padx=4, pady=4)
        self.sg_tree = self._tree(left, [("kind", self.tr("cal_kind"), 110), ("title", self.tr("col_title"), 380),
                                         ("date", self.tr("col_date"), 90)], height=11)
        self.sg_tree.bind("<<TreeviewSelect>>", lambda e: self._sg_detail())
        self.sg_text = ctk.CTkTextbox(left, height=170, wrap="word")
        self.sg_text.pack(fill="x", padx=10, pady=(0, 4))
        bar = ctk.CTkFrame(left, fg_color="transparent")
        bar.pack(fill="x", padx=8, pady=(0, 10))
        self._btn(bar, "✓ " + self.tr("sg_apply"), self._sg_apply, primary=True).pack(side="left", padx=3)
        ctk.CTkButton(bar, text="📋 " + self.tr("copy"), fg_color="#444", command=self._sg_copy).pack(side="left", padx=3)
        ctk.CTkButton(bar, text="✗ " + self.tr("sg_dismiss"), fg_color="#444", command=self._sg_dismiss).pack(side="left", padx=3)
        ctk.CTkLabel(bar, text=self.tr("sg_hint"), text_color=MUTED, font=ctk.CTkFont(size=11), wraplength=380,
                     justify="left").pack(side="left", padx=8)
        right = self._card(f, "🗂 " + self.tr("pl_title"), row=0, column=1, sticky="nsew", padx=4, pady=4)
        self.pl_text = ctk.CTkTextbox(right, wrap="word", fg_color="transparent", font=ctk.CTkFont(size=13))
        self.pl_text.pack(fill="both", expand=True, padx=8, pady=8)

    def _sg_sel(self):
        sel = self.sg_tree.selection()
        return self.d.one("SELECT * FROM suggestions WHERE id=?", (int(sel[0]),)) if sel else None

    def _sg_detail(self):
        s = self._sg_sel()
        self.sg_text.delete("1.0", "end")
        if not s:
            return
        data = json.loads(s["data"])
        if s["kind"] == "refresh":
            text = (f"{self.tr('sg_old')}: {data.get('old_title')}  ({num(data.get('views'), self.L)} {self.tr('col_views')})\n"
                    f"{self.tr('sg_new')}: {data['title']}\n\n{data['description']}\n\n🏷 {', '.join(data['tags'])}\n\n"
                    f"💡 {data.get('why', '')}")
        else:
            text = account.community_text(data)
        self.sg_text.insert("1.0", text)

    def _sg_apply(self):
        s = self._sg_sel()
        if not s:
            return
        if s["kind"] != "refresh":
            self._sg_copy()
            self._open_community()
            self.d.execute("UPDATE suggestions SET status='applied' WHERE id=?", (s["id"],))
            self._refresh_account15()
            return
        if not messagebox.askyesno(self.tr("sg_apply"), self.tr("sg_confirm")):
            return
        ch, d = self.ch, self.d

        def work():
            from .engine import youtube_for
            account.apply_refresh(self.cfg, d, youtube_for(ch["id"]), s["id"])
            self._ui(lambda: self.toast("✓ " + self.tr("sg_applied")))
        self._bg(work)

    def _open_community(self):
        cid = (self.d.kv_get("channel") or {}).get("id") or ""
        webbrowser.open(f"https://www.youtube.com/channel/{cid}/community" if cid else "https://studio.youtube.com")

    def _sg_copy(self):
        self.clipboard_clear()
        self.clipboard_append(self.sg_text.get("1.0", "end").strip())
        self.toast("📋 " + self.tr("copied"), seconds=3)

    def _sg_dismiss(self):
        for sid in self.sg_tree.selection():
            self.d.execute("UPDATE suggestions SET status='dismissed' WHERE id=?", (int(sid),))
        self._refresh_account15()

    # --- fans
    def _acc_build_fans(self, f):
        f.grid_columnconfigure(0, weight=3, uniform="split")
        f.grid_columnconfigure(1, weight=2, uniform="split")
        f.grid_rowconfigure(0, weight=1)
        left = self._card(f, "⭐ " + self.tr("fan_title"), row=0, column=0, sticky="nsew", padx=4, pady=4)
        self.fan_tree = self._tree(left, [("name", self.tr("col_name"), 220), ("c", self.tr("col_comments"), 80),
                                          ("v", self.tr("tab_videos"), 70), ("l", self.tr("col_likes"), 70),
                                          ("last", self.tr("col_date"), 100)], height=14)
        bar = ctk.CTkFrame(left, fg_color="transparent")
        bar.pack(fill="x", padx=8, pady=(0, 10))
        self._btn(bar, "❤ " + self.tr("fan_thank"), self._fan_thank, primary=True).pack(side="left", padx=3)
        ctk.CTkLabel(bar, text=self.tr("fan_hint"), text_color=MUTED, font=ctk.CTkFont(size=11), wraplength=460,
                     justify="left").pack(side="left", padx=8)
        right = self._card(f, "🛡 " + self.tr("mod_title"), row=0, column=1, sticky="nsew", padx=4, pady=4)
        self.mod_text = ctk.CTkTextbox(right, wrap="word", fg_color="transparent", font=ctk.CTkFont(size=13))
        self.mod_text.pack(fill="both", expand=True, padx=8, pady=8)

    def _fan_thank(self):
        n = sum(account.thank_fan(self.ch, self.d, self.fan_tree.item(s)["values"][0])
                for s in self.fan_tree.selection())
        if n:
            self.toast("❤ " + self.tr("fan_thanked").format(n=n), actions=[(self.tr("tab_comments"),
                       lambda: self.tabs.set(self.tab_names["tab_comments"]))])

    # --- sponsor
    def _acc_build_sponsor(self, f):
        f.grid_columnconfigure((0, 1), weight=1, uniform="s")
        f.grid_rowconfigure(1, weight=1)
        r = self._card(f, "💰 " + self.tr("sp_title"), row=0, column=0, sticky="nsew", padx=4, pady=4)
        self.sp_lines = ctk.CTkLabel(r, text="", justify="left", anchor="w", font=ctk.CTkFont(size=14))
        self.sp_lines.pack(fill="x", padx=14, pady=8)
        ctk.CTkLabel(r, text=self.tr("sp_note"), text_color=MUTED, wraplength=520, justify="left",
                     font=ctk.CTkFont(size=11)).pack(anchor="w", padx=14, pady=(0, 10))
        k = self._card(f, "📄 " + self.tr("mk_title"), row=0, column=1, sticky="nsew", padx=4, pady=4)
        ctk.CTkLabel(k, text=self.tr("mk_hint"), wraplength=520, justify="left", text_color=MUTED).pack(
            anchor="w", padx=14, pady=(6, 4))
        row = ctk.CTkFrame(k, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=4)
        self.mk_email = ctk.CTkEntry(row, placeholder_text=self.tr("mk_contact"))
        self.mk_email.pack(side="left", fill="x", expand=True)
        self._btn(k, "📄 " + self.tr("mk_make"), self._make_media_kit, primary=True).pack(anchor="w", padx=12, pady=(4, 12))
        o = self._card(f, "✉ " + self.tr("sp_offers"), row=1, column=0, columnspan=2, sticky="nsew", padx=4, pady=4)
        self.sp_offers = self._tree(o, [("date", self.tr("col_date"), 90), ("name", self.tr("ib_from"), 180),
                                        ("title", self.tr("ib_subject"), 300), ("amount", self.tr("ib_amount"), 100),
                                        ("risk", "⚠", 40)], height=8)
        self.sp_offers.bind("<Double-1>", lambda e: self.tabs.set(self.tab_names["tab_inbox"]))

    def _make_media_kit(self):
        ch = self.ch
        email = self.mk_email.get().strip()
        if email != ch.get("business_email", ""):
            ch["business_email"] = email
            config.save(self.cfg)

        def work():
            path = account.media_kit(ch, db.for_channel(ch["id"]), self.L, email)
            if storage.enabled(self.cfg):
                try:
                    drive.upload_file(self.cfg, path, storage.parts(ch, "brand"))
                except Exception as e:  # noqa: BLE001
                    log.info("Drive: %s", e)
            self._ui(lambda: (open_path(str(path)), self.toast("📄 " + self.tr("mk_done"))))
        self._bg(work)

    # --- brand
    def _acc_build_brand(self, f):
        f.grid_columnconfigure(0, weight=3, uniform="split")
        f.grid_columnconfigure(1, weight=2, uniform="split")
        f.grid_rowconfigure(0, weight=1)
        left = self._card(f, "🎨 " + self.tr("br_title"), row=0, column=0, sticky="nsew", padx=4, pady=4)
        ctk.CTkLabel(left, text=self.tr("br_hint"), text_color=MUTED, wraplength=640, justify="left").pack(
            anchor="w", padx=14, pady=(4, 6))
        self.br_banner = ctk.CTkLabel(left, text=self.tr("br_empty"), height=200, fg_color=("gray85", "gray20"),
                                      corner_radius=12)
        self.br_banner.pack(fill="x", padx=12, pady=4)
        row = ctk.CTkFrame(left, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=6)
        self.br_avatar = ctk.CTkLabel(row, text="", width=130, height=130, fg_color=("gray85", "gray20"), corner_radius=65)
        self.br_avatar.pack(side="left")
        btns = ctk.CTkFrame(row, fg_color="transparent")
        btns.pack(side="left", padx=12, fill="x", expand=True)
        self.br_make_btn = self._btn(btns, "✨ " + self.tr("br_make"), self._brand_make, primary=True, height=38)
        self.br_make_btn.pack(anchor="w", pady=2)
        self._btn(btns, "⬆ " + self.tr("br_upload_banner"), self._brand_upload_banner).pack(anchor="w", pady=2)
        ctk.CTkButton(btns, text="🖼 " + self.tr("br_profile"), fg_color="#444", command=self._brand_profile).pack(anchor="w", pady=2)
        right = self._card(f, "📝 " + self.tr("br_desc"), row=0, column=1, sticky="nsew", padx=4, pady=4)
        self.br_desc = ctk.CTkTextbox(right, wrap="word", font=ctk.CTkFont(size=13))
        self.br_desc.pack(fill="both", expand=True, padx=8, pady=(8, 4))
        ctk.CTkLabel(right, text="🏷 " + self.tr("br_keywords"), anchor="w").pack(fill="x", padx=12)
        self.br_kw = ctk.CTkEntry(right)
        self.br_kw.pack(fill="x", padx=10, pady=(0, 6))
        self._btn(right, "⬆ " + self.tr("br_upload_desc"), self._brand_upload_desc, primary=True).pack(
            anchor="w", padx=10, pady=(0, 12))

    def _brand_preview(self):
        from PIL import Image
        bdir = config.channel_dir(self.ch["id"]) / "brand"
        b, a = bdir / "banner.jpg", bdir / "profile.png"
        if b.exists():
            img = Image.open(b)
            self._br_img = ctk.CTkImage(img, size=(560, 315))
            self.br_banner.configure(image=self._br_img, text="", height=315)
        if a.exists():
            self._av_img = ctk.CTkImage(Image.open(a), size=(130, 130))
            self.br_avatar.configure(image=self._av_img, text="")
        saved = self.d.kv_get("brand_text") or {}
        if saved and not self.br_desc.get("1.0", "end").strip():
            self.br_desc.insert("1.0", saved.get("description", ""))
            self.br_kw.delete(0, "end")
            self.br_kw.insert(0, ", ".join(saved.get("keywords") or []))

    def _brand_make(self):
        ch, cfg = self.ch, self.cfg
        self.br_make_btn.configure(state="disabled", text="⏳ " + self.tr("br_making"))

        def work():
            from . import brand, channelart
            current, thumb = "", (self.d.kv_get("channel") or {}).get("thumbnail", "")
            try:
                from .engine import is_connected, youtube_for
                if is_connected(ch["id"]):
                    current = youtube_for(ch["id"]).branding().get("description", "")
            except Exception as e:  # noqa: BLE001
                log.info("Branding read: %s", e)
            text = channelart.description(cfg, ch, current)
            logo = brand.logo_path(ch, thumb)
            n = len(ch.get("upload_times") or [])
            sched = self.tr("br_schedule").format(n=n) if n else ""
            channelart.banner(ch, text["tagline"], sched, logo)
            channelart.avatar(ch, logo if ch.get("brand_logo") else None)
            db.for_channel(ch["id"]).kv_set("brand_text", text)
            if storage.enabled(cfg):
                for p in ("banner.jpg", "profile.png"):
                    try:
                        drive.upload_file(cfg, config.channel_dir(ch["id"]) / "brand" / p, storage.parts(ch, "brand"))
                    except Exception as e:  # noqa: BLE001
                        log.info("Drive: %s", e)

            def done():
                self.br_make_btn.configure(state="normal", text="✨ " + self.tr("br_make"))
                self.br_desc.delete("1.0", "end")
                self.br_desc.insert("1.0", text["description"])
                self.br_kw.delete(0, "end")
                self.br_kw.insert(0, ", ".join(text["keywords"]))
                self._brand_preview()
                self.toast("🎨 " + self.tr("br_ready"))
            self._ui(done)
        threading.Thread(target=self._safe(work, lambda: self.br_make_btn.configure(
            state="normal", text="✨ " + self.tr("br_make"))), daemon=True).start()

    def _safe(self, fn, on_error=None):
        def run():
            try:
                fn()
            except Exception as e:  # noqa: BLE001
                msg = str(e)[:300]
                log.error("%s", msg)
                self._ui(lambda: (on_error and on_error(), self.toast("⚠ " + msg, kind="error", seconds=10)))
        return run

    def _brand_upload_banner(self):
        path = config.channel_dir(self.ch["id"]) / "brand" / "banner.jpg"
        if not path.exists():
            messagebox.showinfo(self.tr("br_title"), self.tr("br_make_first"))
            return
        if not messagebox.askyesno(self.tr("br_upload_banner"), self.tr("br_confirm_banner")):
            return
        ch = self.ch

        def work():
            from .engine import youtube_for
            from . import quota
            youtube_for(ch["id"]).upload_banner(path)
            quota.spend(units=100)
            self._ui(lambda: self.toast("✓ " + self.tr("br_banner_done")))
        threading.Thread(target=self._safe(work), daemon=True).start()

    def _brand_upload_desc(self):
        text = self.br_desc.get("1.0", "end").strip()
        if not text:
            return
        kws = [x.strip() for x in self.br_kw.get().split(",") if x.strip()]
        if not messagebox.askyesno(self.tr("br_upload_desc"), self.tr("br_confirm_desc")):
            return
        ch = self.ch

        def work():
            from . import channelart, quota
            from .engine import youtube_for
            youtube_for(ch["id"]).update_branding(description=text, keywords=channelart.keywords_text(kws))
            quota.spend(units=51)
            ch["description"] = text[:600]
            config.save(self.cfg)
            self._ui(lambda: self.toast("✓ " + self.tr("br_desc_done")))
        threading.Thread(target=self._safe(work), daemon=True).start()

    def _brand_profile(self):
        path = config.channel_dir(self.ch["id"]) / "brand" / "profile.png"
        if not path.exists():
            messagebox.showinfo(self.tr("br_title"), self.tr("br_make_first"))
            return
        open_path(str(path.parent))
        cid = (self.d.kv_get("channel") or {}).get("id") or ""
        from .channelart import STUDIO_IMAGES
        webbrowser.open(STUDIO_IMAGES.format(id=cid) if cid else "https://studio.youtube.com")
        self.toast("🖼 " + self.tr("br_profile_hint"), seconds=10)

    # --- security
    def _acc_build_security(self, f):
        c = self._card(f, "🔐 " + self.tr("sec_panel"), row=0, column=0, sticky="nsew", padx=4, pady=4)
        f.grid_columnconfigure(0, weight=1)
        f.grid_rowconfigure(0, weight=1)
        self.sec_tree = self._tree(c, [("name", self.tr("col_name"), 180), ("yt", "YouTube", 140),
                                       ("gm", "Gmail", 70), ("dr", "Drive", 70), ("pl", self.tr("an_platform"), 140),
                                       ("last", self.tr("sec_last_upload"), 110), ("al", "🚨", 50),
                                       ("ap", self.tr("autopilot"), 90)], height=10)
        self.sec_info = ctk.CTkLabel(c, text="", justify="left", anchor="w", wraplength=1100)
        self.sec_info.pack(fill="x", padx=12, pady=(0, 6))
        ctk.CTkLabel(c, text=self.tr("sec_tips"), text_color=MUTED, wraplength=1100, justify="left",
                     font=ctk.CTkFont(size=11)).pack(anchor="w", padx=12, pady=(0, 10))

    # --- refresh
    def _refresh_account15(self):
        if not hasattr(self, "acc_seg"):
            return
        d, L, ch = self.d, self.L, self.ch
        key = self.acc_pages.get(self.acc_seg.get(), "acp_today")
        if key == "acp_today":
            latest = d.kv_get("morning_latest") or {}
            body = latest.get("body") if time.time() - latest.get("at", 0) < 20 * 3600 else None
            body = body or account.morning(self.cfg, ch, d, L)[1]
            self.acc_morning.delete("1.0", "end")
            self.acc_morning.insert("1.0", body)
            icon = {"high": "🔴", "medium": "🟠", "info": "🔵"}
            self._fill(self.acc_alerts, [(str(a["id"]), (icon.get(a["level"], "•"), a["title"],
                                                         dt.datetime.fromtimestamp(a["created_at"]).strftime("%d.%m %H:%M")))
                                         for a in account.open_alerts(d)])
        elif key == "acp_growth":
            kinds = {"refresh": "🔄 " + self.tr("sg_refresh"), "community": "📣 " + self.tr("sg_community")}
            rows = []
            for s in d.query("SELECT * FROM suggestions WHERE status='pending' ORDER BY id DESC LIMIT 100"):
                data = json.loads(s["data"])
                title = data.get("title") if s["kind"] == "refresh" else (data.get("text") or "")[:90]
                rows.append((str(s["id"]), (kinds.get(s["kind"], s["kind"]), title,
                                            dt.datetime.fromtimestamp(s["created_at"]).strftime("%d.%m"))))
            self._fill(self.sg_tree, rows)
            pl = d.kv_get("pl_map") or {}
            text = (self.tr("pl_on") if ch.get("auto_playlists", True) else self.tr("pl_off")) + "\n\n"
            text += "\n".join(f"🗂 {name}" for name in pl) if pl else self.tr("pl_none")
            self.pl_text.delete("1.0", "end")
            self.pl_text.insert("1.0", text)
        elif key == "acp_fans":
            self._fill(self.fan_tree, [(f"f{i}", (r["author"], r["comments"], r["videos"], r["likes"],
                                                  (r["last"] or "")[:10])) for i, r in enumerate(account.top_fans(d))])
            m = {r["moderation"]: r["n"] for r in d.query(
                "SELECT moderation, COUNT(*) n FROM comments WHERE moderation IS NOT NULL GROUP BY moderation")}
            mode = ch.get("comment_moderation", "flag")
            self.mod_text.delete("1.0", "end")
            self.mod_text.insert("1.0", self.tr("mod_text").format(
                mode=self.tr("mod_" + mode), held=m.get("held", 0), flagged=m.get("flagged", 0)))
        elif key == "acp_sponsor":
            r = account.sponsor_rates(ch, d)
            lines = [f"{self.tr('mk_avg_views')}: {num(r['avg_views'], L)}  ({r['videos']} {self.tr('tab_videos').lower()})", ""]
            for k in ("integration", "dedicated", "bundle3", "long_mention"):
                lo, _mid, hi = r[k]
                lines.append(f"{self.tr('sp_' + k)}:   ${num(lo, 'en')} – ${num(hi, 'en')}")
            self.sp_lines.configure(text="\n".join(lines))
            if not self.mk_email.get() and ch.get("business_email"):
                self.mk_email.insert(0, ch["business_email"])
            rows = []
            for m in d.query("SELECT * FROM mails WHERE category IN ('sponsor','collab','business') "
                             "ORDER BY received_at DESC LIMIT 50"):
                offer = json.loads(m["offer"] or "{}")
                amount = f"{offer.get('amount'):g} {offer.get('currency', '')}" if offer.get("amount") else "–"
                rows.append((m["id"], (dt.datetime.fromtimestamp(m["received_at"]).strftime("%d.%m"),
                                       offer.get("brand") or m["from_name"], m["subject"], amount,
                                       "⚠" if m["risk"] else "")))
            self._fill(self.sp_offers, rows)
        elif key == "acp_brand":
            self._brand_preview()
        elif key == "acp_security":
            self._bg_rows(lambda: account.security(self.cfg), self._fill_security)

    def _bg_rows(self, fn, done):
        def work():
            try:
                rows = fn()
            except Exception as e:  # noqa: BLE001
                log.info("%s", e)
                return
            self._ui(lambda: done(rows))
        threading.Thread(target=work, daemon=True).start()

    def _fill_security(self, rows):
        names = {"ok": "✓ " + self.tr("connected"), "missing": "– " + self.tr("not_connected"),
                 "expired": "⚠ " + self.tr("sec_expired"), "no_refresh": "⚠ " + self.tr("sec_no_refresh"),
                 "broken": "⚠ ?"}
        out = []
        for r in rows:
            last = dt.datetime.fromtimestamp(r["last_upload"]).strftime("%d.%m %H:%M") if r["last_upload"] else "–"
            plat = ", ".join(f"{k} {'✓' if v else '⚠'}" for k, v in r["platforms"].items()) or "–"
            out.append((r["id"], (r["name"], names.get(r["youtube"], r["youtube"]), "✓" if r["gmail"] else "–",
                                  "✓" if r["drive"] else "–", plat, last, r["alerts"] or "",
                                  "✓" if r["autopilot"] else "–")))
        self._fill(self.sec_tree, out)
        if rows:
            used, limit = rows[0]["quota"]
            st = self.cfg.get("storage", {})
            self.sec_info.configure(text=f"📊 {self.tr('h_quota')}: {num(used, self.L)} / {num(limit, self.L)}   ·   "
                                         f"📁 Drive: {st.get('account_email') or self.tr('not_connected')}")

    # ============================================================ inbox
    def _build_inbox(self, tab):
        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.pack(fill="x", padx=4, pady=(2, 4))
        self.ib_filters = {self.tr("ib_f_" + k): k for k in ("important", "sponsor", "collab", "fan", "business",
                                                               "platform", "all", "spam")}
        self.ib_filter = ctk.CTkSegmentedButton(top, values=list(self.ib_filters), height=32,
                                                command=lambda _v: self._refresh_inbox15())
        self.ib_filter.set(self.tr("ib_f_important"))
        self.ib_filter.pack(side="left")
        self.ib_state = ctk.CTkLabel(top, text="", text_color=MUTED)
        self.ib_state.pack(side="right", padx=8)
        ctk.CTkButton(top, text="↻ " + self.tr("ib_check"), width=110, fg_color="#444",
                      command=lambda: self.engine.submit(self.ch["id"], "mail")).pack(side="right", padx=4)
        self._btn(top, "✉ " + self.tr("ib_connect"), self._inbox_connect, primary=True).pack(side="right", padx=4)
        body = ctk.CTkFrame(tab, fg_color="transparent")
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=3, uniform="split")
        body.grid_columnconfigure(1, weight=2, uniform="split")
        body.grid_rowconfigure(0, weight=1)
        left = self._card(body, row=0, column=0, sticky="nsew", padx=4, pady=4)
        self.ib_tree = self._tree(left, [("date", self.tr("col_date"), 80), ("name", self.tr("ib_from"), 130),
                                         ("title", self.tr("ib_subject"), 240), ("cat", self.tr("cm_category"), 85),
                                         ("p", "", 34)], height=20)
        self.ib_tree.bind("<<TreeviewSelect>>", lambda e: self._inbox_detail())
        self.ib_hint = ctk.CTkLabel(left, text=self.tr("ib_hint"), text_color=MUTED, wraplength=700, justify="left",
                                    font=ctk.CTkFont(size=11))
        self.ib_hint.pack(anchor="w", padx=12, pady=(0, 10))
        right = self._card(body, row=0, column=1, sticky="nsew", padx=4, pady=4)
        self.ib_head = ctk.CTkLabel(right, text="", justify="left", anchor="w", wraplength=480,
                                    font=ctk.CTkFont(size=14, weight="bold"))
        self.ib_head.pack(fill="x", padx=12, pady=(10, 2))
        self.ib_risk = ctk.CTkLabel(right, text="", justify="left", anchor="w", wraplength=480, text_color="#F87171",
                                    font=ctk.CTkFont(size=13, weight="bold"))
        self.ib_risk.pack(fill="x", padx=12)
        self.ib_offer = ctk.CTkLabel(right, text="", justify="left", anchor="w", wraplength=480)
        self.ib_offer.pack(fill="x", padx=12, pady=2)
        self.ib_body = ctk.CTkTextbox(right, wrap="word", height=170)
        self.ib_body.pack(fill="both", expand=True, padx=10, pady=4)
        ctk.CTkLabel(right, text="✍ " + self.tr("ib_draft"), anchor="w").pack(fill="x", padx=12)
        self.ib_draft = ctk.CTkTextbox(right, wrap="word", height=120)
        self.ib_draft.pack(fill="x", padx=10, pady=(0, 4))
        bar = ctk.CTkFrame(right, fg_color="transparent")
        bar.pack(fill="x", padx=8, pady=(0, 10))
        self._btn(bar, "↩ " + self.tr("ib_reply"), self._inbox_reply, primary=True).pack(side="left", padx=3)
        ctk.CTkButton(bar, text="↗ Gmail", width=80, fg_color="#444", command=self._inbox_open).pack(side="left", padx=3)
        ctk.CTkButton(bar, text="✓ " + self.tr("al_done"), width=90, fg_color="#444", command=self._inbox_done).pack(side="left", padx=3)

    def _inbox_connect(self):
        ch = self.ch

        def work():
            email = inbox.connect(ch["id"])
            ch["inbox_email"] = email
            config.save(self.cfg)
            self.engine.submit(ch["id"], "mail")
            self._ui(lambda: (self.toast("✉ " + self.tr("ib_connected").format(email=email)),
                                   self._refresh_inbox15()))
        threading.Thread(target=self._safe(work), daemon=True).start()

    def _inbox_sel(self):
        sel = self.ib_tree.selection()
        return self.d.one("SELECT * FROM mails WHERE id=?", (sel[0],)) if sel else None

    def _inbox_detail(self):
        m = self._inbox_sel()
        if not m:
            return
        if m["status"] == "new":
            self.d.execute("UPDATE mails SET status='seen' WHERE id=?", (m["id"],))
        self.ib_head.configure(text=f"{m['subject']}\n{m['from_name']} <{m['from_addr']}>")
        self.ib_risk.configure(text=("⚠ " + self.tr("ib_risk") + ": " + m["risk"]) if m["risk"] else "")
        offer = json.loads(m["offer"] or "{}")
        lines = []
        if m.get("summary"):
            lines.append("🧠 " + m["summary"])
        if offer.get("brand"):
            lines.append(f"🏷 {offer['brand']}" + (f"   💰 {offer['amount']:g} {offer.get('currency', '')}" if offer.get("amount") else ""))
        if offer.get("deliverables"):
            lines.append("📦 " + offer["deliverables"])
        if offer.get("deadline"):
            lines.append("⏰ " + offer["deadline"])
        self.ib_offer.configure(text="\n".join(lines))
        self.ib_body.delete("1.0", "end")
        self.ib_body.insert("1.0", m["body"] or m["snippet"] or "")
        self.ib_draft.delete("1.0", "end")
        self.ib_draft.insert("1.0", m["draft"] or "")

    def _inbox_reply(self):
        m = self._inbox_sel()
        if not m:
            return
        if m["risk"] and not messagebox.askyesno(self.tr("ib_risk"), self.tr("ib_risk_confirm")):
            return
        m["draft"] = self.ib_draft.get("1.0", "end").strip()
        self.d.execute("UPDATE mails SET draft=? WHERE id=?", (m["draft"], m["id"]))
        webbrowser.open(inbox.compose_link(m, self.ch.get("inbox_email", "")))

    def _inbox_open(self):
        m = self._inbox_sel()
        if m:
            webbrowser.open(inbox.open_link(m, self.ch.get("inbox_email", "")))

    def _inbox_done(self):
        for s in self.ib_tree.selection():
            self.d.execute("UPDATE mails SET status='done' WHERE id=?", (s,))
        self._refresh_inbox15()

    def _refresh_inbox15(self):
        if not hasattr(self, "ib_tree"):
            return
        d, ch = self.d, self.ch
        ok = inbox.token_path(ch["id"]).exists()
        self.ib_state.configure(text=("✓ " + (ch.get("inbox_email") or self.tr("connected"))) if ok
                                else self.tr("not_connected"))
        want = self.ib_filters.get(self.ib_filter.get(), "important")
        where = {"important": "priority>=2 AND status!='done'", "all": "category!='spam'",
                 "spam": "category='spam'"}.get(want, f"category='{want}'")
        cats = {k: self.tr("ib_c_" + k) for k in inbox.CATEGORIES}
        rows = []
        for m in d.query(f"SELECT * FROM mails WHERE analyzed=1 AND {where} ORDER BY received_at DESC LIMIT 300"):
            flag = "⚠" if m["risk"] else ("🔴" if m["priority"] >= 3 else ("🟠" if m["priority"] == 2 else ""))
            name = ("● " if m["status"] == "new" else "") + (m["from_name"] or m["from_addr"])
            rows.append((m["id"], (dt.datetime.fromtimestamp(m["received_at"]).strftime("%d.%m %H:%M"), name,
                                   m["subject"], cats.get(m["category"], m["category"]), flag)))
        self._fill(self.ib_tree, rows)
        self.ib_hint.configure(text=self.tr("ib_hint") if ok else self.tr("ib_setup"))

    # ============================================================ storage (Drive) settings
    def _storage_section(self, sf, f, r: int) -> int:
        st = self.cfg.setdefault("storage", {})
        self._section(sf, r, "📁 " + self.tr("sec_drive")); r += 1
        page = getattr(sf, "cur", sf)
        drow = ctk.CTkFrame(page, fg_color="transparent")
        drow.grid(row=r, column=0, columnspan=2, sticky="w", padx=8, pady=4)
        self._btn(drow, "📁 " + self.tr("st_pick_account"), self._drive_connect, primary=True).pack(side="left")
        ctk.CTkButton(drow, text="↗ " + self.tr("st_open_folder"), fg_color="#444", width=130,
                      command=self._drive_open).pack(side="left", padx=6)
        ctk.CTkButton(drow, text=self.tr("disconnect"), fg_color="#444", width=110,
                      command=self._drive_disconnect).pack(side="left")
        self.drive_state = ctk.CTkLabel(drow, text=self._drive_text(), anchor="w")
        self.drive_state.pack(side="left", padx=10)
        r += 1
        ctk.CTkLabel(page, text=self.tr("h_storage"), text_color=MUTED, wraplength=900, justify="left", anchor="w").grid(
            row=r, column=0, columnspan=2, sticky="w", padx=10); r += 1
        f(r, "storage.enabled", self.tr("f_st_enabled"), st.get("enabled", True), kind="switch",
          hint=self.tr("h_st_enabled")); r += 1
        f(r, "storage.videos", self.tr("f_st_videos"), st.get("videos", True), kind="switch",
          hint=self.tr("h_st_videos")); r += 1
        f(r, "storage.delete_local", self.tr("f_st_delete"), st.get("delete_local", False), kind="switch",
          hint=self.tr("h_st_delete")); r += 1
        f(r, "storage.every_hours", self.tr("f_st_every"), str(st.get("every_hours", 6)), kind="option",
          options=["1", "3", "6", "12", "24"]); r += 1
        sbtn = ctk.CTkButton(page, text="⇪ " + self.tr("st_sync_now"), width=180, command=self._drive_sync_now)
        sbtn.grid(row=r, column=1, sticky="w", padx=8, pady=4); r += 1
        return r

    def _drive_text(self) -> str:
        st = self.cfg.get("storage", {})
        if not drive._token_path().exists():
            return self.tr("not_connected")
        return "✓ " + (st.get("account_email") or self.tr("connected"))

    def _drive_connect(self):
        def work():
            info = drive.connect(self.cfg)
            drive.root_id(self.cfg)
            free = info.get("free")
            text = f"✓ {info.get('email')}" + (f"  ·  {num(free / 1024 ** 3, self.L)} GB {self.tr('st_free')}"
                                               if free else "")
            for ch in self.cfg["channels"]:
                db.for_channel(ch["id"]).kv_set("drive_sync_try", 0)  # send everything soon

            def done():
                if getattr(self, "drive_state", None) is not None and self.drive_state.winfo_exists():
                    self.drive_state.configure(text=text)
                self.toast("📁 " + self.tr("st_connected").format(email=info.get("email", "")))
            self._ui(done)
        threading.Thread(target=self._safe(work), daemon=True).start()

    def _drive_disconnect(self):
        drive.disconnect(self.cfg)
        self.drive_state.configure(text=self.tr("not_connected"))

    def _drive_open(self):
        rid = self.cfg.get("storage", {}).get("root_id")
        webbrowser.open(drive.link(rid) if rid else "https://drive.google.com")

    def _drive_sync_now(self):
        for ch in self.cfg["channels"]:
            self.engine.submit(ch["id"], "sync")
        self.toast("⇪ " + self.tr("st_sync_started"), seconds=4)

    def _save_storage(self, c: dict, s: dict) -> None:
        st = c.setdefault("storage", {})
        for k in ("enabled", "videos", "delete_local"):
            st[k] = bool(s[f"storage.{k}"].get())
        st["every_hours"] = int(s["storage.every_hours"].get())

    def _storage_prompt(self):
        """Once after updating to 1.5: which Google account keeps the data?"""
        st = self.cfg.setdefault("storage", {})
        if not st.get("ask_account"):
            return
        st["ask_account"] = False
        config.save(self.cfg)
        win = ctk.CTkToplevel(self)
        win.title("📁 Google Drive")
        win.geometry("560x300")
        win.transient(self)
        ctk.CTkLabel(win, text="📁 " + self.tr("st_prompt_title"), font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=self.accent).pack(anchor="w", padx=20, pady=(18, 6))
        ctk.CTkLabel(win, text=self.tr("st_prompt"), wraplength=510, justify="left").pack(anchor="w", padx=20)
        row = ctk.CTkFrame(win, fg_color="transparent")
        row.pack(anchor="w", padx=20, pady=18)
        self._btn(row, self.tr("st_pick_account"), lambda: (win.destroy(), self._drive_connect()), primary=True,
                  height=40).pack(side="left")
        ctk.CTkButton(row, text=self.tr("later"), fg_color="#444", height=40, command=win.destroy).pack(side="left", padx=8)

    # ============================================================ channel form (v1.5 part)
    def _channel_form15(self, sf, f, ch: dict, r: int) -> int:
        self._section(sf, r, "💼 " + self.tr("sec_account15")); r += 1
        page = getattr(sf, "cur", sf)
        row = ctk.CTkFrame(page, fg_color="transparent")
        row.grid(row=r, column=0, columnspan=2, sticky="w", padx=8, pady=4)
        self._btn(row, "✉ " + self.tr("ib_connect"), self._inbox_connect, primary=True).pack(side="left")
        ctk.CTkButton(row, text=self.tr("disconnect"), fg_color="#444", width=110,
                      command=lambda: (inbox.disconnect(self.ch["id"]), self.toast("✉ " + self.tr("not_connected")))
                      ).pack(side="left", padx=6)
        r += 1
        for key, kind, opts in (("inbox", "switch", None), ("inbox_minutes", "option", ["15", "30", "60", "180"]),
                                ("mail_notify", "switch", None), ("morning", "switch", None),
                                ("morning_time", "entry", None), ("morning_notify", "switch", None),
                                ("health_check", "switch", None), ("auto_playlists", "switch", None),
                                ("refresh_old", "switch", None), ("refresh_auto", "switch", None),
                                ("community_drafts", "switch", None)):
            val = ch.get(key, config.CHANNEL_DEFAULTS.get(key))
            f(r, key, self.tr("f_" + key), str(val) if kind != "switch" else val, kind=kind, options=opts,
              hint=self.tr("h_" + key)); r += 1
        return r

    def _channel_values15(self) -> dict:
        f = self.cf
        mt = f["morning_time"].get().strip() or "08:30"
        try:
            dt.datetime.strptime(mt, "%H:%M")
        except ValueError:
            mt = "08:30"
        out = {k: bool(f[k].get()) for k in ("inbox", "mail_notify", "morning", "morning_notify", "health_check",
                                              "auto_playlists", "refresh_old", "refresh_auto", "community_drafts")}
        out.update(inbox_minutes=int(f["inbox_minutes"].get()), morning_time=mt)
        return out

    # ============================================================ one-click Best settings
    FORM_MAPS = {"style_pack": "pack_map", "fx_level": "fx_map", "music_genre": "genre_map", "sfx_source": "sfx_map",
                 "sticker_source": "sticker_map", "music": "music_map", "voice_gender": "gender_map",
                 "voice_energy": "energy_map", "video_length": "length_map", "captions": "captions_map",
                 "subtitle_position": "subpos_map", "privacy_status": "privacy_map", "category_id": "cat_map",
                 "timezone": "tz_map", "tone": "tone_map", "caption_highlight": "hl_map", "caption_pos": "pos_map",
                 "comment_moderation": "mod_map", "longform_day": "day_map"}

    def _set_form_value(self, key: str, value) -> None:
        w = self.cf.get(key)
        if w is None:
            return
        attr = self.FORM_MAPS.get(key)
        if attr and hasattr(self, attr):
            inv = {v: k for k, v in getattr(self, attr).items()}
            if value in inv:
                w.set(inv[value])
            return
        if key == "content_language":
            for label in w.cget("values"):
                if label.endswith(f"({value})"):
                    w.set(label)
            return
        if key == "voice_name":
            self._refresh_voice_options(keep=value or self.tr("voice_auto"))
            return
        if isinstance(w, ctk.CTkSwitch):
            w.select() if value else w.deselect()
        elif isinstance(w, ctk.CTkOptionMenu):
            w.set(str(value))
        else:
            w.delete(0, "end")
            w.insert(0, ", ".join(value) if isinstance(value, list) else str(value))

    def _best_settings_fast(self):
        """One click: every setting gets its best value in about a second; AI fine-tuning follows quietly."""
        self._save_channel(quiet=True)
        ch, d = self.ch, self.d
        t0 = time.time()
        items = advisor.suggest(self.cfg, ch, d, llm=None)
        items = advisor.with_cached_ai(ch, d, items)
        before = {it["key"]: ch.get(it["key"]) for it in items}
        changed = advisor.apply(ch, items, set(advisor.GROUPS))
        for k in changed:
            self._set_form_value(k, ch[k])
        d.kv_set("advice", {"at": time.time(), "changes": []})
        config.save(self.cfg)
        undo = {k: before[k] for k in changed}
        log.info("Best settings: %d changed in %.2fs", len(changed), time.time() - t0)
        msg = self.tr("best_fast_done").format(n=len(changed)) if changed else self.tr("best_already")
        acts = [(self.tr("undo"), lambda: self._best_undo(undo))] if changed else []
        if changed:
            acts.append((self.tr("best_what"), lambda: self._best_what(ch, items, undo)))
        self.toast("✨ " + msg, actions=acts, seconds=10)
        self._best_ai_background(ch)

    def _best_undo(self, undo: dict):
        ch = self.ch
        for k, v in undo.items():
            ch[k] = v
            self._set_form_value(k, v)
        config.save(self.cfg)
        self.toast("↶ " + self.tr("undone"), seconds=3)

    def _best_what(self, ch, items, undo):
        rows = [dict(it, old=undo[it["key"]]) for it in items if it["key"] in undo]
        win = ctk.CTkToplevel(self)
        win.title("✨ " + self.tr("best_settings"))
        win.geometry("820x560")
        win.transient(self)
        body = ctk.CTkScrollableFrame(win, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=10, pady=10)
        for g in advisor.GROUPS:
            rs = [c for c in rows if c["group"] == g]
            if not rs:
                continue
            ctk.CTkLabel(body, text=self.tr("adv_g_" + g), font=ctk.CTkFont(size=15, weight="bold"),
                         text_color=self.accent).pack(anchor="w", padx=6, pady=(10, 2))
            for c in rs:
                label = self.tr(self.ADVICE_LABELS.get(c["key"], "f_" + c["key"]))
                params = dict(c.get("params") or {})
                for k, pre in (("level", "fx_"), ("pack", "pack_"), ("genre", "genre_")):
                    if k in params:
                        params[k] = self.tr(pre + str(params[k]))
                try:
                    reason = self.tr(c["reason"]).format(**params)
                except (KeyError, IndexError):
                    reason = ""
                ctk.CTkLabel(body, text=f"{label}:  {self._advice_value(c['key'], c['old'])}  →  "
                                        f"{self._advice_value(c['key'], c['value'])}", anchor="w", justify="left",
                             wraplength=760).pack(anchor="w", padx=20)
                if reason:
                    ctk.CTkLabel(body, text=reason, text_color=MUTED, anchor="w", justify="left", wraplength=760,
                                 font=ctk.CTkFont(size=11)).pack(anchor="w", padx=20, pady=(0, 3))
        ctk.CTkLabel(win, text="🔒 " + self.tr("best_lock_hint"), text_color=MUTED).pack(anchor="w", padx=16, pady=(0, 10))

    def _best_ai_background(self, ch: dict):
        from .llm import LLM
        llm = LLM(self.cfg)
        d = db.for_channel(ch["id"])
        if not llm.ready() or not advisor.ai_stale(ch, d):
            return

        def work():
            items = advisor.suggest(self.cfg, ch, d, llm=None)
            ai = advisor.ai_refine(llm, ch, d, items, LANGUAGE_NAMES_EN.get(self.L, "English"))
            if not ai:
                return

            def done():
                if self.ch["id"] != ch["id"]:
                    return
                merged = advisor.with_cached_ai(ch, d, items)
                before = {it["key"]: ch.get(it["key"]) for it in merged}
                changed = advisor.apply(ch, merged, set(advisor.GROUPS))
                if not changed:
                    return
                for k in changed:
                    self._set_form_value(k, ch[k])
                config.save(self.cfg)
                undo = {k: before[k] for k in changed}
                self.toast("🧠 " + self.tr("best_ai_done").format(n=len(changed)),
                           actions=[(self.tr("undo"), lambda: self._best_undo(undo))], seconds=10)
            self._ui(done)
        threading.Thread(target=work, daemon=True, name="best-ai").start()

    # ============================================================ smart refresh (only the visible page)
    def _page_refreshers(self) -> dict:
        return {
            "tab_dashboard": [self._refresh_health, self._refresh_kpis, self._refresh_videos, self._refresh_trends,
                              self._draw_chart, self._refresh_morning15],
            "tab_videos": [self._refresh_videos], "tab_calendar": [self._refresh_calendar],
            "tab_comments": [self._refresh_comments], "tab_analytics": [self._refresh_analytics],
            "tab_trends": [self._refresh_trends], "tab_reports": [self._refresh_reports],
            "tab_topics": [self._refresh_topics], "tab_channels": [self._refresh_channels_list, self._refresh_yt_state],
            "tab_settings": [self._refresh_secret_state], "tab_inbox": [self._refresh_inbox15],
            "tab_account": [self._refresh_account15], "tab_logs": [],
        }

    def _refresh_page(self, key: str) -> None:
        for fn in self._page_refreshers().get(key, []):
            try:
                fn()
            except Exception as e:  # one broken panel must not stop the others
                log.error("UI refresh %s: %s", getattr(fn, "__name__", fn), e)

    def _current_key(self) -> str:
        cur = self.tabs.get()
        return next((k for k, v in self.tab_names.items() if v == cur), "tab_dashboard")

    def _on_page(self, name: str) -> None:
        key = next((k for k, v in self.tab_names.items() if v == name), "")
        if key in getattr(self, "_stale", set()):
            self._stale.discard(key)
            self.after(30, lambda: self._refresh_page(key))
