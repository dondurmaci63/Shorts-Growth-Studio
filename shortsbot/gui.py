"""SG Studio desktop window: multi-channel, multi-language, everything on one screen."""

from __future__ import annotations

import datetime as dt
import json
import logging
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
import urllib.parse
import webbrowser
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk

from . import (__version__, account, actions, advisor, brain, charts, config, db, edit, errors, languages, media,
               power, quota, schema, style, updater)
from .engine import Engine, forget_connection, is_connected, youtube_for
from .gui14 import APP_NAME, video_row_times
from .gui15 import CHANNEL_PAGES, NAV, SETTINGS_PAGES, NavView, Pager, Studio15
from .i18n import LANGUAGE_NAMES_EN, UI_LANGUAGES, num, pct, t
from .llm import LLM, PROVIDERS

log = logging.getLogger("shortsbot")

ACCENTS = {
    "red": ("#E53935", "#C62828"), "blue": ("#1E88E5", "#1565C0"), "green": ("#43A047", "#2E7D32"),
    "purple": ("#8E24AA", "#6A1B9A"), "orange": ("#FB8C00", "#EF6C00"), "pink": ("#D81B60", "#AD1457"),
    "teal": ("#00897B", "#00695C"),
    # 1.5: vivid
    "aurora": ("#7C4DFF", "#6A3DF0"), "cyan": ("#06B6D4", "#0891B2"), "magenta": ("#E91E8C", "#C2177A"),
    "sunrise": ("#FF6B35", "#E85A28"),
}
CARD = ("#FFFFFF", "#1F2329")
CREATOR = "Konserve"
# theme -> (light: window, panel, card), (dark: window, panel, card)
THEMES = {
    "aurora": (("#F3F5FC", "#E8ECF8", "#FFFFFF"), ("#0A0E1A", "#0F1426", "#151B33")),  # 1.5 default
    "classic": (("gray92", "gray86", "#FFFFFF"), ("gray14", "gray17", "#1F2329")),
    "midnight": (("#EEF2FA", "#E3E9F5", "#FFFFFF"), ("#0D1220", "#141B2D", "#1B2438")),
    "graphite": (("#F2F2F2", "#E6E6E6", "#FFFFFF"), ("#121212", "#1B1B1B", "#242424")),
    "ocean": (("#EAF5F7", "#DCEEF2", "#FFFFFF"), ("#081A21", "#0E252E", "#14313C")),
    "forest": (("#EEF6F0", "#E0EEE4", "#FFFFFF"), ("#0C1711", "#13221A", "#1A2D22")),
    "sunset": (("#FBF0EE", "#F4E2DE", "#FFFFFF"), ("#1C1214", "#28191C", "#332127")),
}


def apply_theme(name: str, accent: str = "red") -> None:
    """Recolour customtkinter's built-in widgets before any window is created."""
    global CARD
    light, dark = THEMES.get(name, THEMES["classic"])
    th = ctk.ThemeManager.theme
    a, ah = ACCENTS.get(accent, ACCENTS["red"])
    for widget, keys in (("CTkButton", ("fg_color",)), ("CTkOptionMenu", ("fg_color",)),
                         ("CTkSwitch", ("progress_color",)), ("CTkCheckBox", ("fg_color",)),
                         ("CTkProgressBar", ("progress_color",)), ("CTkSlider", ("button_color", "progress_color")),
                         ("CTkSegmentedButton", ("selected_color",)), ("CTkComboBox", ("button_color",))):
        for k in keys:
            if widget in th and k in th[widget]:
                th[widget][k] = [a, a]
    for widget, k in (("CTkButton", "hover_color"), ("CTkOptionMenu", "button_color"),
                      ("CTkOptionMenu", "button_hover_color"), ("CTkCheckBox", "hover_color"),
                      ("CTkSlider", "button_hover_color"), ("CTkSegmentedButton", "selected_hover_color"),
                      ("CTkComboBox", "button_hover_color")):
        if widget in th and k in th[widget]:
            th[widget][k] = [ah, ah]
    th["CTk"]["fg_color"] = [light[0], dark[0]]
    th["CTkToplevel"]["fg_color"] = [light[0], dark[0]]
    th["CTkFrame"]["fg_color"] = [light[1], dark[1]]
    th["CTkFrame"]["top_fg_color"] = [light[2], dark[2]]
    CARD = (light[2], dark[2])
    # 1.5: inputs and text boxes in the theme's colours (no grey boxes on a coloured window)
    field = [_mix(light[2], "#000000", 0.03), _mix(dark[1], "#000000", 0.25)]
    for widget, key in (("CTkTextbox", "fg_color"), ("CTkEntry", "fg_color"), ("CTkComboBox", "fg_color")):
        if widget in th and key in th[widget]:
            th[widget][key] = field
    for widget, key in (("CTkEntry", "border_color"), ("CTkComboBox", "border_color")):
        if widget in th and key in th[widget]:
            th[widget][key] = [_mix(light[2], "#000000", 0.15), _mix(dark[2], "#FFFFFF", 0.12)]
    if "CTkSegmentedButton" in th:
        th["CTkSegmentedButton"]["unselected_color"] = [light[1], _mix(dark[2], "#FFFFFF", 0.06)]
        th["CTkSegmentedButton"]["unselected_hover_color"] = [_mix(light[1], a, 0.2), _mix(dark[2], a, 0.3)]
        th["CTkSegmentedButton"]["fg_color"] = [light[1], _mix(dark[2], "#FFFFFF", 0.06)]


def _mix(a: str, b: str, k: float) -> str:
    return charts.mix(a, b, k) if a.startswith("#") else a
MUTED = ("#5F6368", "#9AA0A6")
CATEGORIES = {"27": "cat_education", "24": "cat_entertainment", "28": "cat_science", "22": "cat_people",
              "26": "cat_howto", "17": "cat_sports", "20": "cat_gaming", "10": "cat_music"}


class QueueLogHandler(logging.Handler):
    def __init__(self, q: queue.Queue):
        super().__init__()
        self.q = q

    def emit(self, record):
        self.q.put(self.format(record))


sanitize = errors.sanitize


