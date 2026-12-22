"""v2.0 screens: five pages (Home, Videos, Ideas, Statistics, Settings) instead of thirteen.

Pages are built the first time they are opened, and only the page on screen is refreshed, so the window
opens fast on a weak PC. Everything that is rarely needed lives under Settings -> Advanced.
All numbers come from figures.py and all times are this PC's own clock.
"""

from __future__ import annotations

import datetime as dt
import logging
import re
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import messagebox

import customtkinter as ctk

from . import (account, actions, advisor, analytics, brain, charts, config, errors, figures, languages, power, quota,
               tts)
from .engine import is_connected, youtube_for
from .gui15 import VIVID, Studio15
from .i18n import num, pct
from .llm import LLM, PROVIDERS

log = logging.getLogger("shortsbot")
MUTED = ("#5F6368", "#9AA0A6")
GOOD, WARN, BAD = "#34D399", "#F59E0B", "#EF4444"

NAV = [("tab_dashboard", "🏠"), ("tab_videos", "🎞"), ("tab_ideas", "💡"), ("tab_analytics", "📈"), ("tab_settings", "⚙")]
SUBS = {"tab_videos": ["vd_list", "tab_calendar"], "tab_ideas": ["tab_trends", "tab_topics"],
        "tab_analytics": ["st_numbers", "st_videos", "tab_comments"], "tab_settings": ["set_simple", "set_advanced"]}
ADVANCED = ["tab_channels", "tab_app", "tab_account", "tab_inbox", "tab_reports", "adv_details", "tab_logs"]
VERDICT = {"hit": ("🚀", GOOD), "good": ("👍", GOOD), "normal": ("•", ""), "low": ("👎", WARN), "new": ("⏳", "")}
TOOLS = ["tab_account", "tab_inbox", "tab_reports", "tab_logs"]  # what stays while the app picks the settings itself


class SubPages:
    """A row of sub-tabs whose pages are built the first time they are shown."""

    def __init__(self, app, host, keys: list[str], small: bool = False):
        self.app, self.keys = app, keys
        self.labels = {app.tr(k): k for k in keys}
        self.seg = ctk.CTkSegmentedButton(host, values=list(self.labels), height=28 if small else 34,
                                          font=ctk.CTkFont(size=12 if small else 13, weight="bold"),
                                          command=lambda v: self.show(self.labels[v]))
        self.seg.pack(anchor="w", padx=6, pady=(2, 6))
        self.area = ctk.CTkFrame(host, fg_color="transparent")
        self.area.pack(fill="both", expand=True)
        self.frames: dict[str, ctk.CTkFrame] = {}
        self.key = ""

    def show(self, key: str, refresh: bool = True) -> None:
        if key not in self.keys:
            return
        if self.key in self.frames:
            self.frames[self.key].pack_forget()
        self.key = key
        self.seg.set(next(v for v, k in self.labels.items() if k == key))
        if key not in self.frames:
            f = ctk.CTkFrame(self.area, fg_color="transparent")
            self.frames[key] = f
            self.app._build_leaf(key, f)
        self.frames[key].pack(fill="both", expand=True)
        inner = self.app.subs.get(key)
        if inner is not None and not inner.key:
            inner.show(inner.keys[0], refresh=False)
        if refresh:
            self.app._refresh_visible()

    def drop(self, key: str) -> None:
        """Forget a built page; it is built again with fresh values when it is opened."""
        if key in self.frames:
            self.frames.pop(key).destroy()
            if key == self.key:
                self.key = ""