class App(Studio15, ctk.CTk):
    def __init__(self, start_hidden: bool = False):
        self.cfg = config.load()
        self.L = self.cfg["ui"]["language"]
        ctk.set_appearance_mode(self.cfg["ui"].get("appearance", "dark"))
        apply_theme(self.cfg["ui"].get("theme", "classic"), self.cfg["ui"].get("accent", "red"))
        scale = float(self.cfg["ui"].get("scale", 1.0))
        ctk.set_widget_scaling(scale)
        ctk.set_window_scaling(scale)
        super().__init__()
        self.accent, self.accent_hover = ACCENTS.get(self.cfg["ui"].get("accent"), ACCENTS["aurora"])
        self.card_color = CARD
        light, dark = THEMES.get(self.cfg["ui"].get("theme", "aurora"), THEMES["aurora"])
        self.hover_color = (charts.mix(light[2], self.accent, 0.12), charts.mix(dark[2], self.accent, 0.22))
        self.title(f"{APP_NAME} v{__version__}")
        self.geometry("1320x840")
        self.minsize(1150, 720)
        icon = config.APP_DIR / "icon.ico"
        if icon.exists():
            try:
                self.iconbitmap(str(icon))
            except tk.TclError:
                pass

        self.engine = Engine(self.cfg)
        self._init_tray()
        self.log_q: queue.Queue = queue.Queue()
        h = QueueLogHandler(self.log_q)
        h.setFormatter(logging.Formatter("%(asctime)s  %(message)s", "%H:%M:%S"))
        logging.getLogger("shortsbot").addHandler(h)
        self._dirty = True
        self.engine.listeners.append(self._mark_dirty)
        self.update_info: dict | None = None

        self._style_tables()
        self._build()
        self.engine.start()
        self.protocol("WM_DELETE_WINDOW", self._close_requested)
        if start_hidden:  # started with Windows: straight to the tray, autopilot runs
            self.after(200, self._hide_to_tray)
        problems = schema.check(self.cfg)
        if problems:
            log.warning("%s: %s", self.tr("schema_problems"), "; ".join(problems[:6]))
        self.report_callback_exception = self._tk_error
        self.after(300, self._poll)
        self.after(1200, self._whats_new)
        self.after(1600, self._first_run_hint)
        self.after(2500, self._storage_prompt)
        self._ui_q = queue.Queue()
        self.after(60, self._ui_pump)
        self.after(600, self._glow_tick)
        if self.cfg["update"].get("check_on_start", True):
            self.after(4000, lambda: self._check_update(silent=True))

    # ------------------------------------------------------------ helpers
    def _tk_error(self, exc_type, exc, tb):
        import traceback
        text = "".join(traceback.format_exception(exc_type, exc, tb))
        log.error("UI error: %s", text)
        errors.record("ui", exc, text)
        self._refresh_bug_badge()

    def _refresh_bug_badge(self):
        n = len(errors.pending())
        if n == self._bug_count:
            return
        self._bug_count = n
        if n:
            self.bug_btn.configure(text=f"🐞 {self.tr('report_bug')} ({n})", fg_color="#EF6C00", hover_color="#E65100")
        else:
            self.bug_btn.configure(text="🐞 " + self.tr("report_bug"), fg_color="#444", hover_color="#333")

    def tr(self, key: str) -> str:
        return t(key, self.L)

    @property
    def ch(self) -> dict:
        return config.get_channel(self.cfg)

    @property
    def d(self) -> db.DB:
        return db.for_channel(self.ch["id"])

    def _btn(self, parent, text, cmd, primary=False, **kw):
        if primary:
            kw.setdefault("fg_color", self.accent)
            kw.setdefault("hover_color", self.accent_hover)
        return ctk.CTkButton(parent, text=text, command=cmd, **kw)

    def _card(self, parent, title=None, **grid):
        f = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=14)
        f.grid(**grid)
        if title:
            ctk.CTkLabel(f, text=title, font=ctk.CTkFont(size=14, weight="bold")).pack(
                anchor="w", padx=14, pady=(10, 0))
        return f

    def _style_tables(self):
        dark = ctk.get_appearance_mode() == "Dark"
        bg = CARD[1] if dark else CARD[0]
        fg, head = ("#E8EAED", "#2B3038") if dark else ("#202124", "#ECEFF1")
        st = ttk.Style()
        st.theme_use("default")
        st.configure("Treeview", background=bg, fieldbackground=bg, foreground=fg, rowheight=28,
                     borderwidth=0, font=("Segoe UI", 10))
        st.configure("Treeview.Heading", background=head, foreground=fg, relief="flat",
                     font=("Segoe UI", 10, "bold"))
        st.map("Treeview", background=[("selected", self.accent)], foreground=[("selected", "#FFFFFF")])
        self.chart_bg, self.chart_fg = (bg, "#9AA0A6")

    def _tree(self, parent, cols, height=12):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=10, pady=(4, 10))
        tree = ttk.Treeview(frame, columns=[c[0] for c in cols], show="headings", height=height)
        for key, text, width in cols:
            tree.heading(key, text=text)
            tree.column(key, width=width, anchor="w" if key in ("title", "topic", "name") else "center",
                        stretch=key in ("title", "topic", "name"))
        sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        return tree

    @staticmethod
    def _fill(tree, rows):
        tree.delete(*tree.get_children())
        for iid, values in rows:
            tree.insert("", "end", iid=iid, values=values)

    # ============================================================== layout
    def _build(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self._build_header()
        self.glow = tk.Canvas(self, height=4, highlightthickness=0, bg=self.chart_bg)
        self.glow.grid(row=1, column=0, sticky="ew")
        self.tabs = NavView(self, self)  # 1.5: sidebar instead of a row of tabs
        self.tabs.grid(row=2, column=0, sticky="nsew", padx=10, pady=(8, 10))
        self.tab_names = {k: self.tr(k) for k, icon in NAV if icon}
        for k, icon in NAV:
            if icon:
                self.tabs.add(self.tab_names[k], icon)
            else:
                self.tabs.heading(self.tr(k))
        self._stale: set[str] = set()
        self.tabs.on_change = self._on_page
        tab = lambda k: self.tabs.tab(self.tab_names[k])  # noqa: E731
        self._build_dashboard(tab("tab_dashboard"))
        self._build_videos(tab("tab_videos"))
        self._build_calendar(tab("tab_calendar"))
        self._build_comments(tab("tab_comments"))
        self._build_analytics(tab("tab_analytics"))
        self._build_account(tab("tab_account"))
        self._build_inbox(tab("tab_inbox"))
        self._build_trends(tab("tab_trends"))
        self._build_reports(tab("tab_reports"))
        self._build_topics(tab("tab_topics"))
        self._build_channels(tab("tab_channels"))
        self._build_settings(tab("tab_settings"))
        self._build_logs(tab("tab_logs"))

    def _build_header(self):
        head = ctk.CTkFrame(self, fg_color=CARD, corner_radius=0)
        head.grid(row=0, column=0, sticky="ew")
        head.grid_columnconfigure(2, weight=1)
        logo = ctk.CTkFrame(head, fg_color="transparent")
        logo.grid(row=0, column=0, padx=(16, 8), pady=8)
        name_row = ctk.CTkFrame(logo, fg_color="transparent")
        name_row.pack(anchor="w")
        img = None
        try:
            from PIL import Image
            png = config.APP_DIR / "logo.png"
            if png.exists():
                img = ctk.CTkImage(Image.open(png), size=(28, 28))
        except Exception:  # noqa: BLE001 - Pillow missing: text only
            img = None
        if img:
            ctk.CTkLabel(name_row, text="", image=img).pack(side="left", padx=(0, 6))
        ctk.CTkLabel(name_row, text=APP_NAME if img else "▶ " + APP_NAME, text_color=self.accent,
                     font=ctk.CTkFont(size=19, weight="bold")).pack(side="left")
        ctk.CTkLabel(logo, text=f"v{__version__}  ·  {self.tr('made_by')}: {CREATOR}", text_color=MUTED,
                     font=ctk.CTkFont(size=11)).pack(anchor="w")

        chan = ctk.CTkFrame(head, fg_color="transparent")
        chan.grid(row=0, column=1, padx=8)
        ctk.CTkLabel(chan, text="📺", font=ctk.CTkFont(size=18)).pack(side="left", padx=(0, 4))
        self.channel_menu = ctk.CTkOptionMenu(chan, width=200, values=["-"], command=self._switch_channel,
                                              fg_color=self.accent, button_color=self.accent_hover,
                                              button_hover_color=self.accent_hover)
        self.channel_menu.pack(side="left")
        self._btn(chan, "＋", self._add_channel, width=34).pack(side="left", padx=4)

        mid = ctk.CTkFrame(head, fg_color="transparent")
        mid.grid(row=0, column=2, sticky="ew", padx=10)
        mid.grid_columnconfigure(0, weight=1)
        self.status_lbl = ctk.CTkLabel(mid, text=self.tr("ready"), anchor="w", font=ctk.CTkFont(size=13))
        self.status_lbl.grid(row=0, column=0, sticky="ew")
        self.progress = ctk.CTkProgressBar(mid, height=8, progress_color=self.accent)
        self.progress.set(0)
        self.progress.grid(row=1, column=0, sticky="ew", pady=(2, 0))

        self.update_btn = ctk.CTkButton(head, text=self.tr("update_available"), fg_color="#2E7D32",
                                        hover_color="#1B5E20", command=self._do_update)
        self.autopilot = ctk.CTkSwitch(head, text=self.tr("autopilot"), command=self._toggle_autopilot,
                                       progress_color=self.accent, font=ctk.CTkFont(size=13, weight="bold"))
        self.autopilot.grid(row=0, column=4, padx=(12, 4))
        self.pause_btn = ctk.CTkButton(head, width=130, command=self._toggle_pause_all)
        self.pause_btn.grid(row=0, column=6, padx=(0, 8))
        self._update_pause_btn()
        self.bug_btn = ctk.CTkButton(head, text="🐞 " + self.tr("report_bug"), width=120, fg_color="#444",
                                     hover_color="#333", command=self._bug_report)
        self.bug_btn.grid(row=0, column=7, padx=(0, 14))
        self._bug_count = -1
        self._refresh_channel_menu()

    # ----------------------------------------------------------- dashboard
    def _build_dashboard(self, tab):
        tab.grid_columnconfigure((0, 1, 2), weight=1)
        tab.grid_rowconfigure((2, 3), weight=1)
        kpis = ctk.CTkFrame(tab, fg_color="transparent")
        kpis.grid(row=0, column=0, columnspan=3, sticky="ew")
        self.kpi = {}
        tiles = [("subs", "👥", "kpi_subs", "#7C4DFF"), ("views7", "👁", "kpi_views7", "#FF4D9D"),
                 ("total", "📊", "kpi_total", "#22D3EE"), ("retention", "⏱", "kpi_retention", "#FFB020"),
                 ("today", "📤", "kpi_today", "#34D399"), ("next", "⏰", "kpi_next", "#F97316")]
        for i, (key, icon, label, color) in enumerate(tiles):
            kpis.grid_columnconfigure(i, weight=1, uniform="kpi")
            c = ctk.CTkFrame(kpis, fg_color=CARD, corner_radius=18)
            c.grid(row=0, column=i, sticky="ew", padx=4, pady=4)
            ctk.CTkFrame(c, height=4, corner_radius=2, fg_color=color).pack(fill="x", padx=14, pady=(10, 0))
            ctk.CTkLabel(c, text=f"{icon}  {self.tr(label)}", text_color=MUTED,
                         font=ctk.CTkFont(size=12)).pack(anchor="w", padx=14, pady=(6, 0))
            v = ctk.CTkLabel(c, text="–", font=ctk.CTkFont(size=26, weight="bold"), text_color=color)
            v.pack(anchor="w", padx=14, pady=(0, 10))
            self.kpi[key] = v

        acts = ctk.CTkFrame(tab, fg_color="transparent")
        acts.grid(row=1, column=0, columnspan=3, sticky="ew", pady=4)
        for i, (text, job, primary) in enumerate([(self.tr("btn_produce"), "produce", True),
                                                  (self.tr("btn_trends"), "trends", False),
                                                  (self.tr("btn_stats"), "stats", False),
                                                  (self.tr("btn_report"), "report", False)]):
            acts.grid_columnconfigure(i, weight=1)
            self._btn(acts, text, lambda j=job: self._run(j), primary=primary, height=46,
                      font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=i, sticky="ew", padx=4)

        hrow = ctk.CTkFrame(tab, fg_color=CARD, corner_radius=12)
        hrow.grid(row=4, column=0, columnspan=3, sticky="ew", padx=4, pady=(4, 0))
        self.health = {}
        for i, key in enumerate(("mode", "ai", "stock", "yt", "engine", "quota")):
            hrow.grid_columnconfigure(i, weight=1)
            lbl = ctk.CTkLabel(hrow, text="●", font=ctk.CTkFont(size=12, weight="bold"))
            lbl.grid(row=0, column=i, padx=10, pady=6)
            self.health[key] = lbl
        yrow = ctk.CTkFrame(tab, fg_color=CARD, corner_radius=12)
        yrow.grid(row=5, column=0, columnspan=3, sticky="ew", padx=4, pady=(4, 0))
        yrow.grid_columnconfigure((1, 3), weight=1)
        self.ypp = {}
        ctk.CTkLabel(yrow, text="💵 " + self.tr("ypp_title"), font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=self.accent).grid(row=0, column=0, rowspan=2, padx=(12, 8), pady=6)
        for col, key in ((1, "subs"), (3, "views")):
            lbl = ctk.CTkLabel(yrow, text="–", font=ctk.CTkFont(size=12), anchor="w")
            lbl.grid(row=0, column=col, sticky="ew", padx=8, pady=(6, 0))
            bar = ctk.CTkProgressBar(yrow, height=8, progress_color=self.accent)
            bar.set(0)
            bar.grid(row=1, column=col, sticky="ew", padx=8, pady=(0, 6))
            self.ypp[key] = (lbl, bar)
        self.best_hours_lbl = ctk.CTkLabel(yrow, text="", font=ctk.CTkFont(size=12), text_color=MUTED)
        self.best_hours_lbl.grid(row=0, column=4, rowspan=2, padx=12)

        chart = self._card(tab, "📈 " + self.tr("chart_title"), row=2, column=0, columnspan=2, sticky="nsew",
                           padx=4, pady=4)
        self.chart = self._canvas(chart, 200)  # 1.5: animated chart with hover values
        rep = self._card(tab, "☀ " + self.tr("mo_card"), row=2, column=2, sticky="nsew", padx=4, pady=4)
        self.dash_report = ctk.CTkTextbox(rep, wrap="word", fg_color="transparent", font=ctk.CTkFont(size=13))
        self.dash_report.pack(fill="both", expand=True, padx=8, pady=8)
        vids = self._card(tab, "🎞 " + self.tr("recent_videos"), row=3, column=0, columnspan=2, sticky="nsew",
                          padx=4, pady=4)
        self.dash_videos = self._tree(vids, [("date", self.tr("col_date"), 110), ("title", self.tr("col_title"), 380),
                                             ("status", self.tr("col_status"), 90), ("views", self.tr("col_views"), 80),
                                             ("likes", self.tr("col_likes"), 70), ("ret", self.tr("col_ret"), 80)],
                                      height=6)
        self.dash_videos.bind("<Double-1>", lambda e: self._open_video(self.dash_videos))
        trs = self._card(tab, "🔥 " + self.tr("growing_now"), row=3, column=2, sticky="nsew", padx=4, pady=4)
        self.dash_trends = self._tree(trs, [("title", self.tr("col_title"), 260), ("vph", self.tr("col_vph"), 70)],
                                      height=6)
        self.dash_trends.bind("<Double-1>", lambda e: self._open_video(self.dash_trends))

    # -------------------------------------------------------------- videos
    def _build_videos(self, tab):
        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.pack(fill="x", padx=6)
        self.vid_groups = {"all": self.tr("vg_all"), "public": self.tr("vg_public"), "scheduled": self.tr("vg_scheduled"),
                           "private": self.tr("vg_private"), "review": self.tr("vg_review"), "other": self.tr("vg_other")}
        self.vid_filter = ctk.CTkSegmentedButton(top, values=list(self.vid_groups.values()),
                                                 command=lambda _v: self._refresh_videos())
        self.vid_filter.set(self.vid_groups["all"])
        self.vid_filter.pack(side="left")
        ctk.CTkButton(top, text=self.tr("open_videos_folder"), width=160, fg_color="#444",
                      command=lambda: self._open_folder(config.channel_dir(self.ch["id"]) / "videos")).pack(side="right")
        bar = ctk.CTkFrame(tab, fg_color="transparent")
        bar.pack(fill="x", padx=6, pady=(4, 0))
        self.review_bar = bar
        ctk.CTkButton(bar, text="▶ " + self.tr("watch"), width=90, fg_color="#444",
                      command=self._watch_selected).pack(side="left", padx=3)
        self._btn(bar, "✓ " + self.tr("approve"), self._approve_selected, primary=True, width=120).pack(side="left", padx=3)
        ctk.CTkButton(bar, text="✗ " + self.tr("reject"), width=90, fg_color="#B71C1C",
                      hover_color="#7F0000", command=self._reject_selected).pack(side="left", padx=3)
        for text, cmd in (("✏ " + self.tr("edit"), self._edit_selected), ("↻ " + self.tr("retry"), self._retry_selected),
                          ("⏰ " + self.tr("delay_1h"), self._delay_selected),
                          ("⏹ " + self.tr("cal_cancel"), self._cancel_selected)):
            ctk.CTkButton(bar, text=text, width=90, fg_color="#444", command=cmd).pack(side="left", padx=3)
        ctk.CTkLabel(bar, text=self.tr("videos_hint14"), text_color=MUTED, font=ctk.CTkFont(size=11)).pack(side="left", padx=8)
        self.videos_tree = self._tree(tab, [
            ("date", self.tr("col_date"), 105), ("title", self.tr("col_title"), 330),
            ("kind", self.tr("cal_kind"), 70), ("status", self.tr("col_status"), 120),
            ("local", self.tr("cal_when_local"), 100), ("aud", self.tr("cal_when_aud"), 100),
            ("in", self.tr("cal_in"), 75), ("views", self.tr("col_views"), 70), ("likes", self.tr("col_likes"), 60),
            ("ret", self.tr("col_ret"), 70), ("subs", self.tr("col_subs"), 55)], height=16)
        self.videos_tree.bind("<Double-1>", lambda e: self._open_video(self.videos_tree))
        self.videos_tree.bind("<<TreeviewSelect>>", lambda e: self._show_video_detail())
        self.video_detail = ctk.CTkTextbox(tab, height=150, wrap="word")
        self.video_detail.pack(fill="x", padx=10, pady=(0, 6))

    def _selected_video(self):
        sel = self.videos_tree.selection()
        if not sel:
            messagebox.showinfo(self.tr("tab_videos"), self.tr("select_video"))
            return None
        return self.d.one("SELECT * FROM videos WHERE id=?", (int(sel[0].split(":")[0]),))

    def _watch_selected(self):
        v = self._selected_video()
        if not v:
            return
        if v.get("youtube_id"):
            webbrowser.open(f"https://www.youtube.com/shorts/{v['youtube_id']}")
        elif v.get("file") and os.path.exists(v["file"]):
            if sys.platform == "win32":
                os.startfile(v["file"])
            else:
                subprocess.Popen(["xdg-open", v["file"]])
        else:
            messagebox.showinfo(self.tr("tab_videos"), self.tr("no_file"))

    def _approve_selected(self):
        v = self._selected_video()
        if not v:
            return
        if v["status"] != "review":
            messagebox.showinfo(self.tr("tab_videos"), self.tr("not_in_review"))
            return
        self.engine.submit(self.ch["id"], f"approve:{v['id']}")
        self._mark_dirty()

    def _reject_selected(self):
        v = self._selected_video()
        if not v or v["status"] != "review":
            if v:
                messagebox.showinfo(self.tr("tab_videos"), self.tr("not_in_review"))
            return
        if messagebox.askyesno(self.tr("reject"), self.tr("confirm_reject")):
            if v.get("file"):
                try:
                    os.remove(v["file"])
                except OSError:
                    pass
            self.d.execute("UPDATE videos SET status='rejected', file='' WHERE id=?", (v["id"],))
            self._mark_dirty()

    def _show_video_detail(self):
        sel = self.videos_tree.selection()
        if not sel:
            return
        v = self.d.one("SELECT * FROM videos WHERE id=?", (int(sel[0].split(":")[0]),))
        if not v:
            return
        text = (f"{self.tr('col_title')}: {v['title']}\n{self.tr('hook')}: {v['hook']}\n\n"
                f"{self.tr('script')}:\n{v['script']}\n\n{self.tr('description')}:\n{v['description']}\n\n"
                f"{self.tr('tags')}: {v['tags']}")
        if v.get("check_notes"):
            text = f"🛡 {self.tr('fact_check_result')}: {v['check_notes']}\n" + text
        if v.get("format"):
            text = f"🎬 {self.tr('format')}: {v['format']}\n" + text
        if v.get("error"):
            text = f"{self.tr('error').upper()}: {v['error']}\n\n" + text
        self.video_detail.delete("1.0", "end")
        self.video_detail.insert("1.0", text)

    # -------------------------------------------------------------- trends
    def _build_trends(self, tab):
        tab.grid_columnconfigure(0, weight=3)
        tab.grid_columnconfigure(1, weight=2)
        tab.grid_rowconfigure(0, weight=1)
        left = self._card(tab, "🔥 " + self.tr("trends_title"), row=0, column=0, sticky="nsew", padx=4, pady=4)
        self.trends_tree = self._tree(left, [
            ("title", self.tr("col_title"), 360), ("channel", self.tr("col_channel"), 140),
            ("views", self.tr("col_views"), 80), ("vph", self.tr("col_vph"), 80),
            ("age", self.tr("col_age"), 70)], height=22)
        self.trends_tree.bind("<Double-1>", lambda e: self._open_video(self.trends_tree))
        right = self._card(tab, "🧠 " + self.tr("trend_comment"), row=0, column=1, sticky="nsew", padx=4, pady=4)
        self.trend_text = ctk.CTkTextbox(right, wrap="word", font=ctk.CTkFont(size=13))
        self.trend_text.pack(fill="both", expand=True, padx=8, pady=8)

    # ------------------------------------------------------------- reports
    def _build_reports(self, tab):
        tab.grid_columnconfigure(1, weight=1)
        tab.grid_rowconfigure(0, weight=1)
        left = self._card(tab, row=0, column=0, sticky="nsew", padx=4, pady=4)
        self.reports_tree = self._tree(left, [("date", self.tr("col_date"), 110), ("kind", self.tr("col_kind"), 70),
                                              ("title", self.tr("col_title"), 220)], height=24)
        self.reports_tree.bind("<<TreeviewSelect>>", lambda e: self._show_report())
        right = self._card(tab, row=0, column=1, sticky="nsew", padx=4, pady=4)
        self.report_text = ctk.CTkTextbox(right, wrap="word", font=ctk.CTkFont(size=13))
        self.report_text.pack(fill="both", expand=True, padx=8, pady=8)

    def _show_report(self):
        sel = self.reports_tree.selection()
        if sel:
            r = self.d.one("SELECT * FROM reports WHERE id=?", (int(sel[0]),))
            if r:
                self.report_text.delete("1.0", "end")
                self.report_text.insert("1.0", f"{r['title']}\n\n{r['body']}")

    # -------------------------------------------------------------- topics
    def _build_topics(self, tab):
        ctk.CTkLabel(tab, text=self.tr("topics_hint"), wraplength=1150, justify="left",
                     text_color=MUTED).pack(anchor="w", padx=6, pady=4)
        row = ctk.CTkFrame(tab, fg_color="transparent")
        row.pack(fill="x", padx=6, pady=4)
        self.topic_entry = ctk.CTkEntry(row, placeholder_text=self.tr("topic_placeholder"))
        self.topic_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.topic_entry.bind("<Return>", lambda e: self._add_topic())
        self._btn(row, self.tr("add"), self._add_topic, primary=True, width=100).pack(side="left")
        ctk.CTkButton(row, text=self.tr("delete_selected"), width=140, fg_color="#444",
                      command=self._del_topic).pack(side="left", padx=6)
        self.topics_tree = self._tree(tab, [("topic", self.tr("col_topic"), 700), ("source", self.tr("col_source"), 140),
                                            ("state", self.tr("col_status"), 100)], height=20)

    def _add_topic(self):
        text = self.topic_entry.get().strip()
        if text:
            self.d.execute("INSERT INTO topics_queue(topic,source,added_at) VALUES(?,?,?)", (text, "you", time.time()))
            self.topic_entry.delete(0, "end")
            self._mark_dirty()

    def _del_topic(self):
        for s in self.topics_tree.selection():
            self.d.execute("DELETE FROM topics_queue WHERE id=?", (int(s),))
        self._mark_dirty()

    # ------------------------------------------------------------- channels
    def _form_field(self, parent, store, r, key, label, value, kind="entry", options=None, hint="",
                    secret=False, command=None):
        """One setting: name in bold with a short, clear explanation under it, the control on the right."""
        if isinstance(parent, Pager):
            parent = parent.cur
        cell = ctk.CTkFrame(parent, fg_color="transparent")
        cell.grid(row=r, column=0, sticky="nw", padx=(10, 6), pady=(6, 2))
        ctk.CTkLabel(cell, text=label, anchor="w", justify="left", wraplength=340,
                     font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w")
        if hint:
            ctk.CTkLabel(cell, text=hint, text_color=MUTED, anchor="w", wraplength=340, justify="left",
                         font=ctk.CTkFont(size=11)).pack(anchor="w")
        if kind == "option":
            w = ctk.CTkOptionMenu(parent, values=options, command=command, width=260, dynamic_resizing=False)
            w.set(str(value))
            sticky = "w"
        elif kind == "switch":
            w = ctk.CTkSwitch(parent, text="", progress_color=self.accent)
            if value:
                w.select()
            sticky = "w"
        else:
            w = ctk.CTkEntry(parent, show="•" if secret else "")
            w.insert(0, str(value))
            sticky = "ew"
        w.grid(row=r, column=1, sticky=sticky, padx=8, pady=(8, 2))
        store[key] = w
        return w

    def _section(self, parent, r, title):
        if isinstance(parent, Pager):
            parent.switch_for(title)
            parent = parent.cur
        ctk.CTkLabel(parent, text=title, font=ctk.CTkFont(size=17, weight="bold"),
                     text_color=self.accent).grid(row=r, column=0, columnspan=2, sticky="w", padx=8, pady=(16, 2))

    def _build_channels(self, tab):
        tab.grid_columnconfigure(1, weight=1)
        tab.grid_rowconfigure(0, weight=1)
        left = self._card(tab, "📺 " + self.tr("my_channels"), row=0, column=0, sticky="nsew", padx=4, pady=4)
        self.channels_tree = self._tree(left, [("name", self.tr("col_name"), 170), ("lang", self.tr("col_lang"), 80),
                                               ("yt", "YouTube", 70)], height=16)
        self.channels_tree.bind("<<TreeviewSelect>>", lambda e: self._select_channel_in_list())
        b = ctk.CTkFrame(left, fg_color="transparent")
        b.pack(fill="x", padx=10, pady=(0, 10))
        self._btn(b, self.tr("add_channel"), self._add_channel, primary=True).pack(side="left", padx=(0, 6))
        ctk.CTkButton(b, text="🗑 " + self.tr("delete"), fg_color="#444", command=self._delete_channel).pack(side="left")
        self.channel_form_host = self._card(tab, row=0, column=1, sticky="nsew", padx=4, pady=4)
        self._render_channel_form()

    def _render_channel_form(self):
        for w in self.channel_form_host.winfo_children():
            w.destroy()
        ch = self.ch
        sf = Pager(self, self.channel_form_host, CHANNEL_PAGES)  # 1.5: settings in short sub-tabs
        self.channel_pager = sf
        self.cf: dict = {}
        r = 0
        self._section(sf, r, f"📺 {ch['name']}"); r += 1
        yt_row = ctk.CTkFrame(sf.cur, fg_color="transparent")
        yt_row.grid(row=r, column=0, columnspan=2, sticky="w", padx=8)
        self._btn(yt_row, self.tr("connect_youtube"), self._connect_youtube, primary=True).pack(side="left")
        ctk.CTkButton(yt_row, text=self.tr("disconnect"), fg_color="#444", width=110,
                      command=self._disconnect_youtube).pack(side="left", padx=6)
        self.yt_state = ctk.CTkLabel(yt_row, text="", anchor="w")
        self.yt_state.pack(side="left", padx=8)
        r += 1
        foot = sf.footer
        self._btn(foot, "💾 " + self.tr("save_channel"), self._save_channel, primary=True, height=40).pack(side="left")
        self.best_btn = ctk.CTkButton(foot, text="✨ " + self.tr("best_settings_one"), height=40, fg_color="#FF4D9D",
                                      hover_color="#E03E89", font=ctk.CTkFont(size=13, weight="bold"),
                                      command=self._best_settings)
        self.best_btn.pack(side="left", padx=8)
        advice = (db.for_channel(ch["id"]).kv_get("advice") or {}).get("changes") or []
        if advice:
            ctk.CTkLabel(foot, text="🔔 " + self.tr("advice_new").format(n=len(advice)),
                         text_color=self.accent).pack(side="left", padx=(4, 0))
        ctk.CTkLabel(foot, text=self.tr("h_best_fast"), text_color=MUTED, wraplength=520, justify="left",
                     font=ctk.CTkFont(size=11)).pack(side="left", padx=10)

        self._section(sf, r, self.tr("sec_content")); r += 1
        f = lambda *a, **k: self._form_field(sf, self.cf, *a, **k)  # noqa: E731
        f(r, "name", self.tr("f_channel_name"), ch["name"]); r += 1
        f(r, "niche", self.tr("f_niche"), ch["niche"], hint=self.tr("h_niche")); r += 1
        f(r, "description", self.tr("f_description"), ch.get("description", ""), hint=self.tr("h_description")); r += 1
        f(r, "audience", self.tr("f_audience"), ch["audience"]); r += 1
        lang_names = [f"{v['name']} ({k})" for k, v in languages.CONTENT_LANGUAGES.items()]
        cur_lang = next(n for n in lang_names if n.endswith(f"({ch['content_language']})"))
        f(r, "content_language", self.tr("f_content_lang"), cur_lang, kind="option", options=lang_names,
          hint=self.tr("h_content_lang"), command=self._content_lang_changed); r += 1
        f(r, "region_code", self.tr("f_region"), ch["region_code"], kind="option", options=languages.REGIONS); r += 1
        f(r, "trend_queries", self.tr("f_trend_queries"), ", ".join(ch["trend_queries"]), hint=self.tr("h_comma")); r += 1

        self._section(sf, r, "🎙 " + self.tr("sec_host")); r += 1
        f(r, "host_name", self.tr("f_host_name"), ch.get("host_name", ""), hint=self.tr("h_host_name")); r += 1
        f(r, "host_personality", self.tr("f_host_personality"), ch.get("host_personality", ""),
          hint=self.tr("h_host_personality")); r += 1
        f(r, "host_signoff", self.tr("f_host_signoff"), ch.get("host_signoff", ""), hint=self.tr("h_host_signoff")); r += 1
        self.gender_map = {self.tr("gender_male"): "male", self.tr("gender_female"): "female"}
        invg = {v: k for k, v in self.gender_map.items()}
        f(r, "voice_gender", self.tr("f_voice_gender"), invg.get(ch.get("voice_gender"), invg["male"]),
          kind="option", options=list(self.gender_map), command=lambda _v: self._refresh_voice_options()); r += 1
        self.energy_map = {self.tr("energy_calm"): "calm", self.tr("energy_balanced"): "balanced",
                           self.tr("energy_lively"): "lively"}
        inve = {v: k for k, v in self.energy_map.items()}
        f(r, "voice_energy", self.tr("f_voice_energy"), inve.get(ch.get("voice_energy"), inve["lively"]),
          kind="option", options=list(self.energy_map), hint=self.tr("h_voice_energy")); r += 1
        f(r, "voice_name", self.tr("f_voice"), ch.get("voice_name") or self.tr("voice_auto"), kind="option",
          options=[self.tr("voice_auto")], hint=self.tr("h_voice")); r += 1
        self._refresh_voice_options(keep=ch.get("voice_name") or self.tr("voice_auto"))
        prow = ctk.CTkFrame(sf.cur, fg_color="transparent")
        prow.grid(row=r, column=1, sticky="w", padx=8)
        self.preview_btn = self._btn(prow, "🔊 " + self.tr("preview_voice"), self._preview_voice)
        self.preview_btn.pack(side="left")
        r += 1

        self._section(sf, r, "🎨 " + self.tr("sec_style")); r += 1
        rec_pack, rec_fx = style.recommend(ch)
        self.pack_map = {f"⭐ {self.tr('rec_auto')} ({self.tr('pack_' + rec_pack)})": "auto"}
        self.pack_map.update({self.tr("pack_" + k): k for k in style.PACK_NAMES})
        invp = {v: k for k, v in self.pack_map.items()}
        f(r, "style_pack", self.tr("f_style_pack"), invp.get(ch.get("style_pack", "auto"), list(self.pack_map)[0]),
          kind="option", options=list(self.pack_map), hint=self.tr("h_style_pack")); r += 1
        self.fx_map = {f"⭐ {self.tr('rec_auto')} ({self.tr('fx_' + rec_fx)})": "recommended"}
        self.fx_map.update({self.tr("fx_" + k): k for k in ("minimal", "low", "balanced", "high")})
        invf = {v: k for k, v in self.fx_map.items()}
        f(r, "fx_level", self.tr("f_fx_level"), invf.get(ch.get("fx_level", "recommended"), list(self.fx_map)[0]),
          kind="option", options=list(self.fx_map), hint=self.tr("h_fx_level")); r += 1
        f(r, "style_accent", self.tr("f_style_accent"), ch.get("style_accent", ""), hint=self.tr("h_style_accent")); r += 1
        f(r, "editor", self.tr("f_editor"), ch.get("editor", True), kind="switch", hint=self.tr("h_editor")); r += 1
        f(r, "hook_intro", self.tr("f_hook_intro"), ch.get("hook_intro", True), kind="switch",
          hint=self.tr("h_hook_intro")); r += 1
        f(r, "loop_end", self.tr("f_loop_end"), ch.get("loop_end", True), kind="switch", hint=self.tr("h_loop_end")); r += 1
        f(r, "stickers", self.tr("f_stickers"), ch.get("stickers", True), kind="switch", hint=self.tr("h_stickers")); r += 1
        self.sticker_map = {self.tr("src_" + k): k for k in media.STICKER_SOURCES}
        invs = {v: k for k, v in self.sticker_map.items()}
        f(r, "sticker_source", self.tr("f_sticker_source"), invs.get(ch.get("sticker_source", "emoji"),
          list(self.sticker_map)[0]), kind="option", options=list(self.sticker_map),
          hint=self.tr("h_sticker_source")); r += 1
        f(r, "sfx", self.tr("f_sfx"), ch.get("sfx", True), kind="switch", hint=self.tr("h_sfx")); r += 1
        self.sfx_map = {self.tr("src_" + k): k for k in media.SFX_SOURCES}
        invx = {v: k for k, v in self.sfx_map.items()}
        f(r, "sfx_source", self.tr("f_sfx_source"), invx.get(ch.get("sfx_source", "builtin"), list(self.sfx_map)[0]),
          kind="option", options=list(self.sfx_map), hint=self.tr("h_sfx_source")); r += 1
        self.genre_map = {self.tr("genre_" + k): k for k in style.MUSIC_GENRES}
        invgn = {v: k for k, v in self.genre_map.items()}
        f(r, "music_genre", self.tr("f_music_genre"), invgn.get(ch.get("music_genre", "auto"), list(self.genre_map)[0]),
          kind="option", options=list(self.genre_map), hint=self.tr("h_music_genre")); r += 1
        f(r, "thumbnail", self.tr("f_thumbnail"), ch.get("thumbnail", True), kind="switch",
          hint=self.tr("h_thumbnail")); r += 1
        f(r, "video_qc", self.tr("f_video_qc"), ch.get("video_qc", True), kind="switch", hint=self.tr("h_video_qc")); r += 1
        srow = ctk.CTkFrame(sf.cur, fg_color="transparent")
        srow.grid(row=r, column=1, sticky="w", padx=8)
        self.style_preview_btn = self._btn(srow, "🎬 " + self.tr("preview_style"), self._preview_style)
        self.style_preview_btn.pack(side="left")
        r += 1

        self._section(sf, r, self.tr("sec_video")); r += 1
        self.length_map = {self.tr("len_short"): "short", self.tr("len_medium"): "medium", self.tr("len_long"): "long"}
        inv = {v: k for k, v in self.length_map.items()}
        f(r, "video_length", self.tr("f_length"), inv.get(ch["video_length"], inv["medium"]), kind="option",
          options=list(self.length_map)); r += 1
        self.subpos_map = {self.tr("pos_top"): "top", self.tr("pos_center"): "center", self.tr("pos_bottom"): "bottom"}
        inv2 = {v: k for k, v in self.subpos_map.items()}
        f(r, "subtitle_position", self.tr("f_subtitle_pos"), inv2.get(ch["subtitle_position"], inv2["center"]),
          kind="option", options=list(self.subpos_map)); r += 1
        self.captions_map = {self.tr("captions_short"): "short", self.tr("captions_word"): "word"}
        invc = {v: k for k, v in self.captions_map.items()}
        f(r, "captions", self.tr("f_captions"), invc.get(ch.get("captions"), invc["short"]), kind="option",
          options=list(self.captions_map), hint=self.tr("h_captions")); r += 1
        f(r, "font_size", self.tr("f_font_size"), ch["font_size"], kind="option",
          options=["55", "60", "66", "70", "75", "85"]); r += 1
        f(r, "match_visuals", self.tr("f_match_visuals"), ch.get("match_visuals", True), kind="switch",
          hint=self.tr("h_match_visuals")); r += 1
        f(r, "watermark", self.tr("f_watermark"), ch.get("watermark", True), kind="switch",
          hint=self.tr("h_watermark")); r += 1
        f(r, "outro", self.tr("f_outro"), ch.get("outro", True), kind="switch", hint=self.tr("h_outro")); r += 1
        self.music_map = {self.tr("music_none"): "none", self.tr("music_own"): "own",
                          self.tr("music_engine"): "engine", self.tr("music_openverse"): "openverse",
                          self.tr("music_freesound"): "freesound"}
        inv5 = {v: k for k, v in self.music_map.items()}
        f(r, "music", self.tr("f_music"), inv5.get(ch.get("music", "none"), inv5["none"]), kind="option",
          options=list(self.music_map), hint=self.tr("h_music")); r += 1
        f(r, "bgm_volume", self.tr("f_music_volume"), ch["bgm_volume"], kind="option",
          options=["0", "0.1", "0.15", "0.2", "0.3"]); r += 1
        f(r, "music_allow_attribution", self.tr("f_music_cc_by"), ch.get("music_allow_attribution", False),
          kind="switch", hint=self.tr("h_music_cc_by")); r += 1
        f(r, "video_clip_duration", self.tr("f_clip_duration"), ch["video_clip_duration"], kind="option",
          options=["2", "3", "4", "5"], hint=self.tr("h_clip")); r += 1
        f(r, "delete_after_upload", self.tr("f_delete_after"), ch["delete_after_upload"], kind="switch"); r += 1

        self._section(sf, r, self.tr("sec_publish")); r += 1
        f(r, "autopilot", self.tr("autopilot"), ch["autopilot"], kind="switch"); r += 1
        self.tz_map = {self.tr("tz_local"): ""}
        self.tz_map.update({z: z for z in config.TIMEZONES if z})
        invt = {v: k for k, v in self.tz_map.items()}
        f(r, "timezone", self.tr("f_timezone"), invt.get(ch.get("timezone", ""), self.tr("tz_local")), kind="option",
          options=list(self.tz_map), hint=self.tr("h_timezone")); r += 1
        times_hint = self.tr("h_times")
        if ch.get("timezone"):
            times_hint += "\n" + self.tr("local_equiv").format(
                times=", ".join(config.to_local(x, ch["timezone"]) for x in ch["upload_times"]))
        f(r, "upload_times", self.tr("f_upload_times"), ", ".join(ch["upload_times"]), hint=times_hint); r += 1
        f(r, "auto_times", self.tr("f_auto_times"), ch.get("auto_times", False), kind="switch",
          hint=self.tr("h_auto_times")); r += 1
        f(r, "schedule_publish", self.tr("f_schedule_publish"), ch.get("schedule_publish", True), kind="switch",
          hint=self.tr("h_schedule_publish")); r += 1
        f(r, "daily_report_time", self.tr("f_report_time"), ch["daily_report_time"]); r += 1
        self.privacy_map = {self.tr("pv_public"): "public", self.tr("pv_unlisted"): "unlisted",
                            self.tr("pv_private"): "private"}
        inv3 = {v: k for k, v in self.privacy_map.items()}
        f(r, "privacy_status", self.tr("f_privacy"), inv3[ch["privacy_status"]], kind="option",
          options=list(self.privacy_map), hint=self.tr("h_privacy")); r += 1
        self.cat_map = {f"{self.tr(v)} ({k})": k for k, v in CATEGORIES.items()}
        inv4 = {v: k for k, v in self.cat_map.items()}
        f(r, "category_id", self.tr("f_category"), inv4.get(ch["category_id"], list(self.cat_map)[0]),
          kind="option", options=list(self.cat_map)); r += 1
        f(r, "made_for_kids", self.tr("f_kids"), ch["made_for_kids"], kind="switch"); r += 1
        f(r, "contains_synthetic_media", self.tr("f_synthetic"), ch["contains_synthetic_media"], kind="switch",
          hint=self.tr("h_synthetic")); r += 1
        self._section(sf, r, "🛡 " + self.tr("sec_quality")); r += 1
        f(r, "fact_check", self.tr("f_fact_check"), ch.get("fact_check", True), kind="switch",
          hint=self.tr("h_fact_check")); r += 1
        f(r, "review_before_publish", self.tr("f_review"), ch.get("review_before_publish", False), kind="switch",
          hint=self.tr("h_review")); r += 1
        f(r, "quality_loop", self.tr("f_quality_loop"), ch.get("quality_loop", True), kind="switch",
          hint=self.tr("h_quality_loop")); r += 1
        f(r, "research_similar", self.tr("f_research"), ch.get("research_similar", True), kind="switch",
          hint=self.tr("h_research")); r += 1
        f(r, "series", self.tr("f_series"), ch.get("series", True), kind="switch", hint=self.tr("h_series")); r += 1
        f(r, "profanity_filter", self.tr("f_profanity"), ch.get("profanity_filter", True), kind="switch",
          hint=self.tr("h_profanity")); r += 1
        self._section(sf, r, "💬 " + self.tr("sec_community")); r += 1
        f(r, "first_comment", self.tr("f_first_comment"), ch.get("first_comment", True), kind="switch",
          hint=self.tr("h_first_comment")); r += 1
        f(r, "auto_reply", self.tr("f_auto_reply"), ch.get("auto_reply", False), kind="switch",
          hint=self.tr("h_auto_reply")); r += 1
        f(r, "auto_reply_per_day", self.tr("f_reply_limit"), ch.get("auto_reply_per_day", 10), kind="option",
          options=["5", "10", "20", "40"], hint=self.tr("h_reply_limit")); r += 1
        r = self._channel_form14(sf, f, ch, r)
        r = self._channel_form15(sf, f, ch, r)

    def _content_lang_changed(self, value):
        code = value.rsplit("(", 1)[1].rstrip(")")
        self._refresh_voice_options()
        self.cf["region_code"].set(languages.lang(code)["region"])

    def _form_lang(self) -> str:
        return self.cf["content_language"].get().rsplit("(", 1)[1].rstrip(")")

    def _refresh_voice_options(self, keep: str | None = None):
        """Voices of the chosen language and gender; 'automatic' picks the best one for them."""
        if "voice_name" not in self.cf:
            return
        gender = self.gender_map.get(self.cf["voice_gender"].get(), "male")
        voices = [self.tr("voice_auto")] + languages.voices_for(self._form_lang(), gender)
        cur = keep or self.cf["voice_name"].get()
        self.cf["voice_name"].configure(values=voices)
        self.cf["voice_name"].set(cur if cur in voices else voices[0])

    def _form_voice_settings(self) -> dict:
        f = self.cf
        voice = f["voice_name"].get()
        return {"content_language": self._form_lang(),
                "voice_name": "" if voice == self.tr("voice_auto") else voice,
                "voice_gender": self.gender_map.get(f["voice_gender"].get(), "male"),
                "voice_energy": self.energy_map.get(f["voice_energy"].get(), "lively")}

    def _preview_voice(self):
        """Speak a sample line with the voice settings on the form (not saved yet)."""
        trial = dict(self.ch, **self._form_voice_settings())
        text = languages.SAMPLES.get(trial["content_language"], languages.SAMPLES["en"])
        if trial.get("host_signoff") or self.cf["host_signoff"].get().strip():
            text += " " + self.cf["host_signoff"].get().strip()
        self.preview_btn.configure(state="disabled", text="⏳ " + self.tr("preview_making"))

        def work():
            err = None
            try:
                self.engine.mpt.ensure_up()
                dest = config.USER_DIR / "voice_preview.mp3"
                self.engine.mpt.preview_voice(trial, text, dest)
                if sys.platform == "win32":
                    os.startfile(str(dest))
                else:
                    subprocess.Popen(["xdg-open", str(dest)])
            except Exception as e:
                err = str(e)
            self._ui(lambda: self.preview_btn.configure(state="normal", text="🔊 " + self.tr("preview_voice")))
            if err:
                self._ui(lambda: messagebox.showerror(self.tr("preview_voice"), err))
        threading.Thread(target=work, daemon=True, name="voice-preview").start()

    # field -> label key for the Best settings window
    ADVICE_LABELS = {
        "timezone": "f_timezone", "upload_times": "f_upload_times", "schedule_publish": "f_schedule_publish",
        "auto_times": "f_auto_times", "content_language": "f_content_lang", "video_length": "f_length",
        "audience": "f_audience", "trend_queries": "f_trend_queries", "voice_gender": "f_voice_gender",
        "voice_energy": "f_voice_energy", "voice_name": "f_voice", "host_personality": "f_host_personality",
        "style_pack": "f_style_pack", "fx_level": "f_fx_level", "captions": "f_captions", "music": "f_music",
        "music_genre": "f_music_genre", "sfx": "f_sfx", "sfx_source": "f_sfx_source", "editor": "f_editor",
        "stickers": "f_stickers", "sticker_source": "f_sticker_source", "hook_intro": "f_hook_intro",
        "loop_end": "f_loop_end", "match_visuals": "f_match_visuals", "thumbnail": "f_thumbnail",
        "watermark": "f_watermark", "outro": "f_outro", "fact_check": "f_fact_check",
        "quality_loop": "f_quality_loop", "research_similar": "f_research", "video_qc": "f_video_qc",
        "profanity_filter": "f_profanity", "series": "f_series", "first_comment": "f_first_comment",
        # 1.5
        "subtitle_position": "f_subtitle_pos", "font_size": "f_font_size", "bgm_volume": "f_music_volume",
        "video_clip_duration": "f_clip_duration", "category_id": "f_category", "privacy_status": "f_privacy",
        "made_for_kids": "f_kids", "contains_synthetic_media": "f_synthetic", "tone": "f_tone",
        "originality": "f_originality", "sensitive_guard": "f_sensitive", "ab_titles": "f_ab_titles",
        "ab_thumbnails": "f_ab_thumbs", "comment_classify": "f_classify", "comment_moderation": "f_moderation",
        "reply_drafts": "f_reply_drafts", "weekly_report": "f_weekly",
    }

    def _advice_value(self, key, value) -> str:
        if isinstance(value, bool):
            return "✓" if value else "✗"
        if isinstance(value, list):
            return ", ".join(str(x) for x in value)
        if value in (None, ""):
            return {"timezone": self.tr("tz_local"), "voice_name": self.tr("voice_auto")}.get(key, "—")
        prefix = {"style_pack": "pack_", "fx_level": "fx_", "music_genre": "genre_", "sfx_source": "src_",
                  "sticker_source": "src_", "music": "music_", "voice_gender": "gender_", "voice_energy": "energy_",
                  "video_length": "len_", "captions": "captions_", "comment_moderation": "mod_", "tone": "tone_",
                  "privacy_status": "pv_", "subtitle_position": "pos_"}.get(key)
        if prefix:
            name = "rec_auto" if value in ("auto", "recommended") else prefix + str(value)
            label = self.tr(name)
            return label if label != name else str(value)
        if key == "content_language":
            return languages.lang(value)["name"]
        if key == "category_id" and str(value) in CATEGORIES:
            return f"{self.tr(CATEGORIES[str(value)])} ({value})"
        return str(value)[:80]

    def _best_settings(self):
        """1.5: one click sets every setting at once (rules + remembered AI picks); AI refines in the background."""
        self._best_settings_fast()

    def _best_settings_window(self, ch, items):
        diff = advisor.changes(ch, items)
        if not diff:
            messagebox.showinfo(self.tr("best_settings"), self.tr("best_already"))
            return
        win = ctk.CTkToplevel(self)
        win.title("✨ " + self.tr("best_settings"))
        win.geometry("900x640")
        win.transient(self)
        ctk.CTkLabel(win, text=self.tr("best_intro"), wraplength=840, justify="left").pack(
            anchor="w", padx=16, pady=(14, 6))
        body = ctk.CTkScrollableFrame(win, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=10, pady=4)
        locked = set(ch.get("locked") or [])
        picks, locks = {}, {}
        for g in advisor.GROUPS:
            rows = [c for c in diff if c["group"] == g]
            if not rows:
                continue
            box = ctk.CTkFrame(body)
            box.pack(fill="x", padx=4, pady=6)
            head = ctk.CTkFrame(box, fg_color="transparent")
            head.pack(fill="x", padx=8, pady=(8, 2))
            picks[g] = ctk.CTkCheckBox(head, text=self.tr("adv_g_" + g), font=ctk.CTkFont(size=14, weight="bold"),
                                       fg_color=self.accent)
            picks[g].pack(side="left")
            locks[g] = ctk.CTkSwitch(head, text="🔒 " + self.tr("adv_lock"), progress_color=self.accent)
            locks[g].pack(side="right")
            if g in locked:
                locks[g].select()
            else:
                picks[g].select()

            def sync(g=g):
                if locks[g].get():
                    picks[g].deselect()
            locks[g].configure(command=sync)
            for c in rows:
                label = self.tr(self.ADVICE_LABELS.get(c["key"], c["key"]))
                params = dict(c.get("params") or {})
                for k, pre in (("level", "fx_"), ("pack", "pack_"), ("genre", "genre_")):
                    if k in params:
                        params[k] = self.tr(pre + str(params[k]))
                reason = self.tr(c["reason"]).format(**params)
                line = (f"{label}:  {self._advice_value(c['key'], c.get('old'))}  →  "
                        f"{self._advice_value(c['key'], c['value'])}")
                ctk.CTkLabel(box, text=line, anchor="w", justify="left", wraplength=820).pack(
                    anchor="w", padx=34, pady=(2, 0))
                ctk.CTkLabel(box, text=reason, anchor="w", justify="left", wraplength=820, text_color=MUTED,
                             font=ctk.CTkFont(size=11)).pack(anchor="w", padx=34, pady=(0, 4))
        btns = ctk.CTkFrame(win, fg_color="transparent")
        btns.pack(fill="x", padx=16, pady=12)

        def apply():
            ch["locked"] = sorted({g for g in advisor.GROUPS if g in locks and locks[g].get()}
                                  | (locked - set(locks)))
            chosen = {g for g, cb in picks.items() if cb.get()}
            changed = advisor.apply(ch, items, chosen)
            db.for_channel(ch["id"]).kv_set("advice", {"at": time.time(), "changes": []})
            config.save(self.cfg)
            win.destroy()
            self._after_channel_change()
            tz = ch.get("timezone") or ""
            local = ", ".join(config.to_local(x, tz) for x in ch["upload_times"]) if tz else ""
            msg = self.tr("best_applied").format(n=len(changed))
            if tz:
                msg += "\n" + self.tr("local_equiv").format(times=local)
            messagebox.showinfo(self.tr("best_settings"), msg)
        self._btn(btns, self.tr("best_apply"), apply, primary=True, height=38).pack(side="left")
        ctk.CTkButton(btns, text=self.tr("cancel"), fg_color="#444", height=38, command=win.destroy).pack(
            side="left", padx=8)

    def _save_channel(self, quiet=False):
        ch, f = self.ch, self.cf
        times = [x.strip() for x in f["upload_times"].get().split(",") if x.strip()]
        try:
            for x in times + [f["daily_report_time"].get().strip()]:
                dt.datetime.strptime(x, "%H:%M")
        except ValueError:
            messagebox.showerror(self.tr("error"), self.tr("err_time"))
            return
        ch.update({
            "name": f["name"].get().strip() or ch["name"],
            "niche": f["niche"].get().strip(),
            "audience": f["audience"].get().strip(),
            "region_code": f["region_code"].get(),
            "trend_queries": [x.strip() for x in f["trend_queries"].get().split(",") if x.strip()],
            **self._form_voice_settings(),
            "host_name": f["host_name"].get().strip(),
            "host_personality": f["host_personality"].get().strip(),
            "host_signoff": f["host_signoff"].get().strip(),
            "captions": self.captions_map[f["captions"].get()],
            "match_visuals": bool(f["match_visuals"].get()),
            "watermark": bool(f["watermark"].get()),
            "outro": bool(f["outro"].get()),
            "timezone": self.tz_map.get(f["timezone"].get(), ""),
            "auto_times": bool(f["auto_times"].get()),
            "schedule_publish": bool(f["schedule_publish"].get()),
            "quality_loop": bool(f["quality_loop"].get()),
            "research_similar": bool(f["research_similar"].get()),
            "series": bool(f["series"].get()),
            "profanity_filter": bool(f["profanity_filter"].get()),
            "first_comment": bool(f["first_comment"].get()),
            "auto_reply": bool(f["auto_reply"].get()),
            "auto_reply_per_day": int(f["auto_reply_per_day"].get()),
            "video_length": self.length_map[f["video_length"].get()],
            "subtitle_position": self.subpos_map[f["subtitle_position"].get()],
            "font_size": int(f["font_size"].get()),
            "bgm_volume": float(f["bgm_volume"].get()),
            "music": self.music_map[f["music"].get()],
            "fact_check": bool(f["fact_check"].get()),
            "review_before_publish": bool(f["review_before_publish"].get()),
            "video_clip_duration": int(f["video_clip_duration"].get()),
            "delete_after_upload": bool(f["delete_after_upload"].get()),
            "autopilot": bool(f["autopilot"].get()),
            "upload_times": times,
            "daily_report_time": f["daily_report_time"].get().strip(),
            "privacy_status": self.privacy_map[f["privacy_status"].get()],
            "category_id": self.cat_map[f["category_id"].get()],
            "made_for_kids": bool(f["made_for_kids"].get()),
            "contains_synthetic_media": bool(f["contains_synthetic_media"].get()),
            **self._form_style_settings(),
            **self._channel_values14(),
            **self._channel_values15(),
        })
        problems = schema.check_channel(ch)
        if problems:
            messagebox.showwarning(self.tr("error"), "\n".join(problems[:8]))
        config.save(self.cfg)
        self._refresh_channel_menu()
        self._mark_dirty()
        if not quiet:
            if ch.get("timezone"):  # show the new local-time equivalents
                self._render_channel_form()
            messagebox.showinfo(self.tr("saved"), self.tr("channel_saved"))

    def _form_style_settings(self) -> dict:
        f = self.cf
        accent = f["style_accent"].get().strip()
        if accent and not accent.startswith("#"):
            accent = "#" + accent
        return {
            "description": f["description"].get().strip()[:600],
            "style_pack": self.pack_map.get(f["style_pack"].get(), "auto"),
            "fx_level": self.fx_map.get(f["fx_level"].get(), "recommended"),
            "style_accent": accent if len(accent) == 7 else "",
            "editor": bool(f["editor"].get()),
            "hook_intro": bool(f["hook_intro"].get()),
            "loop_end": bool(f["loop_end"].get()),
            "stickers": bool(f["stickers"].get()),
            "sticker_source": self.sticker_map.get(f["sticker_source"].get(), "emoji"),
            "sfx": bool(f["sfx"].get()),
            "sfx_source": self.sfx_map.get(f["sfx_source"].get(), "builtin"),
            "music_genre": self.genre_map.get(f["music_genre"].get(), "auto"),
            "music_allow_attribution": bool(f["music_allow_attribution"].get()),
            "thumbnail": bool(f["thumbnail"].get()),
            "video_qc": bool(f["video_qc"].get()),
        }

    def _preview_style(self):
        """A 5-second sample in the style on the form (not saved yet), with the channel's voice if possible."""
        trial = dict(self.ch, **self._form_voice_settings(), **self._form_style_settings())
        trial["music"] = self.music_map[self.cf["music"].get()]
        self.style_preview_btn.configure(state="disabled", text="⏳ " + self.tr("preview_making"))

        def work():
            err = None
            out = config.USER_DIR / "style_preview" / "style_preview.mp4"
            try:
                narration = None
                try:
                    self.engine.mpt.ensure_up()
                    narration = self.engine.mpt.preview_voice(
                        trial, languages.SAMPLES.get(trial["content_language"], languages.SAMPLES["en"]),
                        out.parent / "voice.mp3")
                except Exception as e:  # the preview still works without the engine (silent)
                    log.info("Style preview without voice: %s", e)
                res = edit.preview(self.cfg, trial, out, narration=narration)
                if not res.get("ok"):
                    raise RuntimeError(res.get("error") or "preview failed")
                if sys.platform == "win32":
                    os.startfile(str(out))
                else:
                    webbrowser.open(out.as_uri())
            except Exception as e:
                err = str(e)[:300]

            def done():
                self.style_preview_btn.configure(state="normal", text="🎬 " + self.tr("preview_style"))
                if err:
                    messagebox.showerror(self.tr("preview_style"), err)
            self._ui(done)
        threading.Thread(target=work, daemon=True).start()

    def _add_channel(self):
        dialog = ctk.CTkInputDialog(text=self.tr("new_channel_name"), title=self.tr("add_channel"))
        name = (dialog.get_input() or "").strip()
        if not name:
            return
        ch = config.new_channel(name)
        self.cfg["channels"].append(ch)
        self.cfg["active_channel"] = ch["id"]
        config.save(self.cfg)
        self._after_channel_change()
        self.tabs.set(self.tab_names["tab_channels"])

    def _delete_channel(self):
        if len(self.cfg["channels"]) == 1:
            messagebox.showinfo(self.tr("delete"), self.tr("cannot_delete_last"))
            return
        ch = self.ch
        if not messagebox.askyesno(self.tr("delete"), self.tr("confirm_delete_channel").format(name=ch["name"])):
            return
        db.close(ch["id"])
        src = config.CHANNELS_DIR / ch["id"]
        if src.exists():  # keep the data, just move it aside
            shutil.move(str(src), str(config.CHANNELS_DIR / f"_deleted_{ch['id']}_{int(time.time())}"))
        self.cfg["channels"] = [c for c in self.cfg["channels"] if c["id"] != ch["id"]]
        self.cfg["active_channel"] = self.cfg["channels"][0]["id"]
        config.save(self.cfg)
        self._after_channel_change()

    def _select_channel_in_list(self):
        sel = self.channels_tree.selection()
        if sel and sel[0] != self.cfg["active_channel"]:
            self.cfg["active_channel"] = sel[0]
            config.save(self.cfg)
            self._after_channel_change()

    def _switch_channel(self, label):
        for ch in self.cfg["channels"]:
            if self._channel_label(ch) == label:
                self.cfg["active_channel"] = ch["id"]
        config.save(self.cfg)
        self._after_channel_change()

    def _after_channel_change(self):
        self._refresh_channel_menu()
        self._render_channel_form()
        self._mark_dirty()

    @staticmethod
    def _channel_label(ch):
        return f"{ch['name']}  ·  {ch['content_language'].upper()}"

    def _refresh_channel_menu(self):
        labels = [self._channel_label(c) for c in self.cfg["channels"]]
        self.channel_menu.configure(values=labels)
        self.channel_menu.set(self._channel_label(self.ch))
        if self.ch.get("autopilot", True):
            self.autopilot.select()
        else:
            self.autopilot.deselect()

    def _connect_youtube(self):
        cid = self.ch["id"]
        if not config.find_client_secret().exists():
            messagebox.showinfo("YouTube", self.tr("need_client_secret"))
            self.tabs.set(self.tab_names["tab_settings"])
            return

        def work():
            try:
                info = youtube_for(cid).connect()
                forget_connection(cid)
                d = db.for_channel(cid)
                d.kv_set("channel", info)
                chan = config.get_channel(self.cfg, cid)
                chan["youtube_title"] = info["title"]
                config.save(self.cfg)
                self._ui(lambda: messagebox.showinfo("YouTube", f"{self.tr('connected')}: {info['title']}"))
            except Exception as e:
                err = str(e)
                self._ui(lambda: messagebox.showerror("YouTube", err))
            self._mark_dirty()
        threading.Thread(target=work, daemon=True).start()

    def _disconnect_youtube(self):
        token = config.channel_dir(self.ch["id"]) / "token.json"
        if token.exists() and messagebox.askyesno("YouTube", self.tr("confirm_disconnect")):
            token.unlink()
            forget_connection(self.ch["id"])
            self.ch["youtube_title"] = ""
            config.save(self.cfg)
            self._mark_dirty()

    # ------------------------------------------------------------- settings
    def _build_settings(self, tab):
        sf = Pager(self, tab, SETTINGS_PAGES)  # 1.5: short sub-tabs
        self.settings_pager = sf
        self.sf: dict = {}
        c = self.cfg
        f = lambda *a, **k: self._form_field(sf, self.sf, *a, **k)  # noqa: E731
        r = 0
        self._section(sf, r, "🎨 " + self.tr("sec_interface")); r += 1
        self.ui_lang_map = {v: k for k, v in UI_LANGUAGES.items()}
        f(r, "ui.language", self.tr("f_ui_lang"), UI_LANGUAGES[c["ui"]["language"]], kind="option",
          options=list(UI_LANGUAGES.values())); r += 1
        self.appearance_map = {self.tr("ap_dark"): "dark", self.tr("ap_light"): "light", self.tr("ap_system"): "system"}
        f(r, "ui.appearance", self.tr("f_appearance"), {v: k for k, v in self.appearance_map.items()}[c["ui"]["appearance"]],
          kind="option", options=list(self.appearance_map)); r += 1
        self.theme_map = {self.tr("theme_" + k): k for k in THEMES}
        f(r, "ui.theme", self.tr("f_theme"), self.tr("theme_" + c["ui"].get("theme", "classic")), kind="option",
          options=list(self.theme_map)); r += 1
        self.accent_map = {self.tr("color_" + k): k for k in ACCENTS}
        f(r, "ui.accent", self.tr("f_accent"), self.tr("color_" + c["ui"]["accent"]), kind="option",
          options=list(self.accent_map)); r += 1
        f(r, "ui.scale", self.tr("f_scale"), f"{int(float(c['ui']['scale']) * 100)}%", kind="option",
          options=["90%", "100%", "110%", "125%", "150%"]); r += 1
        f(r, "ui.animations", self.tr("f_animations"), c["ui"].get("animations", True), kind="switch",
          hint=self.tr("h_animations")); r += 1

        self._section(sf, r, "🤖 " + self.tr("sec_ai")); r += 1
        self.provider_map = {f"{p['name']}{' — ' + self.tr('free') if p['free'] else ''}": k
                             for k, p in PROVIDERS.items()}
        inv = {v: k for k, v in self.provider_map.items()}
        f(r, "llm.provider", self.tr("f_provider"), inv[c["llm"]["provider"]], kind="option",
          options=list(self.provider_map), command=self._provider_changed); r += 1
        f(r, "llm.api_key", self.tr("f_api_key"), "", secret=True); r += 1
        f(r, "llm.model", self.tr("f_model"), "", hint=self.tr("h_model")); r += 1
        f(r, "llm.base_url", self.tr("f_base_url"), "", hint=self.tr("h_base_url")); r += 1
        brow = ctk.CTkFrame(sf.cur, fg_color="transparent")
        brow.grid(row=r, column=1, sticky="w", padx=8)
        ctk.CTkButton(brow, text=self.tr("get_key"), command=self._open_key_page, width=150).pack(side="left")
        ctk.CTkButton(brow, text="📋 " + self.tr("list_models"), command=self._list_models, width=150,
                      fg_color="#444").pack(side="left", padx=6)
        r += 1
        self._active_provider = c["llm"]["provider"]
        self._load_provider_fields(self._active_provider)

        self._section(sf, r, "🎞 " + self.tr("sec_stock")); r += 1
        f(r, "stock.source", self.tr("f_stock_source"), c["stock"]["source"], kind="option",
          options=["pixabay", "pexels", "coverr"]); r += 1
        f(r, "stock.pixabay_api_key", "Pixabay API key", c["stock"]["pixabay_api_key"], secret=True,
          hint="pixabay.com/api/docs — " + self.tr("free")); r += 1
        f(r, "stock.pexels_api_key", "Pexels API key", c["stock"]["pexels_api_key"], secret=True,
          hint="pexels.com/api"); r += 1
        f(r, "stock.coverr_api_key", "Coverr API key", c["stock"]["coverr_api_key"], secret=True,
          hint="coverr.co/developers"); r += 1
        f(r, "stock.music_folder", self.tr("f_music_folder"), c["stock"].get("music_folder", ""),
          hint=self.tr("h_music_folder")); r += 1
        mrow = ctk.CTkFrame(sf.cur, fg_color="transparent")
        mrow.grid(row=r, column=1, sticky="w", padx=8)
        ctk.CTkButton(mrow, text="📁 " + self.tr("pick_folder"), width=150, fg_color="#444",
                      command=self._pick_music_folder).pack(side="left")
        ctk.CTkButton(mrow, text="🎵 " + self.tr("audio_library"), width=190, fg_color="#444",
                      command=lambda: webbrowser.open("https://studio.youtube.com/channel/UC/music")).pack(
            side="left", padx=6)
        r += 1
        self._section(sf, r, "🔊 " + self.tr("sec_media")); r += 1
        m = c.get("media", {})
        f(r, "media.freesound_api_key", "Freesound API key", m.get("freesound_api_key", ""), secret=True,
          hint=self.tr("h_freesound")); r += 1
        for key, label, hint in (("sfx_folder", "f_sfx_folder", "h_sfx_folder"),
                                 ("gif_folder", "f_gif_folder", "h_gif_folder")):
            f(r, f"media.{key}", self.tr(label), m.get(key, ""), hint=self.tr(hint)); r += 1
            ctk.CTkButton(sf.cur, text="📁 " + self.tr("pick_folder"), width=150, fg_color="#444",
                          command=lambda k=key: self._pick_folder_into(f"media.{k}")).grid(
                row=r, column=1, sticky="w", padx=8)
            r += 1

        self._section(sf, r, "🔐 " + self.tr("sec_google")); r += 1
        ctk.CTkButton(sf.cur, text=self.tr("pick_client_secret"), fg_color="#444",
                      command=self._pick_client_secret).grid(row=r, column=0, sticky="w", padx=8, pady=4)
        self.secret_state = ctk.CTkLabel(sf.cur, text="", anchor="w", text_color=MUTED)
        self.secret_state.grid(row=r, column=1, sticky="w", padx=8)
        r += 1

        self._section(sf, r, "⚙ " + self.tr("sec_engine")); r += 1
        m = c["moneyprinter"]
        f(r, "moneyprinter.url", self.tr("f_mpt_url"), m["url"]); r += 1
        f(r, "moneyprinter.folder", self.tr("f_mpt_folder"), m["folder"]); r += 1
        f(r, "moneyprinter.python", self.tr("f_mpt_python"), m["python"]); r += 1
        f(r, "moneyprinter.auto_start", self.tr("f_mpt_autostart"), m["auto_start"], kind="switch"); r += 1
        f(r, "moneyprinter.max_generation_minutes", self.tr("f_mpt_timeout"), m["max_generation_minutes"],
          kind="option", options=["15", "30", "45", "60"]); r += 1
        f(r, "schedule.trend_scan_hours", self.tr("f_trend_hours"), c["schedule"]["trend_scan_hours"],
          kind="option", options=["4", "6", "8", "12", "24"]); r += 1
        f(r, "schedule.stats_refresh_hours", self.tr("f_stats_hours"), c["schedule"]["stats_refresh_hours"],
          kind="option", options=["1", "2", "4", "6", "12"]); r += 1

        self._section(sf, r, "🌿 " + self.tr("sec_eco")); r += 1
        sch = c["schedule"]
        f(r, "moneyprinter.threads", self.tr("f_threads"), str(m.get("threads", 2)), kind="option",
          options=["1", "2", "3", "4", "6", "8"], hint=self.tr("h_threads")); r += 1
        f(r, "moneyprinter.idle_stop_minutes", self.tr("f_idle_stop"), str(m.get("idle_stop_minutes", 10)),
          kind="option", options=["0", "5", "10", "20", "30", "60"], hint=self.tr("h_idle_stop")); r += 1
        f(r, "schedule.pause_on_battery", self.tr("f_pause_battery"), sch.get("pause_on_battery", True),
          kind="switch"); r += 1
        f(r, "schedule.keep_awake", self.tr("f_keep_awake"), sch.get("keep_awake", True), kind="switch"); r += 1
        f(r, "schedule.keep_videos_days", self.tr("f_keep_days"), str(sch.get("keep_videos_days", 14)),
          kind="option", options=["0", "3", "7", "14", "30", "90"], hint=self.tr("h_keep_days")); r += 1
        f(r, "schedule.quota_limit", self.tr("f_quota"), str(sch.get("quota_limit", 10000)), kind="option",
          options=["10000", "20000", "50000", "100000"], hint=self.tr("h_quota_limit")); r += 1

        self._section(sf, r, "⬆ " + self.tr("sec_updates")); r += 1
        v = config.installed_version()
        ctk.CTkLabel(sf.cur, anchor="w", text=f"{APP_NAME}  ·  {self.tr('installed_version')}: v{__version__}"
                     f"  ({v.get('sha', '')[:7] or '-'})  ·  {self.tr('made_by')}: {CREATOR}").grid(
            row=r, column=0, columnspan=3, sticky="w", padx=8)
        r += 1
        ub = ctk.CTkFrame(sf.cur, fg_color="transparent")
        ub.grid(row=r, column=0, columnspan=3, sticky="w", padx=8, pady=4)
        ctk.CTkButton(ub, text=self.tr("check_updates"), command=self._check_update).pack(side="left", padx=(0, 6))
        ctk.CTkButton(ub, text=self.tr("release_notes"), command=self._show_changelog,
                      fg_color="#444").pack(side="left", padx=(0, 6))
        ctk.CTkButton(ub, text=self.tr("open_data_folder"), fg_color="#444",
                      command=lambda: self._open_folder(config.USER_DIR)).pack(side="left")
        r += 1
        ctk.CTkLabel(sf.cur, anchor="w", text_color=MUTED, wraplength=900, justify="left",
                     text=self.tr("data_folder_note").format(path=config.USER_DIR)).grid(
            row=r, column=0, columnspan=3, sticky="w", padx=8)
        r += 1
        f(r, "update.check_on_start", self.tr("f_check_on_start"), c["update"]["check_on_start"], kind="switch"); r += 1
        f(r, "update.github_token", self.tr("f_github_token"), c["update"]["github_token"], secret=True,
          hint=self.tr("h_github_token")); r += 1
        f(r, "update.auto_report", self.tr("f_auto_report"), c["update"].get("auto_report", True), kind="switch",
          hint=self.tr("h_auto_report")); r += 1
        f(r, "update.send_reports", self.tr("f_send_reports"), c["update"].get("send_reports", False), kind="switch",
          hint=self.tr("h_send_reports")); r += 1

        r = self._settings14(sf, f, r)
        btns = sf.footer
        self._btn(btns, "💾 " + self.tr("save"), self._save_settings, primary=True, height=40).pack(side="left", padx=(0, 8))
        ctk.CTkButton(btns, text="🔌 " + self.tr("test_connections"), height=40, command=self._test_all).pack(side="left")

    def _load_provider_fields(self, pid):
        spec = PROVIDERS[pid]
        s = self.cfg["llm"]["providers"].get(pid, {})
        for key, val in (("llm.api_key", s.get("api_key", "")), ("llm.model", s.get("model") or spec.get("model", "")),
                         ("llm.base_url", s.get("base_url") or spec.get("base_url", ""))):
            w = self.sf[key]
            w.configure(state="normal")
            w.delete(0, "end")
            w.insert(0, val)
        self.sf["llm.base_url"].configure(state="normal" if spec["kind"] == "openai" else "disabled")
        self.sf["llm.api_key"].configure(state="disabled" if spec.get("no_key") else "normal")

    def _store_provider_fields(self, pid):
        spec = PROVIDERS[pid]
        s = self.cfg["llm"]["providers"].setdefault(pid, {})
        s["api_key"] = self.sf["llm.api_key"].get().strip()
        s["model"] = self.sf["llm.model"].get().strip()
        if spec["kind"] == "openai":
            s["base_url"] = self.sf["llm.base_url"].get().strip()

    def _provider_changed(self, label):
        self._store_provider_fields(self._active_provider)
        self._active_provider = self.provider_map[label]
        self._load_provider_fields(self._active_provider)

    def _open_key_page(self):
        url = PROVIDERS[self._active_provider].get("key_url")
        if url:
            webbrowser.open(url)

    def _list_models(self):
        self._store_provider_fields(self._active_provider)
        tmp = json.loads(json.dumps(self.cfg))
        tmp["llm"]["provider"] = self._active_provider

        def work():
            try:
                models = LLM(tmp).list_models()
            except Exception as e:
                err = str(e)
                self._ui(lambda: messagebox.showerror(self.tr("f_model"), err))
                return
            self._ui(lambda: self._pick_from_list(self.tr("f_model"), models, self.sf["llm.model"]))
        threading.Thread(target=work, daemon=True).start()

    def _pick_from_list(self, title, items, entry):
        win = ctk.CTkToplevel(self)
        win.title(title)
        win.geometry("420x480")
        win.transient(self)
        lb = tk.Listbox(win, font=("Segoe UI", 11))
        for it in items:
            lb.insert("end", it)
        lb.pack(fill="both", expand=True, padx=10, pady=10)

        def choose(_=None):
            if lb.curselection():
                entry.delete(0, "end")
                entry.insert(0, lb.get(lb.curselection()[0]))
            win.destroy()
        lb.bind("<Double-1>", choose)
        self._btn(win, self.tr("select"), choose, primary=True).pack(pady=(0, 10))

    def _save_settings(self, quiet=False):
        c, s = self.cfg, self.sf
        before = dict(c["ui"])
        c["ui"]["language"] = self.ui_lang_map[s["ui.language"].get()]
        c["ui"]["appearance"] = self.appearance_map[s["ui.appearance"].get()]
        c["ui"]["accent"] = self.accent_map[s["ui.accent"].get()]
        c["ui"]["theme"] = self.theme_map[s["ui.theme"].get()]
        c["ui"]["scale"] = int(s["ui.scale"].get().rstrip("%")) / 100
        c["ui"]["animations"] = bool(s["ui.animations"].get())
        self._store_provider_fields(self._active_provider)
        c["llm"]["provider"] = self._active_provider
        for k in ("source", "pixabay_api_key", "pexels_api_key", "coverr_api_key", "music_folder"):
            c["stock"][k] = s[f"stock.{k}"].get().strip()
        for k in ("url", "folder", "python"):
            c["moneyprinter"][k] = s[f"moneyprinter.{k}"].get().strip()
        c["moneyprinter"]["auto_start"] = bool(s["moneyprinter.auto_start"].get())
        c["moneyprinter"]["max_generation_minutes"] = int(s["moneyprinter.max_generation_minutes"].get())
        c["moneyprinter"]["threads"] = int(s["moneyprinter.threads"].get())
        c["moneyprinter"]["idle_stop_minutes"] = int(s["moneyprinter.idle_stop_minutes"].get())
        for k in ("pause_on_battery", "keep_awake"):
            c["schedule"][k] = bool(s[f"schedule.{k}"].get())
        c["schedule"]["keep_videos_days"] = int(s["schedule.keep_videos_days"].get())
        c["schedule"]["quota_limit"] = int(s["schedule.quota_limit"].get())
        c["schedule"]["trend_scan_hours"] = int(s["schedule.trend_scan_hours"].get())
        c["schedule"]["stats_refresh_hours"] = int(s["schedule.stats_refresh_hours"].get())
        c["update"]["check_on_start"] = bool(s["update.check_on_start"].get())
        c["update"]["auto_report"] = bool(s["update.auto_report"].get())
        c["update"]["send_reports"] = bool(s["update.send_reports"].get())
        c.setdefault("media", {})
        for k in ("freesound_api_key", "sfx_folder", "gif_folder"):
            c["media"][k] = s[f"media.{k}"].get().strip()
        c["update"]["github_token"] = s["update.github_token"].get().strip()
        # Use the stock source that has a key if the chosen one has none.
        if not c["stock"].get(f"{c['stock']['source']}_api_key"):
            for src in ("pixabay", "pexels", "coverr"):
                if c["stock"].get(f"{src}_api_key"):
                    c["stock"]["source"] = src
                    s["stock.source"].set(src)
                    break
        self._save_settings14(c, s)
        config.save(c)
        self.engine.reload(c)
        keys = {k: c["stock"].get(f"{k}_api_key", "") for k in ("pixabay", "pexels", "coverr")}
        threading.Thread(target=self.engine.mpt.write_material_keys, args=(keys,), daemon=True).start()
        self._mark_dirty()
        if before != c["ui"]:
            if messagebox.askyesno(self.tr("saved"), self.tr("restart_needed")):
                self._restart()
            return
        if not quiet:
            messagebox.showinfo(self.tr("saved"), self.tr("settings_saved"))

    def _pick_folder_into(self, key: str):
        folder = filedialog.askdirectory()
        if folder:
            w = self.sf[key]
            w.delete(0, "end")
            w.insert(0, folder)

    def _pick_music_folder(self):
        folder = filedialog.askdirectory(title=self.tr("f_music_folder"))
        if folder:
            w = self.sf["stock.music_folder"]
            w.delete(0, "end")
            w.insert(0, folder)

    def _test_all(self):
        self._save_settings(quiet=True)

        def work():
            lines = []
            try:
                LLM(self.cfg).json("Reply in JSON.", "Say ok.",
                                   {"type": "object", "properties": {"ok": {"type": "boolean"}},
                                    "required": ["ok"], "additionalProperties": False}, max_tokens=2000)
                lines.append(f"✓ {self.tr('ai_works')} ({PROVIDERS[self.cfg['llm']['provider']]['name']})")
                config.save(self.cfg)
            except Exception as e:
                lines.append(f"✗ AI: {e}")
            try:
                info = youtube_for(self.ch["id"]).channel_info()
                lines.append(f"✓ YouTube: {info['title']}")
            except Exception as e:
                lines.append(f"✗ YouTube: {e}")
            st = self.cfg["stock"]
            lines.append(f"✓ {self.tr('stock_key_ok')} ({st['source']})" if st.get(f"{st['source']}_api_key")
                         else f"✗ {self.tr('stock_key_missing')}")
            lines.append(f"✓ {self.tr('engine_ok')}" if self.engine.mpt.is_up() else f"✗ {self.tr('engine_down')}")
            msg = "\n".join(lines)
            self._ui(lambda: messagebox.showinfo(self.tr("test_connections"), msg))
        threading.Thread(target=work, daemon=True).start()

    def _pick_client_secret(self):
        path = filedialog.askopenfilename(title=self.tr("pick_client_secret"), filetypes=[("JSON", "*.json")])
        if not path:
            return
        try:
            data = json.loads(open(path, encoding="utf-8").read())
            if "installed" not in data:
                raise ValueError
        except Exception:
            messagebox.showerror(self.tr("error"), self.tr("bad_client_secret"))
            return
        shutil.copy2(path, config.CLIENT_SECRET_PATH)
        messagebox.showinfo("OK", self.tr("client_secret_saved"))
        self._mark_dirty()

    # ---------------------------------------------------------------- logs
    def _build_logs(self, tab):
        self.log_box = ctk.CTkTextbox(tab, wrap="none", font=ctk.CTkFont(family="Consolas", size=12))
        self.log_box.pack(fill="both", expand=True, padx=4, pady=4)

    # ============================================================ actions
    def _run(self, job):
        if job in ("produce", "trends", "stats", "report") and not is_connected(self.ch["id"], max_age=0):
            messagebox.showinfo("YouTube", self.tr("err_not_connected"))
            self.tabs.set(self.tab_names["tab_channels"])
            return
        if not self.engine.submit(self.ch["id"], job):
            messagebox.showinfo(self.tr("queued"), self.tr("already_queued"))

    def _toggle_pause_all(self):
        sch = self.cfg["schedule"]
        sch["paused"] = not sch.get("paused")
        config.save(self.cfg)
        self._update_pause_btn()
        self._mark_dirty()

    def _update_pause_btn(self):
        if self.cfg["schedule"].get("paused"):
            self.pause_btn.configure(text="▶ " + self.tr("resume_all"), fg_color="#2E7D32", hover_color="#1B5E20")
        else:
            self.pause_btn.configure(text="⏸ " + self.tr("pause_all"), fg_color="#444", hover_color="#333")

    def _toggle_autopilot(self):
        self.ch["autopilot"] = bool(self.autopilot.get())
        config.save(self.cfg)
        if hasattr(self, "cf") and "autopilot" in self.cf:
            (self.cf["autopilot"].select if self.ch["autopilot"] else self.cf["autopilot"].deselect)()
        self._mark_dirty()

    def _open_video(self, tree):
        sel = tree.selection()
        if sel:
            vid = sel[0].split(":")[-1]
            if len(vid) == 11:
                webbrowser.open(f"https://www.youtube.com/shorts/{vid}")

    @staticmethod
    def _open_folder(path):
        path.mkdir(parents=True, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(str(path))
        else:
            subprocess.Popen(["xdg-open", str(path)])

    def _restart(self):
        self._stop_background()
        py = sys.executable
        if sys.platform == "win32" and py.lower().endswith("python.exe"):
            pyw = py[:-10] + "pythonw.exe"
            py = pyw if os.path.exists(pyw) else py
        subprocess.Popen([py, str(config.APP_DIR / "app.py")], cwd=str(config.APP_DIR))
        self.destroy()

    def _auto_report(self):
        """With a GitHub token, new errors are sent in the background (no clicks, no browser)."""
        u = self.cfg["update"]
        token = (u.get("github_token") or "").strip()
        if not token or not u.get("auto_report", True) or getattr(self, "_reporting", False):
            return
        if time.time() < getattr(self, "_next_auto_report", 0):
            return
        auto = errors.pending()
        if not auto:
            return
        self._reporting = True
        self._next_auto_report = time.time() + 600

        def work():
            try:
                for e in auto:          # one issue (or comment) per error type
                    errors.submit(u["repo"], token, f"[Bug] Auto report: {e['where']} {e['type']}",
                                  f"Sent automatically.\n\n{self._env_line()}", "", [e])
                    errors.mark_reported([e["sig"]])
                log.info("Error reports sent automatically: %d", len(auto))
            except Exception as ex:
                log.warning("Automatic error report failed: %s", ex)
                self._next_auto_report = time.time() + 3600
            finally:
                self._reporting = False
                self._ui(self._refresh_bug_badge)
        threading.Thread(target=work, daemon=True, name="auto-report").start()

    def _env_line(self) -> str:
        return (f"UI {self.L} · AI {self.cfg['llm']['provider']} · stock {self.cfg['stock']['source']} · "
                f"channels {len(self.cfg['channels'])} · build "
                f"{config.installed_version().get('sha', '')[:7] or '-'}")

    def _bug_report(self):
        auto = errors.pending()
        win = ctk.CTkToplevel(self)
        win.title(self.tr("report_bug"))
        win.geometry("600x520")
        win.transient(self)
        ctk.CTkLabel(win, text="🐞 " + self.tr("report_bug"), font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=self.accent).pack(pady=(14, 4))
        ctk.CTkLabel(win, text=self.tr("bug_hint"), wraplength=560, justify="left", text_color=MUTED).pack(padx=16)
        if auto:
            lines = "\n".join(f"• {e['where']}: {e['type']} ×{e['count']} — {e['message'][:70]}" for e in auto[-6:])
            ctk.CTkLabel(win, text=self.tr("bug_auto").format(n=len(auto)) + "\n" + lines, wraplength=560,
                         justify="left", anchor="w", text_color="#EF6C00").pack(fill="x", padx=16, pady=(8, 0))
        box = ctk.CTkTextbox(win, height=150, wrap="word")
        box.pack(fill="both", expand=True, padx=16, pady=8)
        include = ctk.CTkCheckBox(win, text=self.tr("bug_include_logs"))
        include.select()
        include.pack(anchor="w", padx=16)

        def parts():
            desc = box.get("1.0", "end").strip()
            logs = ""
            if include.get() and config.LOG_PATH.exists():
                logs = "\n".join(config.LOG_PATH.read_text(encoding="utf-8", errors="replace").splitlines()[-40:])
            extra = self._env_line()
            title = desc.splitlines()[0][:80] if desc else (
                f"Auto report: {auto[-1]['where']} {auto[-1]['type']}" if auto else "Problem report")
            return "[Bug] " + title, f"{desc or '-'}\n\n{extra}", logs

        def send():
            title, desc, logs = parts()
            repo = self.cfg["update"]["repo"]
            token = (self.cfg["update"].get("github_token") or "").strip()
            sigs = [e["sig"] for e in auto]
            if not token:
                webbrowser.open(errors.issue_url(repo, title, desc, logs, auto))
                errors.mark_reported(sigs)
                self._refresh_bug_badge()
                win.destroy()
                return
            send_btn.configure(state="disabled", text="⏳ " + self.tr("bug_sending"))

            def work():
                try:
                    link = errors.submit(repo, token, title, desc, logs, auto)
                except Exception as e:
                    log.warning("Bug report via API failed (%s), opening the browser instead", e)
                    self._ui(lambda: (webbrowser.open(errors.issue_url(repo, title, desc, logs, auto)),
                                           errors.mark_reported(sigs), self._refresh_bug_badge(),
                                           win.destroy()))
                    return
                errors.mark_reported(sigs)
                log.info("Bug report sent: %s", link)
                self._ui(lambda: (self._refresh_bug_badge(), win.destroy(),
                                       messagebox.showinfo(self.tr("report_bug"), self.tr("bug_sent"))))
            threading.Thread(target=work, daemon=True, name="bug-report").start()

        def copy():
            title, desc, logs = parts()
            body = urllib.parse.unquote_plus(
                errors.issue_url(self.cfg["update"]["repo"], title, desc, logs, auto).split("body=", 1)[1].split("&labels=")[0])
            self.clipboard_clear()
            self.clipboard_append(f"{title}\n\n{body}")
            messagebox.showinfo("OK", self.tr("copied"))

        row = ctk.CTkFrame(win, fg_color="transparent")
        row.pack(pady=12)
        send_btn = self._btn(row, self.tr("bug_send"), send, primary=True)
        send_btn.pack(side="left", padx=6)
        ctk.CTkButton(row, text=self.tr("copy"), fg_color="#444", command=copy).pack(side="left", padx=6)

    # -------------------------------------------------------------- update
    def _check_update(self, silent=False):
        def work():
            try:
                info = updater.check(self.cfg)
            except Exception as e:
                if not silent:
                    err = str(e)
                    self._ui(lambda: messagebox.showerror(self.tr("sec_updates"), err))
                return
            self.update_info = info if info["available"] else None

            def show():
                if info["available"]:
                    label = (f"⬆  v{info['version']} " + self.tr("ready_short")) if info.get("version") \
                        else "⬆  " + self.tr("update_available")
                    self.update_btn.configure(text=label)
                    self.update_btn.grid(row=0, column=3, padx=(0, 8))
                    if not silent:
                        self._do_update()
                else:
                    self.update_btn.grid_forget()
                    if not silent:
                        messagebox.showinfo(self.tr("sec_updates"), self.tr("up_to_date"))
            self._ui(show)
        threading.Thread(target=work, daemon=True).start()

    def _do_update(self):
        info = self.update_info
        if not info:
            return
        if self.engine.busy:
            messagebox.showwarning(self.tr("sec_updates"), self.tr("busy_wait"))
            return
        head = f"v{info['version']}" if info.get("version") else info["message"]
        notes = f"\n\n{self.tr('whats_new')}:\n{info['notes']}" if info.get("notes") else ""
        if not messagebox.askyesno(self.tr("update_available"),
                                   f"{self.tr('new_version')}: {head}  ({info['date'][:10]}){notes}\n\n"
                                   f"{self.tr('update_confirm')}"):
            return
        self.status_lbl.configure(text="⏳ " + self.tr("downloading_update"))

        def work():
            try:
                for ch in self.cfg["channels"]:
                    updater.backup_database(config.channel_dir(ch["id"]) / "shortsbot.db", ch["id"])
                src = updater.download(self.cfg, info["latest_sha"])
                updater.launch_helper(self.cfg, src, info)
            except Exception as e:
                err = str(e)
                self._ui(lambda: messagebox.showerror(self.tr("error"), err))
                return
            self._ui(self._close_for_update)
        threading.Thread(target=work, daemon=True).start()

    def _close_for_update(self):
        self._stop_background()
        self.destroy()

    def _changelog_sections(self) -> list[str]:
        path = config.APP_DIR / "CHANGELOG.md"
        if not path.exists():
            return []
        return [s for s in path.read_text(encoding="utf-8").split("\n## ")[1:]]

    def _show_text_window(self, title, heading, text):
        win = ctk.CTkToplevel(self)
        win.title(title)
        win.geometry("560x420")
        win.transient(self)
        ctk.CTkLabel(win, text=heading, font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=self.accent).pack(pady=(16, 6))
        box = ctk.CTkTextbox(win, wrap="word", font=ctk.CTkFont(size=13))
        box.pack(fill="both", expand=True, padx=16, pady=8)
        box.insert("1.0", text)
        box.configure(state="disabled")
        self._btn(win, "OK", win.destroy, primary=True).pack(pady=(0, 16))

    def _show_changelog(self):
        text = "\n\n".join("v" + s.strip() for s in self._changelog_sections())
        self._show_text_window(self.tr("release_notes"), self.tr("release_notes"), text)

    def _whats_new(self):
        seen = self.d.kv_get("seen_version") or db.for_channel(self.cfg["channels"][0]["id"]).kv_get("seen_version")
        for ch in self.cfg["channels"]:
            db.for_channel(ch["id"]).kv_set("seen_version", __version__)
        if seen == __version__ or (not seen and not config.installed_version()):
            return
        sections = self._changelog_sections()
        if sections:
            body = "\n".join(sections[0].splitlines()[1:]).strip()
            self._show_text_window(self.tr("whats_new"), f"🎉 {self.tr('updated_to')} v{__version__}", body)

    def _first_run_hint(self):
        missing = []
        if not LLM(self.cfg).ready():
            missing.append("• " + self.tr("hint_ai"))
        st = self.cfg["stock"]
        if not any(st.get(f"{k}_api_key") for k in ("pixabay", "pexels", "coverr")):
            missing.append("• " + self.tr("hint_stock"))
        if not config.find_client_secret().exists():
            missing.append("• " + self.tr("hint_client_secret"))
        if not youtube_for(self.ch["id"]).is_connected():
            missing.append("• " + self.tr("hint_connect"))
        if missing:
            self.tabs.set(self.tab_names["tab_settings"])
            messagebox.showinfo(self.tr("welcome"), self.tr("welcome_text") + "\n\n" + "\n".join(missing))

    def _on_close(self):
        if self.engine.busy and not messagebox.askyesno(self.tr("quit"), self.tr("quit_busy")):
            return
        self._quit_app()

    # ============================================================= refresh
    def _mark_dirty(self):
        self._dirty = True

    def _poll(self):
        self._poll_n = getattr(self, "_poll_n", 0) + 1
        if self._poll_n % 16 == 1:
            self._refresh_bug_badge()
            self._auto_report()
        while not self.log_q.empty():
            self.log_box.insert("end", self.log_q.get() + "\n")
            self.log_box.see("end")
        busy = self.engine.busy
        text = self.engine.status or self.tr("ready")
        if busy:
            text = "⏳ " + text
        waiting = self.engine.jobs.qsize()
        if waiting:
            text += f"   ({self.tr('in_queue')}: {waiting})"
        self.status_lbl.configure(text=text)
        self.progress.set(self.engine.progress / 100 if busy else (1 if self.engine.progress == 100 else 0))
        self._refresh_mini()
        try:
            self._poll15()
        except Exception as e:  # noqa: BLE001
            log.debug("poll15: %s", e)
        minimized = self.state() in ("iconic", "withdrawn")
        now = time.time()
        if self._dirty and not minimized and now - getattr(self, "_last_refresh", 0) > 3:
            self._dirty = False
            self._last_refresh = now
            try:
                self._refresh_all()
            except Exception as e:
                log.error("UI refresh: %s", e)
        self.after(2000 if minimized else 500, self._poll)

    def _refresh_health(self):
        c, L = self.cfg, self.L
        ok, bad, warn = "#43A047", "#E53935", "#FB8C00"
        st = c["stock"]
        q = quota.used()
        limit = int(c["schedule"].get("quota_limit", 10000))
        items = {
            "ai": (LLM(c).ready(), f"{self.tr('h_ai')}: {PROVIDERS[c['llm']['provider']]['name']}"),
            "stock": (bool(st.get(f"{st['source']}_api_key")), f"{self.tr('h_stock')}: {st['source'].capitalize()}"),
            "yt": (is_connected(self.ch["id"]), "YouTube"),
            "engine": (None if not self.engine.mpt.started_by_us else True,
                       f"{self.tr('h_engine')}: {self.tr('running') if self.engine.mpt.started_by_us else self.tr('sleeping')}"),
            "quota": (q["units"] < limit * 0.85, f"{self.tr('h_quota')}: {num(q['units'], L, True)} / {num(limit, L, True)}"),
        }
        if c["schedule"].get("paused"):
            items["mode"] = (False, "⏸ " + self.tr("paused_all"))
        elif c["schedule"].get("pause_on_battery", True) and power.on_battery():
            items["mode"] = (None, "🔋 " + self.tr("on_battery"))
        else:
            items["mode"] = (True, "⚡ " + self.tr("autopilot_on") if self.ch.get("autopilot", True)
                             else self.tr("autopilot") + ": " + self.tr("off"))
        for key, (state, text) in items.items():
            dot = "●"
            color = ok if state else (warn if state is None else bad)
            self.health[key].configure(text=f"{dot} {text}", text_color=color)

    def _refresh_all(self):
        """1.5: only the page on screen is refreshed; the others when they are opened (fast on a weak PC)."""
        key = self._current_key()
        self._stale = set(self.tab_names) - {key}
        self._refresh_page(key)

    def _refresh_yt_state(self):
        connected = is_connected(self.ch["id"])
        title = self.ch.get("youtube_title")
        self.yt_state.configure(text=(f"✓ {self.tr('connected')}: {title}" if connected and title
                                      else ("✓ " + self.tr("connected") if connected else self.tr("not_connected"))))

    def _refresh_secret_state(self):
        self.secret_state.configure(text="✓ client_secret.json" if config.find_client_secret().exists()
                                    else self.tr("need_client_secret"))

    def _refresh_channels_list(self):
        rows = []
        for ch in self.cfg["channels"]:
            ok = (config.CHANNELS_DIR / ch["id"] / "token.json").exists()
            rows.append((ch["id"], (ch["name"], ch["content_language"].upper(), "✓" if ok else "–")))
        self._fill(self.channels_tree, rows)
        if self.cfg["active_channel"] in self.channels_tree.get_children():
            self.channels_tree.selection_set(self.cfg["active_channel"])

    def _latest_stats(self) -> dict[str, dict]:
        rows = self.d.query(
            "SELECT s.* FROM stats s JOIN (SELECT youtube_id, MAX(taken_at) t FROM stats "
            "GROUP BY youtube_id) m ON m.youtube_id=s.youtube_id AND m.t=s.taken_at")
        return {r["youtube_id"]: r for r in rows}

    def _refresh_ypp(self):
        d, L = db.for_channel(self.ch["id"]), self.L
        y = brain.ypp_progress(d)
        if y:
            self.ypp["subs"][0].configure(text=f"👥 {num(y.get('subs'), L)} / {num(1000, L)}  ·  "
                                              + self.tr("ypp_lite").format(n=num(500, L)))
            self.ypp["subs"][1].set(min(1.0, (y.get("subs") or 0) / 1000))
            self.ypp["views"][0].configure(text=f"▶ {num(y.get('shorts_views'), L, short=True)} / "
                                                f"{num(10_000_000, L, short=True)} {self.tr('ypp_views90')}")
            self.ypp["views"][1].set(min(1.0, (y.get("shorts_views") or 0) / 10_000_000))
        elif time.time() - (d.kv_get("analytics_off") or {}).get("at", 0) < 7 * 86400:
            self.ypp["subs"][0].configure(text=self.tr("ypp_analytics_off"))
        else:
            self.ypp["subs"][0].configure(text=self.tr("ypp_waiting"))
        tz = self.ch.get("timezone")
        hours = brain.best_hours(d, tz=tz)

        def fmt(h):
            t = f"{h['hour']:02d}:00"
            loc = config.to_local(t, tz) if tz else t
            return t if loc == t else f"{t} ({loc})"
        self.best_hours_lbl.configure(
            text="⏰ " + self.tr("best_hours") + ": " + ", ".join(fmt(h) for h in hours[:3])
            if hours else "")

    def _refresh_kpis(self):
        L, d = self.L, self.d
        info = d.kv_get("channel") or {}
        short = lambda v: num(v, L, short=True)  # noqa: E731
        self._count_up(self.kpi["subs"], info.get("subscribers"), short)
        self._count_up(self.kpi["total"], info.get("views"), short)
        daily = self._daily_views(8)
        self._count_up(self.kpi["views7"], sum(v for _, v in daily[-7:]) if daily else None, short)
        rets = [s["avg_view_pct"] for s in self._latest_stats().values() if s.get("avg_view_pct")]
        self.kpi["retention"].configure(text=pct(sum(rets) / len(rets), self.L) if rets else "–")
        start = dt.datetime.combine(dt.date.today(), dt.time()).timestamp()
        n = d.one("SELECT COUNT(*) AS n FROM videos WHERE status='uploaded' AND uploaded_at>=?", (start,))["n"]
        self.kpi["today"].configure(text=f"{n} / {len(self.ch['upload_times'])}")
        self.kpi["next"].configure(text=self._next_slot())
        self._refresh_ypp()

    def _next_slot(self) -> str:
        ch = self.ch
        if not ch.get("autopilot", True):
            return self.tr("off")
        now = config.channel_now(ch)  # slots are in the audience's time zone
        done = self.d.kv_get("slots_done", {})
        for day in (0, 1):
            dd = now.date() + dt.timedelta(days=day)
            for x in sorted(ch["upload_times"]):
                h, m = (int(v) for v in x.split(":"))
                slot = dt.datetime.combine(dd, dt.time(h, m))
                if slot > now and f"{dd:%Y-%m-%d} {x}" not in done:
                    shown = x if not ch.get("timezone") else f"{x} ({config.to_local(x, ch['timezone'])})"
                    return shown if day == 0 else f"{self.tr('tomorrow')} {shown}"
        return "–"

    def _daily_views(self, days: int) -> list[tuple[str, int]]:
        return account.daily_views(self.d, days)

    def _draw_chart(self):
        data = self._daily_views(14)
        L = self.L
        self.chart.show(*charts.area([d[8:10] + "." + d[5:7] for d, _ in data],
                                     [(self.tr("col_views"), [v for _, v in data], self.accent)],
                                     self.chart_theme(), lambda v: num(v, L, short=True), self.tr("no_chart_data")))

    def _refresh_videos(self):
        stats = self._latest_stats()
        groups = actions.video_groups(self.ch, self.d)
        want = next((k for k, v in self.vid_groups.items() if v == self.vid_filter.get()), "all")
        counts = {k: len(v) for k, v in groups.items()}
        kinds = {"long": self.tr("kind_long"), "teaser": self.tr("kind_teaser"), "clip": self.tr("kind_clip")}
        yt_state = {"public": self.tr("vg_public"), "scheduled": self.tr("vg_scheduled"), "private": self.tr("vg_private")}
        rows, dash = [], []
        for g, vids in groups.items():
            for v in vids:
                s = stats.get(v["youtube_id"] or "", {})
                date = dt.datetime.fromtimestamp(v["uploaded_at"] or v["created_at"]).strftime("%d.%m %H:%M")
                ret = pct(s["avg_view_pct"], self.L) if s.get("avg_view_pct") else "–"
                status = yt_state.get(g, self.tr("status_" + v["status"])) if v["status"] == "uploaded" \
                    else self.tr("status_" + v["status"])
                local, aud, left = video_row_times(self.ch, v)
                row = (f"{v['id']}:{v['youtube_id'] or ''}",
                       (date, v["title"] or v["topic"], kinds.get(v.get("kind") or "", "Short"), status, local, aud,
                        left, num(s.get("views"), self.L, short=True), num(s.get("likes"), self.L, short=True), ret,
                        num(s.get("subs_gained"), self.L, short=True)))
                dash.append((v["id"], row))
                if want in ("all", g):
                    rows.append((v["id"], row))
        if want != "scheduled":
            rows.sort(key=lambda x: -x[0])
        self._fill(self.videos_tree, [r for _, r in rows])
        dash.sort(key=lambda x: -x[0])
        self._fill(self.dash_videos, [(iid, (r[0], r[1], r[3], r[7], r[8], r[9])) for _, (iid, r) in dash[:20]])
        self._video_counts = counts

    def _refresh_trends(self):
        d = self.d
        last = d.one("SELECT MAX(scanned_at) AS t FROM trends")
        rows = []
        if last and last["t"]:
            for i, x in enumerate(d.query("SELECT * FROM trends WHERE scanned_at=? ORDER BY views_per_hour DESC "
                                          "LIMIT 100", (last["t"],))):
                rows.append((f"{i}:{x['youtube_id']}", (x["title"], x["channel"], num(x["views"], self.L, short=True),
                                                       num(x["views_per_hour"], self.L, short=True), x["age_hours"])))
        self._fill(self.trends_tree, rows)
        self._fill(self.dash_trends, [(iid, (r[0], r[3])) for iid, r in rows[:20]])
        rep = d.one("SELECT * FROM reports WHERE kind='trend' ORDER BY id DESC LIMIT 1")
        self.trend_text.delete("1.0", "end")
        self.trend_text.insert("1.0", rep["body"] if rep else self.tr("no_trends_yet"))

    def _refresh_reports(self):
        d = self.d
        kinds = {"daily": self.tr("kind_daily"), "trend": self.tr("kind_trend"), "error": self.tr("error")}
        self._fill(self.reports_tree, [
            (str(r["id"]), (dt.datetime.fromtimestamp(r["created_at"]).strftime("%d.%m %H:%M"),
                            kinds.get(r["kind"], r["kind"]), r["title"]))
            for r in d.query("SELECT id, created_at, kind, title FROM reports ORDER BY id DESC LIMIT 200")])

    def _refresh_topics(self):
        src = {"comment": self.tr("src_comment"), "you": self.tr("src_you"), "sen": self.tr("src_you")}
        self._fill(self.topics_tree, [
            (str(r["id"]), (r["topic"], src.get(r["source"], r["source"]),
                            self.tr("used") if r["used"] else self.tr("waiting")))
            for r in self.d.query("SELECT * FROM topics_queue ORDER BY used, id DESC LIMIT 300")])


def run(start_hidden: bool = False):
    App(start_hidden=start_hidden).mainloop()