class Studio20(Studio15):
    _keys_open = False
    cf: dict = {}
    sf: dict = {}

    # ================================================================ pages
    def _build_pages(self) -> None:
        self.subs: dict[str, SubPages] = {}
        self._build_leaf("tab_dashboard", self.tabs.tab(self.tab_names["tab_dashboard"]))

    def _build_leaf(self, key: str, host) -> None:
        build = {
            "tab_dashboard": self._build_home, "vd_list": self._build_videos, "tab_calendar": self._build_calendar,
            "tab_trends": self._build_trends, "tab_topics": self._build_topics, "st_numbers": self._build_numbers,
            "st_videos": self._build_video_stats, "tab_comments": self._build_comments,
            "set_simple": self._build_simple, "set_advanced": self._build_advanced, "tab_channels": self._build_channels,
            "tab_app": self._build_settings, "tab_account": self._build_account, "tab_inbox": self._build_inbox,
            "tab_reports": self._build_reports, "adv_details": self._build_analytics, "tab_logs": self._build_logs,
        }[key]
        build(host)

    def _refreshers(self, key: str) -> list:
        return {
            "tab_dashboard": [self._refresh_home], "vd_list": [self._refresh_videos], "tab_calendar": [self._refresh_calendar],
            "tab_trends": [self._refresh_trends], "tab_topics": [self._refresh_topics],
            "st_numbers": [self._refresh_numbers], "st_videos": [self._refresh_video_stats],
            "tab_comments": [self._refresh_comments], "set_simple": [self._refresh_simple],
            "tab_channels": [self._refresh_channels_list, self._refresh_yt_state], "tab_app": [self._refresh_secret_state],
            "tab_account": [self._refresh_account15], "tab_inbox": [self._refresh_inbox15],
            "tab_reports": [self._refresh_reports], "adv_details": [self._refresh_analytics],
        }.get(key, [])

    def _leaf(self) -> str:
        """The page that is on screen now."""
        page = self._current_key()
        if page not in SUBS:
            return page
        key = self.subs[page].key if page in self.subs else ""
        return self.subs["set_advanced"].key if key == "set_advanced" and "set_advanced" in self.subs else key

    def _on_page(self, name: str) -> None:
        key = self._current_key()
        if key in SUBS and key not in self.subs:
            self.subs[key] = SubPages(self, self.tabs.tab(name), SUBS[key])
            self.subs[key].show(SUBS[key][0], refresh=False)
        self.after(30, self._refresh_visible)

    def _goto(self, key: str) -> None:
        """Open any page or sub-page by its key."""
        page = key if key in dict(NAV) else next((p for p, ks in SUBS.items() if key in ks), "tab_settings")
        self.tabs.set(self.tab_names[page], animate=False)
        if key in SUBS.get(page, []):
            self.subs[page].show(key)
        elif key in ADVANCED:
            self.subs["tab_settings"].show("set_advanced", refresh=False)
            self.subs["set_advanced"].show(key)

    def _refresh_visible(self) -> None:
        for fn in self._refreshers(self._leaf()):
            try:
                fn()
            except Exception as e:  # one broken panel must not stop the others
                log.error("UI refresh %s: %s", getattr(fn, "__name__", fn), e)
                errors.record("ui", e)

    def _build_advanced(self, host) -> None:
        keys = TOOLS if self.ch.get("auto_settings", True) else ADVANCED
        ctk.CTkLabel(host, text=self.tr("adv_hint_auto" if keys is TOOLS else "adv_hint"), text_color=MUTED, font=ctk.CTkFont(size=12)).pack(
            anchor="w", padx=8)
        self.subs["set_advanced"] = SubPages(self, host, keys, small=True)
        self.subs["set_advanced"].show(keys[0], refresh=False)

    def _auto_changed(self) -> None:
        """The owner lets the app choose, or wants to see every setting: the settings pages are built again."""
        self.ch["auto_settings"] = bool(self.s20["auto"].get())
        if not self._save_simple(quiet=True):
            return
        if self.ch["auto_settings"]:
            advisor.auto(self.cfg, self.ch, self.d)
            config.save(self.cfg)
        self._drop_forms("tab_channels", "tab_app", "set_simple")
        self.subs.pop("set_advanced", None)
        self.subs["tab_settings"].drop("set_advanced")
        self.subs["tab_settings"].show("set_simple")
        self.toast("✓ " + self.tr("ss_auto_on" if self.ch["auto_settings"] else "ss_auto_off"), seconds=6)

    def _drop_forms(self, *keys: str) -> None:
        """After saving in one place, the other settings pages are built again with the new values."""
        for key in keys:
            if key == "tab_channels":
                self.cf = {}
            elif key == "tab_app":
                self.sf = {}
            sub = self.subs.get("tab_settings" if key == "set_simple" else "set_advanced")
            if sub is not None:
                sub.drop(key)

    # ================================================================ home
    def _tile(self, parent, col: int, icon: str, label: str, color: str, size: int = 28, wrap: int = 210):
        c = ctk.CTkFrame(parent, fg_color=self.card_color, corner_radius=18)
        c.grid(row=0, column=col, sticky="nsew", padx=4, pady=4)
        parent.grid_columnconfigure(col, weight=1, uniform="tile")
        ctk.CTkLabel(c, text=f"{icon}  {label}", text_color=MUTED, font=ctk.CTkFont(size=12)).pack(
            anchor="w", padx=14, pady=(10, 0))
        v = ctk.CTkLabel(c, text="–", font=ctk.CTkFont(size=size, weight="bold"), text_color=color)
        v.pack(anchor="w", padx=14)
        s = ctk.CTkLabel(c, text="", text_color=MUTED, font=ctk.CTkFont(size=11), justify="left", anchor="w", wraplength=wrap)
        s.pack(anchor="w", padx=14, pady=(0, 10))
        return v, s

    def _build_home(self, tab) -> None:
        tab.grid_columnconfigure(0, weight=3, uniform="h")
        tab.grid_columnconfigure(1, weight=2, uniform="h")
        tab.grid_rowconfigure(3, weight=1)
        # what needs attention (or "everything is fine")
        self.h_note = ctk.CTkFrame(tab, fg_color=self.card_color, corner_radius=16, border_width=2)
        self.h_note.grid(row=0, column=0, columnspan=2, sticky="ew", padx=4, pady=4)
        self.h_note_text = ctk.CTkLabel(self.h_note, text="", anchor="w", justify="left", wraplength=760,
                                        font=ctk.CTkFont(size=14))
        self.h_note_text.pack(side="left", padx=16, pady=12, fill="x", expand=True)
        self.h_note_btn = self._btn(self.h_note, "", lambda: None, primary=True, height=34)
        # next video + the one big button
        nxt = ctk.CTkFrame(tab, fg_color=self.card_color, corner_radius=18)
        nxt.grid(row=1, column=0, columnspan=2, sticky="ew", padx=4, pady=4)
        nxt.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(nxt, text="⏰  " + self.tr("hm_next"), text_color=MUTED, font=ctk.CTkFont(size=12)).grid(
            row=0, column=0, sticky="w", padx=18, pady=(12, 0))
        self.h_next = ctk.CTkLabel(nxt, text="–", font=ctk.CTkFont(size=26, weight="bold"), text_color=self.accent)
        self.h_next.grid(row=1, column=0, sticky="w", padx=18)
        self.h_today = ctk.CTkLabel(nxt, text="", text_color=MUTED, font=ctk.CTkFont(size=13))
        self.h_today.grid(row=2, column=0, sticky="w", padx=18, pady=(0, 12))
        self.h_make = self._btn(nxt, self.tr("btn_produce"), lambda: self._run("produce"), primary=True, height=58,
                                width=280, font=ctk.CTkFont(size=18, weight="bold"), corner_radius=16)
        self.h_make.grid(row=0, column=1, rowspan=3, padx=18, pady=14)
        # four numbers
        row = ctk.CTkFrame(tab, fg_color="transparent")
        row.grid(row=2, column=0, columnspan=2, sticky="ew")
        self.h_kpi = {k: self._tile(row, i, icon, self.tr(label), VIVID[i]) for i, (k, icon, label) in enumerate((
            ("total", "📊", "kpi_total"), ("week", "👁", "hm_week"), ("subs", "👥", "kpi_subs"),
            ("watched", "⏱", "kpi_retention")))}
        c = self._card(tab, "📈 " + self.tr("chart_title"), row=3, column=0, sticky="nsew", padx=4, pady=4)
        self.chart = self._canvas(c, 230)
        v = self._card(tab, "🎞 " + self.tr("recent_videos"), row=3, column=1, sticky="nsew", padx=4, pady=4)
        self.h_videos = self._tree(v, [("v", "", 34), ("title", self.tr("col_title"), 250),
                                       ("views", self.tr("col_views"), 80)], height=9)
        self.h_videos.bind("<Double-1>", lambda e: self._open_video(self.h_videos))
        self.h_health = ctk.CTkLabel(tab, text="", text_color=MUTED, font=ctk.CTkFont(size=11), anchor="w")
        self.h_health.grid(row=4, column=0, columnspan=2, sticky="ew", padx=12, pady=(2, 0))

    def _attention(self) -> tuple[str, str, object, str]:
        """The one thing the owner should know now: (text, button, action, colour)."""
        c, ch, d, tr = self.cfg, self.ch, self.d, self.tr
        if not LLM(c).ready():
            return tr("nt_ai"), tr("nt_fix"), lambda: self._goto("set_simple"), BAD
        if not is_connected(ch["id"]):
            return tr("nt_youtube"), tr("connect_youtube"), self._connect_youtube, BAD
        if c["schedule"].get("paused"):
            return tr("nt_paused"), "▶ " + tr("resume_all"), self._toggle_pause_all, WARN
        n = d.one("SELECT COUNT(*) n FROM videos WHERE status='review'")["n"]
        if n:
            return tr("nt_review").format(n=n), tr("nt_look"), lambda: self._show_group("review"), WARN
        last = d.one("SELECT * FROM videos ORDER BY id DESC LIMIT 1")
        if last and last["status"] == "failed" and time.time() - last["created_at"] < 86400 and not self.engine.busy:
            return (tr("nt_failed").format(e=(last["error"] or "?").strip()[:140]), "↻ " + tr("retry"),
                    lambda: self._retry(last["id"]), BAD)
        high = [a for a in account.open_alerts(d) if a["level"] == "high"]
        if high:
            return "🚨 " + high[0]["title"], tr("nt_look"), lambda: self._goto("tab_account"), WARN
        hit = self._hit()
        if hit:
            return (tr("nt_hit").format(t=(hit["title"] or "")[:70], x=self._x(hit['times'])), "🎬 " + tr("nt_followup"),
                    lambda: self._follow_up(hit), GOOD)
        if not ch.get("autopilot", True):
            return tr("nt_manual"), "", None, WARN
        return "✓ " + tr("nt_fine"), "", None, GOOD

    def _hit(self) -> dict | None:
        done = self.d.kv_get("followups") or []
        hits = [r for r in figures.video_rows(self.d, 30) if r["verdict"] == "hit" and r["youtube_id"] not in done]
        return max(hits, key=lambda r: r["first48"], default=None)

    def _follow_up(self, hit: dict) -> None:
        """A hit deserves a second part: the idea goes to the front of the list and the video starts."""
        d = self.d
        d.kv_set("followups", (d.kv_get("followups") or []) + [hit["youtube_id"]])
        d.execute("INSERT INTO topics_queue(topic,source,added_at) VALUES(?,?,?)",
                  (f"A follow-up to our most watched video \"{hit['title']}\": same subject, a new surprising side of it, "
                   "no repeated facts", "followup", time.time()))
        self._run("produce")
        self._mark_dirty()

    def _retry(self, vid: int) -> None:
        if not actions.retry(self.engine, self.ch, vid):
            self._run("produce")
        self._mark_dirty()

    def _show_group(self, group: str) -> None:
        self._goto("vd_list")
        self.vid_filter.set(self.vid_groups[group])
        self._refresh_videos()

    def _next_video(self) -> tuple[str, str]:
        """(when, detail) of the next video, in this PC's own time."""
        ch = self.ch
        items = [x for x in actions.calendar(self.engine, ch, 7) if x["kind"] in ("slot", "scheduled")
                 and x.get("state") != "skipped" and x["sort"] > time.time()]
        if not ch.get("autopilot", True):
            items = [x for x in items if x["kind"] == "scheduled"]
        if not items:
            return self.tr("off") if not ch.get("autopilot", True) else "–", ""
        it = min(items, key=lambda x: x["sort"])
        when = dt.datetime.fromtimestamp(it["sort"])
        day = (when.date() - dt.date.today()).days
        name = {0: self.tr("today"), 1: self.tr("tomorrow")}.get(day, f"{when:%d.%m}")
        return f"{name} {when:%H:%M}", self._left(it.get("in", "")) + (f"  ·  {it['title'][:70]}" if it.get("title") else "")

    def _next_slot(self) -> str:  # tray and mini window
        return self._next_video()[0]

    def _refresh_home(self) -> None:
        d, L, tr = self.d, self.L, self.tr
        text, button, action, color = self._attention()
        self.h_note.configure(border_color=color)
        self.h_note_text.configure(text=text)
        self.h_note_btn.pack_forget()
        if button:
            self.h_note_btn.configure(text=button, command=action)
            self.h_note_btn.pack(side="right", padx=14, pady=8)
        when, detail = self._next_video()
        self.h_next.configure(text=when)
        start = dt.datetime.combine(dt.date.today(), dt.time()).timestamp()
        n = d.one("SELECT COUNT(*) AS n FROM videos WHERE status='uploaded' AND uploaded_at>=?", (start,))["n"]
        self.h_today.configure(text="   ·   ".join(x for x in (
            detail, tr("hm_today").format(n=n, of=len(self.ch["upload_times"]))) if x))
        self.h_make.configure(state="disabled" if self.engine.busy else "normal",
                              text="⏳ " + tr("hm_working") if self.engine.busy else tr("btn_produce"))
        o = figures.overview(d, 7)
        short = lambda v: num(v, L, short=True)  # noqa: E731
        self._count_up(self.h_kpi["total"][0], o["total"], short)
        self.h_kpi["total"][1].configure(text=tr("nm_total"))
        self._count_up(self.h_kpi["week"][0], o["period"], short)
        self.h_kpi["week"][1].configure(text=self._change_text(o["change"]))
        self._count_up(self.h_kpi["subs"][0], o["subscribers"], short)
        self.h_kpi["subs"][1].configure(text=self._gain_text(o["subs_gain"]))
        self.h_kpi["watched"][0].configure(text=pct(o["watched"]["pct"], L))
        self.h_kpi["watched"][1].configure(text=self._watched_text(o["watched"]))
        self._draw_daily(self.chart, figures.daily(d, 14))
        rows = figures.video_rows(d, 60)[:12]
        self._fill(self.h_videos, [(f"h{i}:{r['youtube_id']}", (VERDICT[r["verdict"]][0], r["title"], short(r["views"])))
                                   for i, r in enumerate(rows)])
        q, limit = quota.used(), int(self.cfg["schedule"].get("quota_limit", 10000))
        st = self.cfg["stock"]
        parts = [f"🤖 {PROVIDERS[self.cfg['llm']['provider']]['name']}",
                 f"🎞 {st['source'].capitalize()} {'✓' if st.get(st['source'] + '_api_key') else '✗'}",
                 f"📊 {tr('h_quota')}: {pct(100 * q['units'] / max(1, limit), L)}"]
        if self.cfg["schedule"].get("pause_on_battery", True) and power.on_battery():
            parts.append("🔋 " + tr("on_battery"))
        self.h_health.configure(text="     ".join(parts))

    # ---------------------------------------------------------------- number texts
    def _x(self, times) -> str:
        """8.4 -> "8,4" where the language writes it that way."""
        text = f"{times:.1f}".removesuffix(".0") if times else ""
        return text if self.L in ("en", "ja", "zh") else text.replace(".", ",")

    def _left(self, countdown: str) -> str:
        """"8h 05m" -> "8 sa 05 dk"."""
        short = {"d": "days_short", "h": "hours_short", "m": "minutes_short"}
        return re.sub(r"(\d+)([dhm])", lambda m: f"{m[1]} {self.tr(short[m[2]])}", countdown or "")

    def _change_text(self, change) -> str:
        if change is None:
            return self.tr("nm_no_compare")
        return ("▲ " if change >= 0 else "▼ ") + pct(abs(change), self.L) + " " + self.tr("an_vs_prev")

    def _gain_text(self, gain) -> str:
        return "" if gain is None else ("+" if gain >= 0 else "") + num(gain, self.L) + " " + self.tr("nm_in_period")

    def _watched_text(self, w: dict) -> str:
        if w["pct"] is None:
            return self.tr("nm_watched_none")
        return self.tr("nm_watched" if w["enough"] else "nm_watched_few").format(n=w["videos"], of=w["of"])

    def _draw_daily(self, chart, daily: list[dict]) -> None:
        L = self.L
        chart.show(*charts.area([x["day"][8:10] + "." + x["day"][5:7] for x in daily],
                                [(self.tr("col_views"), [x["views"] for x in daily], self.accent)],
                                self.chart_theme(), lambda v: num(v, L, short=True), self.tr("no_chart_data")))

    # ================================================================ statistics: numbers
    def _build_numbers(self, tab) -> None:
        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.pack(fill="x", padx=4)
        self.n_days = {self.tr("nm_days").format(n=n): n for n in (7, 28, 90)}
        self.n_period = ctk.CTkSegmentedButton(top, values=list(self.n_days), command=lambda _v: self._refresh_numbers())
        self.n_period.set(list(self.n_days)[0])
        self.n_period.pack(side="left", padx=2)
        ctk.CTkButton(top, text="↻ " + self.tr("nm_refresh"), width=110, fg_color="#444",
                      command=lambda: self._run("stats")).pack(side="right", padx=4)
        self.n_updated = ctk.CTkLabel(top, text="", text_color=MUTED, font=ctk.CTkFont(size=11))
        self.n_updated.pack(side="right", padx=8)
        body = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure((0, 1), weight=1, uniform="n")
        row = ctk.CTkFrame(body, fg_color="transparent")
        row.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.n_kpi = {k: self._tile(row, i, icon, self.tr(label), VIVID[i], size=26, wrap=170)
                      for i, (k, icon, label) in enumerate((
                          ("total", "📊", "kpi_total"), ("period", "👁", "nm_period"), ("per", "🎯", "nm_per_video"),
                          ("watched", "⏱", "kpi_retention"), ("subs", "👥", "kpi_subs")))}
        c = self._card(body, "📈 " + self.tr("nm_daily"), row=1, column=0, columnspan=2, sticky="nsew", padx=4, pady=4)
        self.n_chart = self._canvas(c, 230)
        self.n_estimate = ctk.CTkLabel(c, text="", text_color=MUTED, font=ctk.CTkFont(size=11))
        self.n_estimate.pack(anchor="w", padx=14, pady=(0, 8))
        m = self._card(body, "💡 " + self.tr("nm_meaning"), row=2, column=0, sticky="nsew", padx=4, pady=4)
        self.n_text = ctk.CTkLabel(m, text="", justify="left", anchor="nw", wraplength=480, font=ctk.CTkFont(size=14))
        self.n_text.pack(fill="both", expand=True, padx=14, pady=(6, 14))
        b = self._card(body, "🏆 " + self.tr("nm_better"), row=2, column=1, sticky="nsew", padx=4, pady=4)
        self.n_groups = {self.tr("nm_by_look"): "look", self.tr("nm_by_format"): "format", self.tr("nm_by_day"): "weekday"}
        self.n_by = ctk.CTkSegmentedButton(b, values=list(self.n_groups), command=lambda _v: self._refresh_groups())
        self.n_by.set(list(self.n_groups)[0])
        self.n_by.pack(anchor="w", padx=12, pady=6)
        self.n_cmp = self._tree(b, [("title", self.tr("an_group"), 170), ("n", self.tr("tab_videos"), 70),
                                    ("v", self.tr("nm_first48"), 110), ("w", self.tr("col_ret"), 90)], height=6)
        self.n_cmp_note = ctk.CTkLabel(b, text="", text_color=MUTED, justify="left", wraplength=460,
                                       font=ctk.CTkFont(size=11))
        self.n_cmp_note.pack(anchor="w", padx=14, pady=(0, 10))
        y = self._card(body, "💵 " + self.tr("ypp_title"), row=3, column=0, columnspan=2, sticky="ew", padx=4, pady=4)
        self.ypp = {}
        for key in ("subs", "views"):
            lbl = ctk.CTkLabel(y, text="–", anchor="w", font=ctk.CTkFont(size=13))
            lbl.pack(fill="x", padx=14, pady=(4, 0))
            bar = ctk.CTkProgressBar(y, height=8, progress_color=self.accent)
            bar.set(0)
            bar.pack(fill="x", padx=14, pady=(0, 10))
            self.ypp[key] = (lbl, bar)

    def _refresh_numbers(self) -> None:
        d, L, tr = self.d, self.L, self.tr
        days = self.n_days[self.n_period.get()]
        o = figures.overview(d, days)
        short = lambda v: num(v, L, short=True)  # noqa: E731
        self._count_up(self.n_kpi["total"][0], o["total"], short)
        self.n_kpi["total"][1].configure(text=tr("nm_total"))
        self._count_up(self.n_kpi["period"][0], o["period"], short)
        self.n_kpi["period"][1].configure(text=self._change_text(o["change"]))
        self._count_up(self.n_kpi["per"][0], o["per_video"], short)
        self.n_kpi["per"][1].configure(text=tr("nm_per_sub").format(n=o["videos"]))
        self.n_kpi["watched"][0].configure(text=pct(o["watched"]["pct"], L))
        self.n_kpi["watched"][1].configure(text=self._watched_text(o["watched"]))
        self._count_up(self.n_kpi["subs"][0], o["subscribers"], short)
        self.n_kpi["subs"][1].configure(text=self._gain_text(o["subs_gain"]))
        self._draw_daily(self.n_chart, o["daily"])
        self.n_estimate.configure(text=tr("nm_estimate") if o["estimated_days"] else "")
        self.n_updated.configure(text=tr("nm_updated").format(t=f"{dt.datetime.fromtimestamp(o['updated']):%d.%m %H:%M}")
                                 if o["updated"] else "")
        self.n_text.configure(text="\n\n".join(self._meaning(o)))
        self._refresh_groups()
        self._refresh_ypp()

    def _meaning(self, o: dict) -> list[str]:
        """Two to four plain sentences about the numbers; nothing is said without enough data."""
        tr, L, out = self.tr, self.L, []
        if o["change"] is not None:
            out.append(tr("mn_up" if o["change"] >= 10 else "mn_down" if o["change"] <= -10 else "mn_same").format(
                p=pct(abs(o["change"]), L)))
        w = o["watched"]
        if w["enough"]:
            out.append(tr("mn_watch_good" if w["pct"] >= 70 else "mn_watch_mid" if w["pct"] >= 50 else "mn_watch_low")
                       .format(p=pct(w["pct"], L)))
        rows = figures.video_rows(self.d, 90)
        best = max((r for r in rows if r["times"]), key=lambda r: r["times"], default=None)
        if best and best["times"] >= 1.5:
            out.append(tr("mn_best").format(t=(best["title"] or "")[:60], x=self._x(best['times'])))
        hours = brain.best_hours(self.d)
        if hours:
            out.append(tr("mn_hours").format(h=", ".join(f"{h['hour']:02d}:00" for h in hours[:3])))
        return out or [tr("mn_few")]

    def _refresh_groups(self) -> None:
        L, tr, by = self.L, self.tr, self.n_groups[self.n_by.get()]
        rows = analytics.compare(self.d, by)
        name = lambda g: tr("day_" + g) if by == "weekday" else tr("look_" + g) if by == "look" else g  # noqa: E731
        self._fill(self.n_cmp, [(f"g{i}", (("★ " if r["enough"] and i == 0 else "") + name(r["group"]), r["videos"],
                                           num(r["views_48h"], L, short=True),
                                           pct(r["median_pct"], L))) for i, r in enumerate(rows)])
        ready = sum(1 for r in rows if r["enough"])
        self.n_cmp_note.configure(text=tr("nm_enough" if ready >= 2 else "nm_not_enough").format(n=figures.MIN_GROUP))

    def _refresh_ypp(self) -> None:
        d, L, tr = self.d, self.L, self.tr
        y = brain.ypp_progress(d)
        if not y:
            off = time.time() - (d.kv_get("analytics_off") or {}).get("at", 0) < 7 * 86400
            self.ypp["subs"][0].configure(text=tr("ypp_analytics_off" if off else "ypp_waiting"))
            return
        self.ypp["subs"][0].configure(text=f"👥 {num(y.get('subs'), L)} / {num(1000, L)}  ·  "
                                           + tr("ypp_lite").format(n=num(500, L)))
        self.ypp["subs"][1].set(min(1.0, (y.get("subs") or 0) / 1000))
        self.ypp["views"][0].configure(text=f"▶ {num(y.get('shorts_views'), L, short=True)} / "
                                            f"{num(10_000_000, L, short=True)} {tr('ypp_views90')}")
        self.ypp["views"][1].set(min(1.0, (y.get("shorts_views") or 0) / 10_000_000))

    # ================================================================ statistics: videos
    def _build_video_stats(self, tab) -> None:
        tab.grid_columnconfigure(0, weight=3, uniform="v")
        tab.grid_columnconfigure(1, weight=2, uniform="v")
        tab.grid_rowconfigure(0, weight=1)
        left = self._card(tab, row=0, column=0, sticky="nsew", padx=4, pady=4)
        ctk.CTkLabel(left, text=self.tr("vs_hint"), text_color=MUTED, justify="left", wraplength=620,
                     font=ctk.CTkFont(size=12)).pack(anchor="w", padx=14, pady=(10, 2))
        self.vs_tree = self._tree(left, [("date", self.tr("col_date"), 70), ("title", self.tr("col_title"), 180),
                                         ("verdict", self.tr("vs_result"), 130), ("views", self.tr("col_views"), 80),
                                         ("ret", self.tr("col_ret"), 85)], height=18)
        self.vs_tree.bind("<<TreeviewSelect>>", lambda e: self._show_video_stats())
        self.vs_tree.bind("<Double-1>", lambda e: self._open_video(self.vs_tree))
        right = self._card(tab, "🔎 " + self.tr("vs_why"), row=0, column=1, sticky="nsew", padx=4, pady=4)
        self.vs_title = ctk.CTkLabel(right, text=self.tr("vs_pick"), justify="left", anchor="w", wraplength=400,
                                     font=ctk.CTkFont(size=15, weight="bold"))
        self.vs_title.pack(fill="x", padx=14, pady=(8, 2))
        self.vs_text = ctk.CTkLabel(right, text="", justify="left", anchor="nw", wraplength=400, font=ctk.CTkFont(size=13))
        self.vs_text.pack(fill="x", padx=14, pady=4)
        self.vs_chart = self._canvas(right, 200)

    def _refresh_video_stats(self) -> None:
        L, sel = self.L, self.vs_tree.selection()
        rows = figures.video_rows(self.d, 90)
        self._vs = {f"s:{r['youtube_id']}": r for r in rows}
        self._fill(self.vs_tree, [(iid, (
            f"{dt.datetime.fromtimestamp(r['live_at']):%d.%m}", r["title"],
            f"{VERDICT[r['verdict']][0]} {self.tr('vd_' + r['verdict'])}" + (f" · {self._x(r['times'])}×" if r["times"] else ""),
            num(r["views"], L, short=True), pct(r.get("avg_view_pct"), L) if r.get("avg_view_pct") else "–"))
            for iid, r in self._vs.items()])
        if sel and sel[0] in self._vs:
            self.vs_tree.selection_set(sel[0])
        else:
            self.vs_title.configure(text=self.tr("vs_pick" if rows else "mn_few"))
            self.vs_text.configure(text="")
            self.vs_chart.show(*charts.area([], [], self.chart_theme(), str, ""))

    def _show_video_stats(self) -> None:
        sel = self.vs_tree.selection()
        r = self._vs.get(sel[0]) if sel else None
        if not r:
            return
        tr, L, vid = self.tr, self.L, r["youtube_id"]
        self.vs_title.configure(text=r["title"])
        lines = [tr("vx_" + r["verdict"]).format(x=self._x(r['times']))]
        if r.get("avg_view_pct"):
            k = "good" if r["avg_view_pct"] >= 70 else "mid" if r["avg_view_pct"] >= 50 else "low"
            lines.append(tr("vx_watch_" + k).format(p=pct(r["avg_view_pct"], L)))
        self.vs_text.configure(text="\n\n".join(lines))
        saved = (self.d.kv_get("curves") or {}).get(vid)
        self._draw_curve(saved, r, lines)
        if saved and time.time() - saved["at"] < 86400 or not is_connected(self.ch["id"]):
            return
        cid, d = self.ch["id"], self.d

        def work():
            curve = youtube_for(cid).retention_curve(vid, dt.date.fromtimestamp(r["live_at"]))
            new = {"at": time.time(), "points": curve}
            keep = dict(sorted((d.kv_get("curves") or {}).items(), key=lambda kv: -kv[1]["at"])[:40])
            d.kv_set("curves", {**keep, vid: new})

            def done():
                now = self.vs_tree.selection()
                if now and now[0] == f"s:{vid}":
                    self._draw_curve(new, r, lines)
            self._ui(done)

        def safe():
            try:
                work()
            except Exception as e:  # noqa: BLE001 - too few views or Analytics is off: the text above stays
                log.info("Retention curve: %s", str(e)[:200])
        threading.Thread(target=safe, daemon=True, name="curve").start()

    def _draw_curve(self, saved: dict | None, r: dict, lines: list[str]) -> None:
        tr, L = self.tr, self.L
        pts = [tuple(p) for p in (saved or {}).get("points") or []]
        v = self.d.one("SELECT script FROM videos WHERE youtube_id=?", (r["youtube_id"],)) or {}
        secs = max(8.0, len((v.get("script") or "").split()) / 2.6)  # spoken words per second
        x = figures.explain_retention(pts, secs)
        out = list(lines)
        if x:
            out.append(tr("vx_start").format(p=pct(x["start"], L)))
            if x["drop"] >= 8:
                out.append(tr("vx_drop").format(s=round(x['drop_at']), p=pct(x["drop"], L)))
        elif not pts:
            out.append(tr("vx_no_curve"))
        self.vs_text.configure(text="\n\n".join(out))
        step = max(1, len(pts) // 25)
        some = sorted(pts)[::step]
        self.vs_chart.show(*charts.area([f"{a * secs:.0f}s" for a, _ in some],
                                        [(tr("vx_still"), [b * 100 for _, b in some], VIVID[2])], self.chart_theme(),
                                        lambda n: pct(n, L), tr("no_chart_data")))

    # ================================================================ videos: extra actions
    def _more_menu(self, button) -> None:
        m = tk.Menu(self, tearoff=0)
        for text, cmd in (("↻ " + self.tr("retry"), self._retry_selected), ("⏰ " + self.tr("delay_1h"), self._delay_selected),
                          ("⏹ " + self.tr("cal_cancel"), self._cancel_selected),
                          (self.tr("open_videos_folder"),
                           lambda: self._open_folder(config.channel_dir(self.ch["id"]) / "videos"))):
            m.add_command(label=text, command=cmd)
        m.tk_popup(button.winfo_rootx(), button.winfo_rooty() + button.winfo_height())

    # ================================================================ ideas: trends
    def _build_trends(self, tab) -> None:
        tab.grid_columnconfigure(0, weight=3, uniform="t")
        tab.grid_columnconfigure(1, weight=2, uniform="t")
        tab.grid_rowconfigure(0, weight=1)
        left = self._card(tab, "🔥 " + self.tr("tr_title"), row=0, column=0, sticky="nsew", padx=4, pady=4)
        ctk.CTkLabel(left, text=self.tr("tr_hint"), text_color=MUTED, justify="left", wraplength=580,
                     font=ctk.CTkFont(size=12)).pack(anchor="w", padx=14)
        bar = ctk.CTkFrame(left, fg_color="transparent")
        bar.pack(fill="x", padx=10, pady=(6, 0))
        self._btn(bar, "➕ " + self.tr("tr_add"), self._trend_to_topic, primary=True).pack(side="left", padx=2)
        ctk.CTkButton(bar, text="↻ " + self.tr("tr_scan"), fg_color="#444", command=lambda: self._run("trends")).pack(
            side="left", padx=6)
        self.trend_when = ctk.CTkLabel(bar, text="", text_color=MUTED, font=ctk.CTkFont(size=11))
        self.trend_when.pack(side="right", padx=6)
        self.trends_tree = self._tree(left, [("x", self.tr("tr_times"), 90), ("title", self.tr("col_title"), 200),
                                             ("channel", self.tr("col_channel"), 130), ("views", self.tr("col_views"), 80),
                                             ("age", self.tr("tr_age"), 80)], height=18)
        self.trends_tree.bind("<Double-1>", lambda e: self._open_video(self.trends_tree))
        right = self._card(tab, "🧠 " + self.tr("tr_themes"), row=0, column=1, sticky="nsew", padx=4, pady=4)
        self.theme_box = ctk.CTkFrame(right, fg_color="transparent")
        self.theme_box.pack(fill="x", padx=10, pady=4)
        self.trend_text = ctk.CTkTextbox(right, wrap="word", fg_color="transparent", font=ctk.CTkFont(size=13))
        self.trend_text.pack(fill="both", expand=True, padx=8, pady=8)

    def _add_idea(self, text: str, source: str = "trend") -> None:
        self.d.execute("INSERT INTO topics_queue(topic,source,added_at) VALUES(?,?,?)", (text, source, time.time()))
        self.toast("💡 " + self.tr("tr_added"), actions=[(self.tr("tab_topics"), lambda: self._goto("tab_topics"))], seconds=5)

    def _trend_to_topic(self) -> None:
        sel = self.trends_tree.selection()
        if not sel:
            messagebox.showinfo(self.tr("tab_trends"), self.tr("select_row"))
            return
        for iid in sel:
            self._add_idea(f"Our own take on the subject of \"{self.trends_tree.item(iid)['values'][1]}\"")

    def _refresh_trends(self) -> None:
        d, L = self.d, self.L
        last = d.one("SELECT MAX(scanned_at) AS t FROM trends")
        rows = d.query("SELECT * FROM trends WHERE scanned_at=? ORDER BY COALESCE(score, 0) DESC, views_per_hour DESC "
                       "LIMIT 60", (last["t"],)) if last and last["t"] else []
        self.trend_when.configure(text=f"{dt.datetime.fromtimestamp(last['t']):%d.%m %H:%M}" if rows else "")

        def age(h):
            return f"{round(h)} {self.tr('hours_short')}" if h < 48 else f"{round(h / 24)} {self.tr('days_short')}"
        self._fill(self.trends_tree, [(f"{i}:{x['youtube_id']}", (
            f"{self._x(x['multiple'])}×" if x.get("multiple") else "–", x["title"], x["channel"], num(x["views"], L, short=True),
            age(x["age_hours"] or 0))) for i, x in enumerate(rows)])
        for w in self.theme_box.winfo_children():
            w.destroy()
        for th in ((d.kv_get("trend_themes") or {}).get("rows") or [])[:5]:
            r = ctk.CTkFrame(self.theme_box, fg_color="transparent")
            r.pack(fill="x", pady=2)
            ctk.CTkLabel(r, text=f"🔥 {th['theme'].title()}", font=ctk.CTkFont(size=14, weight="bold")).pack(side="left", padx=4)
            ctk.CTkLabel(r, text=self.tr("tr_channels").format(n=th["channels"]), text_color=MUTED,
                         font=ctk.CTkFont(size=11)).pack(side="left", padx=4)
            ctk.CTkButton(r, text="➕", width=34, height=26, fg_color="#444",
                          command=lambda x=th["theme"]: self._add_idea(x)).pack(side="right")
        rep = d.one("SELECT * FROM reports WHERE kind='trend' ORDER BY id DESC LIMIT 1")
        self.trend_text.delete("1.0", "end")
        self.trend_text.insert("1.0", rep["body"] if rep else self.tr("no_trends_yet"))

    # ================================================================ simple settings
    def _build_simple(self, tab) -> None:
        host = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        host.pack(fill="both", expand=True)
        host.grid_columnconfigure((0, 1), weight=1, uniform="s")
        ch, c, tr = self.ch, self.cfg, self.tr
        self.s20: dict = {}

        def card(title, row, col):
            box = self._card(host, title, row=row, column=col, sticky="nsew", padx=5, pady=5)
            f = ctk.CTkFrame(box, fg_color="transparent")
            f.pack(fill="both", expand=True, padx=4, pady=(2, 10))
            f.grid_columnconfigure(1, weight=1)
            return f

        def field(f, r, key, label, value, **k):
            cell = ctk.CTkFrame(f, fg_color="transparent")
            cell.grid(row=r, column=0, sticky="nw", padx=(10, 6), pady=6)
            ctk.CTkLabel(cell, text=label, font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w")
            if k.get("hint"):
                ctk.CTkLabel(cell, text=k["hint"], text_color=MUTED, wraplength=210, justify="left",
                             font=ctk.CTkFont(size=11)).pack(anchor="w")
            if k.get("options"):
                w = ctk.CTkOptionMenu(f, values=k["options"], command=k.get("command"), width=230, dynamic_resizing=False)
                w.set(value)
            elif isinstance(value, bool):
                w = ctk.CTkSwitch(f, text="", progress_color=self.accent, command=k.get("command"))
                w.select() if value else w.deselect()
            else:
                w = ctk.CTkEntry(f, show="•" if k.get("secret") else "")
                w.insert(0, value)
            w.grid(row=r, column=1, sticky="w" if k.get("options") or isinstance(value, bool) else "ew", padx=8, pady=8)
            self.s20[key] = w
            return w

        auto = bool(ch.get("auto_settings", True))
        # 1 channel
        f = card("📺 " + tr("ss_channel"), 0, 0)
        row = ctk.CTkFrame(f, fg_color="transparent")
        row.grid(row=0, column=0, columnspan=2, sticky="ew", padx=8, pady=4)
        self.s20_secret = ctk.CTkButton(row, text=tr("pick_client_secret"), command=self._pick_client_secret)
        self.s20_connect = self._btn(row, tr("connect_youtube"), self._connect_youtube, primary=True)
        self.s20_yt = ctk.CTkLabel(row, text="", anchor="w")
        self.s20_yt.pack(side="right", padx=8)
        field(f, 1, "niche", tr("ss_topic"), ch["niche"], hint=tr("ss_topic_h"))
        self.s_langs = {v["name"]: k for k, v in languages.CONTENT_LANGUAGES.items()}
        field(f, 2, "lang", tr("ss_lang"), languages.lang(ch["content_language"])["name"], options=list(self.s_langs))
        self.s_gender = {tr("gender_male"): "male", tr("gender_female"): "female"}
        field(f, 3, "gender", tr("ss_voice"), _label(self.s_gender, ch.get("voice_gender", "male")),
              options=list(self.s_gender))

        # 2 publishing
        f = card("📅 " + tr("ss_publish"), 0, 1)
        n = str(min(6, max(1, len(ch["upload_times"]))))
        field(f, 0, "count", tr("ss_count"), n, options=[str(i) for i in range(1, 7)], command=self._count_changed)
        self.s20_times = list(ch["upload_times"])
        cell = ctk.CTkLabel(f, text=tr("ss_times"), font=ctk.CTkFont(size=13, weight="bold"))
        cell.grid(row=1, column=0, sticky="nw", padx=(10, 6), pady=6)
        self.s20_times_lbl = ctk.CTkLabel(f, text="", justify="left", wraplength=260)
        self.s20_times_lbl.grid(row=1, column=1, sticky="w", padx=8, pady=6)
        self._show_times()
        field(f, 2, "review", tr("ss_review"), bool(ch.get("review_before_publish", False)), hint=tr("ss_review_h"))

        # 3 everything else is the app's job
        f = card("✨ " + tr("ss_auto"), 1, 0)
        field(f, 0, "auto", tr("ss_auto_switch"), auto, hint=tr("ss_auto_h"), command=self._auto_changed)
        ctk.CTkLabel(f, text=tr("ss_auto_list") if auto else tr("ss_auto_off"), justify="left", anchor="w", wraplength=440,
                     text_color=MUTED).grid(row=1, column=0, columnspan=2, sticky="w", padx=10, pady=(4, 0))

        # 4 keys: what is set up stays out of the way
        f = card("🔑 " + tr("ss_keys"), 1, 1)
        providers = c["llm"]["providers"]
        now = c["llm"]["provider"]
        self.s_ai = {f"{tr('free').capitalize()}: Gemini": "gemini", f"{tr('best')}: Claude": "claude"}
        if now not in self.s_ai.values():
            self.s_ai[PROVIDERS[now]["name"]] = now
        self._s_ai_keys = {p: providers.get(p, {}).get("api_key", "") for p in self.s_ai.values()}
        self._s_ai_now = now
        self.s_voice = {tr("ss_voice_free"): "free", f"{tr('best')}: ElevenLabs": "elevenlabs"}
        stock_key = f"{c['stock']['source']}_api_key"
        missing = not LLM(c).ready() or not c["stock"].get(stock_key)
        if not (missing or self._keys_open):
            ctk.CTkLabel(f, text=f"✓ {PROVIDERS[now]['name']}\n✓ {c['stock']['source'].capitalize()}\n✓ "
                                 + _label(self.s_voice, ch.get("voice_engine", "free")), justify="left",
                         text_color=GOOD).grid(row=0, column=0, sticky="w", padx=12, pady=6)
            ctk.CTkButton(f, text=tr("ss_keys_open"), fg_color="#444", command=self._open_keys).grid(
                row=1, column=0, sticky="w", padx=10, pady=(4, 0))
        else:
            field(f, 0, "ai", tr("ss_ai"), _label(self.s_ai, now), options=list(self.s_ai), hint=tr("ss_ai_h"),
                  command=self._ai20)
            field(f, 1, "ai_key", tr("ss_ai_key"), self._s_ai_keys[now], secret=True)
            ctk.CTkButton(f, text=tr("get_key"), width=130, fg_color="#444", command=lambda: webbrowser.open(
                PROVIDERS[self._s_ai_now]["key_url"])).grid(row=2, column=1, sticky="w", padx=8)
            field(f, 3, "stock_key", c["stock"]["source"].capitalize(), c["stock"].get(stock_key, ""), secret=True)
            field(f, 4, "engine", tr("ss_engine"), _label(self.s_voice, ch.get("voice_engine", "free")),
                  options=list(self.s_voice), hint=tr("ss_engine_h"), command=lambda _v: self._voice20())
            field(f, 5, "voice_key", tr("ss_voice_key"), c["media"].get("elevenlabs_api_key", ""), secret=True)
            self.s20_vkey = ctk.CTkButton(f, text=tr("get_key"), width=130, fg_color="#444",
                                          command=lambda: webbrowser.open(tts.KEY_URL))
            self.s20_vkey.grid(row=6, column=1, sticky="w", padx=8)
            self._voice20()

        foot = ctk.CTkFrame(tab, fg_color="transparent")
        foot.pack(fill="x", padx=8, pady=(4, 8))
        self._btn(foot, tr("save"), self._save_simple, primary=True, height=42, width=150).pack(side="left")
        self.s20_listen = ctk.CTkButton(foot, text="🔊 " + tr("preview_voice"), height=42, fg_color="#444",
                                        command=self._listen20)
        self.s20_listen.pack(side="left", padx=8)
        ctk.CTkButton(foot, text=tr("check_updates"), height=42, fg_color="#444", command=self._check_update).pack(side="left")
        from .gui import CREATOR
        ctk.CTkLabel(foot, text=f"{tr('made_by')}: {CREATOR}", text_color=MUTED, font=ctk.CTkFont(size=12)).pack(
            side="right", padx=8)
        self._refresh_simple()

    def _open_keys(self) -> None:
        if self._save_simple(quiet=True):
            self._keys_open = True
            self._drop_forms("set_simple")
            self.subs["tab_settings"].show("set_simple")
            self._keys_open = False

    def _show_times(self) -> None:
        self.s20_times_lbl.configure(text="  ·  ".join(self.s20_times) + "\n" + self.tr("ss_times_auto"))

    def _refresh_simple(self) -> None:
        if not self.s20 or not self.s20_yt.winfo_exists():
            return
        self.s20_secret.pack_forget()
        self.s20_connect.pack_forget()
        ok = is_connected(self.ch["id"])
        if ok:
            self.s20_yt.configure(text=f"✓ {self.tr('connected')}: {self.ch.get('youtube_title') or self.ch['name']}",
                                  text_color=GOOD)
        else:
            has = config.find_client_secret().exists()
            (self.s20_connect if has else self.s20_secret).pack(side="left")
            self.s20_yt.configure(text=self.tr("not_connected"), text_color=BAD)

    def _count_changed(self, value: str) -> None:
        worked = [h["hour"] for h in brain.best_hours(self.d)[:3]]
        self.s20_times = languages.upload_times(self.ch.get("region_code") or "US", int(value), worked)
        self._show_times()

    def _ai20(self, label: str) -> None:
        w = self.s20["ai_key"]
        self._s_ai_keys[self._s_ai_now] = w.get().strip()
        self._s_ai_now = self.s_ai[label]
        w.delete(0, "end")
        w.insert(0, self._s_ai_keys[self._s_ai_now])

    def _voice20(self) -> None:
        paid = self.s_voice[self.s20["engine"].get()] == "elevenlabs"
        self.s20["voice_key"].configure(state="normal" if paid else "disabled")
        self.s20_vkey.configure(state="normal" if paid else "disabled")

    def _save_simple(self, quiet: bool = False) -> bool:
        s, ch, c, tr = self.s20, self.ch, self.cfg, self.tr
        lang = self.s_langs[s["lang"].get()]
        gender = self.s_gender[s["gender"].get()]
        if lang != ch["content_language"] or gender != ch.get("voice_gender"):
            ch.update(voice_name="", eleven_voice="")  # a voice of the new language / gender
        ch.update(niche=s["niche"].get().strip() or ch["niche"], content_language=lang, voice_gender=gender,
                  upload_times=list(self.s20_times), review_before_publish=bool(s["review"].get()))
        if "ai_key" in s:  # the keys are on screen
            self._s_ai_keys[self._s_ai_now] = s["ai_key"].get().strip()
            c["llm"]["provider"] = self._s_ai_now
            for p, key in self._s_ai_keys.items():
                c["llm"]["providers"].setdefault(p, {})["api_key"] = key
            c["stock"][f"{c['stock']['source']}_api_key"] = s["stock_key"].get().strip()
            c["media"]["elevenlabs_api_key"] = s["voice_key"].get().strip()
            ch["voice_engine"] = self.s_voice[s["engine"].get()]
        config.save(c)
        self.engine.reload(c)
        self._drop_forms("tab_channels", "tab_app")
        self._refresh_channel_menu()
        self._mark_dirty()
        if not quiet:
            self._drop_forms("set_simple")
            self.subs["tab_settings"].show("set_simple")
            self.toast("✓ " + tr("settings_saved"), seconds=4)
        return True

    def _listen20(self) -> None:
        if not self._save_simple(quiet=True):
            return
        trial, cfg, tr = dict(self.ch), self.cfg, self.tr
        text = languages.SAMPLES.get(trial["content_language"], languages.SAMPLES["en"])
        self.s20_listen.configure(state="disabled", text="⏳ " + tr("preview_making"))

        def reset():
            if self.s20_listen.winfo_exists():
                self.s20_listen.configure(state="normal", text="🔊 " + tr("preview_voice"))

        def work():
            from .gui14 import open_path
            open_path(str(tts.preview(cfg, self.engine.mpt, trial, text, config.USER_DIR / "voice_preview.mp3")))
            self._ui(reset)
        threading.Thread(target=self._safe(work, reset), daemon=True, name="voice-preview").start()


def _label(options: dict, value) -> str:
    return next((k for k, v in options.items() if v == value), next(iter(options)))


__all__ = ["Studio20", "NAV"]
