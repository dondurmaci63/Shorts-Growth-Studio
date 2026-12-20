"""v1.4 screens: calendar/queue, comments, analytics, video editor, v1.4 settings, tray + mini window.

A mixin for gui.App so the main window file stays readable. Everything here uses actions.py, the same
code the web panel uses, so the window and the panel always behave the same.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import os
import sys
import threading
import webbrowser
from tkinter import filedialog, messagebox

import customtkinter as ctk

from . import actions, analytics, autostart, config, db, drive, updater
from .i18n import num, pct

log = logging.getLogger("shortsbot")
MUTED = ("#5F6368", "#9AA0A6")
APP_NAME = "SG Studio"


def _ts(t: float | None) -> str:
    return dt.datetime.fromtimestamp(t).strftime("%d.%m %H:%M") if t else ""


class Studio14:
    # =========================================================== calendar / queue
    def _build_calendar(self, tab):
        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.pack(fill="x", padx=6, pady=(2, 0))
        ctk.CTkLabel(top, text=self.tr("cal_hint"), text_color=MUTED).pack(side="left")
        bar = ctk.CTkFrame(tab, fg_color="transparent")
        bar.pack(fill="x", padx=6, pady=4)
        b = lambda text, cmd, **k: ctk.CTkButton(bar, text=text, command=cmd, width=10, **k).pack(  # noqa: E731
            side="left", padx=3)
        b("⏭ " + self.tr("cal_skip"), self._cal_skip, fg_color="#444")
        b("⏰ +30 " + self.tr("minutes_short"), lambda: self._cal_delay(30), fg_color="#444")
        b("⏰ +1 " + self.tr("hours_short"), lambda: self._cal_delay(60), fg_color="#444")
        b("⬆ " + self.tr("priority_up"), self._cal_priority, fg_color="#444")
        b("✗ " + self.tr("cal_cancel"), self._cal_cancel, fg_color="#B71C1C", hover_color="#7F0000")
        b("🎞 " + self.tr("make_long_now"), lambda: self._run("longform"))
        b("✂ " + self.tr("clip_from_file"), self._clip_from_file)
        b("📰 " + self.tr("news_now"), lambda: self._run("news"))
        self.cal_tree = self._tree(tab, [
            ("when", self.tr("cal_when_aud"), 150), ("local", self.tr("cal_when_local"), 120),
            ("in", self.tr("cal_in"), 90), ("kind", self.tr("cal_kind"), 120), ("title", self.tr("col_title"), 420),
            ("state", self.tr("col_status"), 130)], height=20)

    def _cal_item(self) -> dict | None:
        sel = self.cal_tree.selection()
        if not sel:
            messagebox.showinfo(self.tr("tab_calendar"), self.tr("select_row"))
            return None
        return self._cal_items.get(sel[0])

    def _cal_skip(self):
        it = self._cal_item()
        if not it:
            return
        if it["kind"] == "slot":
            actions.skip_slot(self.ch, it["key"], it["state"] != "skipped")
        else:
            messagebox.showinfo(self.tr("tab_calendar"), self.tr("only_slots"))
        self._mark_dirty()

    def _cal_delay(self, minutes: int):
        it = self._cal_item()
        if not it:
            return
        if it["kind"] == "slot":
            actions.delay_slot(self.ch, it["key"], minutes)
        elif it["kind"] == "scheduled":
            self._bg(lambda: actions.delay(self.engine, self.ch, it["id"], minutes))
        else:
            messagebox.showinfo(self.tr("tab_calendar"), self.tr("only_slots"))
        self._mark_dirty()

    def _cal_priority(self):
        it = self._cal_item()
        if it and it["kind"] == "waiting":
            actions.set_priority(self.ch, it["id"], int(it.get("priority") or 0) + 1)
            self._mark_dirty()

    def _cal_cancel(self):
        it = self._cal_item()
        if not it:
            return
        if it["kind"] == "job":
            self.engine.cancel_job(self.ch["id"], it["key"])
        elif it["kind"] in ("scheduled", "waiting"):
            if messagebox.askyesno(self.tr("cal_cancel"), self.tr("confirm_cancel")):
                self._bg(lambda: actions.cancel(self.engine, self.ch, it["id"]))
        elif it["kind"] == "slot":
            actions.skip_slot(self.ch, it["key"], True)
        elif it["kind"] in ("tiktok", "instagram"):
            self.d.execute("UPDATE publications SET status='cancelled' WHERE id=? AND status='queued'", (it["id"],))
        self._mark_dirty()

    def _clip_from_file(self):
        path = filedialog.askopenfilename(title=self.tr("clip_from_file"),
                                          filetypes=[("Video", "*.mp4 *.mov *.mkv *.webm *.avi"), ("*", "*")])
        if path:
            self.engine.submit(self.ch["id"], f"clips:{path}")
            messagebox.showinfo(self.tr("clip_from_file"), self.tr("clips_started"))

    def _refresh_calendar(self):
        kinds = {"slot": "🕒 " + self.tr("cal_slot"), "scheduled": "📅 YouTube", "waiting": "👀 " + self.tr("status_review"),
                 "job": "⚙ " + self.tr("cal_job"), "tiktok": "🎵 TikTok", "instagram": "📸 Instagram"}
        states = {"planned": self.tr("cal_planned"), "skipped": self.tr("cal_skipped"), "delayed": self.tr("cal_delayed"),
                  "scheduled": self.tr("yt_scheduled"), "review": self.tr("status_review"),
                  "queued": self.tr("cal_queued")}
        self._cal_items, rows = {}, []
        for i, it in enumerate(actions.calendar(self.engine, self.ch, 7)):
            iid = f"c{i}"
            self._cal_items[iid] = it
            title = it.get("title") or ""
            if it["kind"] == "job":
                base = it["key"].partition(":")[0]
                title = self.tr("job_" + base)
            rows.append((iid, (it.get("when", ""), it.get("local", ""), it.get("in", ""), kinds.get(it["kind"], it["kind"]),
                               title, states.get(it["state"], it["state"]) + (f" · {it['detail']}" if it.get("detail") else ""))))
        self._fill(self.cal_tree, rows)

    # =========================================================== comments
    def _build_comments(self, tab):
        tab.grid_columnconfigure(0, weight=3)
        tab.grid_columnconfigure(1, weight=2)
        tab.grid_rowconfigure(0, weight=1)
        left = self._card(tab, "💬 " + self.tr("cm_inbox"), row=0, column=0, sticky="nsew", padx=4, pady=4)
        self.cm_tree = self._tree(left, [("author", self.tr("cm_author"), 110), ("title", self.tr("cm_comment"), 330),
                                         ("cat", self.tr("cm_category"), 100), ("state", self.tr("col_status"), 100)],
                                  height=14)
        self.cm_tree.bind("<<TreeviewSelect>>", lambda e: self._cm_selected())
        ctk.CTkLabel(left, text=self.tr("cm_draft"), anchor="w").pack(fill="x", padx=12)
        self.cm_draft = ctk.CTkTextbox(left, height=80, wrap="word")
        self.cm_draft.pack(fill="x", padx=10, pady=(0, 4))
        bar = ctk.CTkFrame(left, fg_color="transparent")
        bar.pack(fill="x", padx=8, pady=(0, 10))
        self._btn(bar, "✓ " + self.tr("cm_send"), self._cm_send, primary=True).pack(side="left", padx=3)
        ctk.CTkButton(bar, text="✗ " + self.tr("reject"), fg_color="#444", command=self._cm_reject).pack(side="left", padx=3)
        ctk.CTkButton(bar, text="📚 " + self.tr("cm_to_faq"), fg_color="#444", command=self._cm_to_faq).pack(side="left", padx=3)
        ctk.CTkLabel(bar, text=self.tr("cm_hint"), text_color=MUTED, font=ctk.CTkFont(size=11)).pack(side="left", padx=8)

        right = ctk.CTkFrame(tab, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        ideas = self._card(right, "💡 " + self.tr("cm_ideas"), row=0, column=0, sticky="nsew", padx=4, pady=4)
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)
        self.idea_tree = self._tree(ideas, [("title", self.tr("cm_idea"), 260), ("votes", "👍", 50)], height=7)
        self._btn(ideas, "➜ " + self.tr("cm_idea_to_topic"), self._idea_to_topic).pack(anchor="w", padx=10, pady=(0, 10))
        faq = self._card(right, "📚 FAQ", row=1, column=0, sticky="nsew", padx=4, pady=4)
        self.faq_tree = self._tree(faq, [("title", self.tr("cm_question"), 200), ("ans", self.tr("cm_answer"), 200),
                                         ("uses", "#", 40)], height=5)
        row = ctk.CTkFrame(faq, fg_color="transparent")
        row.pack(fill="x", padx=8, pady=(0, 10))
        self.faq_q = ctk.CTkEntry(row, placeholder_text=self.tr("cm_question"))
        self.faq_q.pack(side="left", fill="x", expand=True, padx=2)
        self.faq_a = ctk.CTkEntry(row, placeholder_text=self.tr("cm_answer"))
        self.faq_a.pack(side="left", fill="x", expand=True, padx=2)
        ctk.CTkButton(row, text="＋", width=34, command=self._faq_add).pack(side="left", padx=2)

    def _cm_selected(self):
        sel = self.cm_tree.selection()
        if not sel:
            return
        r = self.d.one("SELECT draft, text FROM comments WHERE comment_id=?", (sel[0],))
        self.cm_draft.delete("1.0", "end")
        self.cm_draft.insert("1.0", (r or {}).get("draft") or "")

    def _cm_send(self):
        sel = self.cm_tree.selection()
        text = self.cm_draft.get("1.0", "end").strip()
        if not sel or not text:
            return
        cid = sel[0]

        def work():
            ok = actions.approve_reply(self.engine, self.ch, cid, text)
            if not ok:
                log.warning(self.tr("cm_send_failed"))
        self._bg(work)

    def _cm_reject(self):
        for cid in self.cm_tree.selection():
            actions.reject_reply(self.ch, cid)
        self._mark_dirty()

    def _cm_to_faq(self):
        sel = self.cm_tree.selection()
        text = self.cm_draft.get("1.0", "end").strip()
        if sel and text:
            q = (self.d.one("SELECT text FROM comments WHERE comment_id=?", (sel[0],)) or {}).get("text") or ""
            actions.add_faq(self.ch, q[:300], text[:500])
            self._mark_dirty()

    def _faq_add(self):
        q, a = self.faq_q.get().strip(), self.faq_a.get().strip()
        if q and a:
            actions.add_faq(self.ch, q, a)
            self.faq_q.delete(0, "end")
            self.faq_a.delete(0, "end")
            self._mark_dirty()

    def _idea_to_topic(self):
        for iid in self.idea_tree.selection():
            actions.idea_to_topic(self.ch, int(iid))
        self._mark_dirty()

    def _refresh_comments(self):
        d = self.d
        cats = {k: self.tr("cat_" + k) for k in ("question", "praise", "criticism", "spam", "abuse", "suggestion", "other", "own")}
        rows = []
        for r in d.query("SELECT comment_id, author, text, category, draft_status, moderation FROM comments "
                         "WHERE draft_status='pending' OR moderation IS NOT NULL ORDER BY fetched_at DESC LIMIT 200"):
            state = (self.tr("cm_flagged") if r["moderation"] == "flagged" else
                     self.tr("cm_held") if r["moderation"] == "held" else self.tr("cm_pending"))
            rows.append((r["comment_id"], (r["author"] or "", (r["text"] or "").replace("\n", " ")[:200],
                                           cats.get(r["category"] or "", r["category"] or ""), state)))
        self._fill(self.cm_tree, rows)
        self._fill(self.idea_tree, [(str(r["id"]), (r["text"], r["votes"])) for r in
                                    d.query("SELECT id, text, votes FROM ideas WHERE used=0 ORDER BY votes DESC, id DESC LIMIT 50")])
        self._fill(self.faq_tree, [(str(r["id"]), (r["question"], r["answer"], r["uses"])) for r in
                                   d.query("SELECT id, question, answer, uses FROM faq ORDER BY uses DESC, id DESC LIMIT 100")])

    # =========================================================== analytics
    def _build_analytics(self, tab):
        tab.grid_columnconfigure((0, 1), weight=1)
        tab.grid_rowconfigure((1, 2), weight=1)
        hc = self._card(tab, "❤ " + self.tr("an_health"), row=0, column=0, columnspan=2, sticky="ew", padx=4, pady=4)
        row = ctk.CTkFrame(hc, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=(4, 10))
        self.an_score = ctk.CTkLabel(row, text="–", font=ctk.CTkFont(size=34, weight="bold"), text_color=self.accent)
        self.an_score.pack(side="left", padx=(0, 16))
        self.an_parts = ctk.CTkLabel(row, text="", justify="left", anchor="w")
        self.an_parts.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(row, text="📨 " + self.tr("an_send_weekly"), command=lambda: self._run("weekly"),
                      fg_color="#444").pack(side="right")
        ctk.CTkLabel(hc, text=self.tr("an_ctr_note"), text_color=MUTED, wraplength=1100, justify="left",
                     font=ctk.CTkFont(size=11)).pack(anchor="w", padx=12, pady=(0, 8))
        c1 = self._card(tab, "📊 " + self.tr("an_compare"), row=1, column=0, sticky="nsew", padx=4, pady=4)
        self.an_by = ctk.CTkSegmentedButton(c1, values=[self.tr("an_by_format"), self.tr("an_by_weekday"),
                                                        self.tr("an_by_kind"), self.tr("an_by_source")],
                                            command=lambda _v: self._refresh_analytics())
        self.an_by.set(self.tr("an_by_format"))
        self.an_by.pack(anchor="w", padx=10, pady=4)
        self.an_cmp = self._tree(c1, [("title", self.tr("an_group"), 160), ("n", "#", 40),
                                      ("vph", self.tr("an_vph"), 90), ("ret", self.tr("col_ret"), 80)], height=8)
        c2 = self._card(tab, "🆎 " + self.tr("an_ab"), row=1, column=1, sticky="nsew", padx=4, pady=4)
        self.an_ab = self._tree(c2, [("title", self.tr("col_title"), 300), ("kind", self.tr("cal_kind"), 80),
                                     ("res", self.tr("an_result"), 120)], height=8)
        c3 = self._card(tab, "🔭 " + self.tr("an_competitors"), row=2, column=0, sticky="nsew", padx=4, pady=4)
        self.an_comp = self._tree(c3, [("name", self.tr("col_name"), 150), ("subs", self.tr("kpi_subs"), 80),
                                       ("views", self.tr("an_avg_views"), 90), ("title", self.tr("an_top_video"), 220)],
                                  height=6)
        ctk.CTkLabel(c3, text=self.tr("an_competitors_hint"), text_color=MUTED,
                     font=ctk.CTkFont(size=11)).pack(anchor="w", padx=12, pady=(0, 8))
        c4 = self._card(tab, "🌐 " + self.tr("an_platforms"), row=2, column=1, sticky="nsew", padx=4, pady=4)
        self.an_pub = self._tree(c4, [("title", self.tr("col_title"), 260), ("pl", self.tr("an_platform"), 90),
                                      ("state", self.tr("col_status"), 110), ("when", self.tr("col_date"), 100)], height=6)

    def _refresh_analytics(self):
        d, L = self.d, self.L
        h = analytics.health(d, self.ch)
        self.an_score.configure(text=f"{h['score']}")
        self.an_parts.configure(text="   ".join(f"{self.tr('hp_' + k)}: {v}" for k, v in h["parts"].items())
                                + (f"\n{h['tip']}" if h.get("tip") else ""))
        by = {self.tr("an_by_format"): "format", self.tr("an_by_weekday"): "weekday", self.tr("an_by_kind"): "kind",
              self.tr("an_by_source"): "source"}.get(self.an_by.get(), "format")
        def label(g):
            if by == "weekday":
                return self.tr("day_" + g)
            return {"long": self.tr("kind_long"), "teaser": self.tr("kind_teaser"), "clip": self.tr("kind_clip"),
                    "short": "Short"}.get(g, g) if by == "kind" else g
        self._fill(self.an_cmp, [(f"g{i}", (label(r["group"]), r["videos"], num(r["median_vph"], L, True),
                                            pct(r["median_pct"], L) if r.get("median_pct") else "–"))
                                 for i, r in enumerate(analytics.compare(d, by))])
        rows = []
        for r in d.query("SELECT a.id, a.kind, a.done, a.winner, a.current, v.title FROM ab_tests a "
                         "LEFT JOIN videos v ON v.id=a.video_id ORDER BY a.id DESC LIMIT 60"):
            res = (self.tr("ab_running_b") if r["current"] == 1 else self.tr("ab_running_a")) if not r["done"] else \
                ("B ✓" if r["winner"] == 1 else ("A ✓" if r["winner"] == 0 else "–"))
            kind = self.tr("col_title") if r["kind"] == "title" else self.tr("kind_thumb")
            rows.append((str(r["id"]), (r["title"] or "", kind, res)))
        self._fill(self.an_ab, rows)
        self._fill(self.an_comp, [(f"k{i}", (c["title"], num(c["subscribers"], L, True), num(c["median_views"], L, True),
                                             f"{c['top_video'][:50]} ({num(c['top_views'], L, True)})"))
                                  for i, c in enumerate(analytics.competitors(d))])
        self._fill(self.an_pub, [(str(p["id"]), (p["title"] or "", {"tiktok": "TikTok", "instagram": "Instagram"}.get(p["platform"], p["platform"]), self.tr("pub_" + p["status"]) +
                                                (f" · {p['detail']}" if p["detail"] else ""), _ts(p["due_at"])))
                                 for p in d.query("SELECT p.*, v.title FROM publications p JOIN videos v ON v.id=p.video_id "
                                                  "ORDER BY p.id DESC LIMIT 60")])

    # =========================================================== video editor
    def _edit_selected(self):
        v = self._selected_video()
        if not v:
            return
        if v["status"] not in ("review", "ready", "failed", "interrupted"):
            messagebox.showinfo(self.tr("tab_videos"), self.tr("edit_only_waiting"))
            return
        win = ctk.CTkToplevel(self)
        win.title(f"✏ {v['title'] or v['topic']}")
        win.geometry("760x640")
        win.transient(self)
        win.grid_columnconfigure(1, weight=1)
        ed = db.for_channel(self.ch["id"]).kv_get(f"edit_{v['id']}") or {}
        r = 0
        ctk.CTkLabel(win, text=self.tr("col_title")).grid(row=r, column=0, sticky="w", padx=10, pady=4)
        title = ctk.CTkEntry(win)
        title.insert(0, ed.get("title") or v["title"] or "")
        title.grid(row=r, column=1, sticky="ew", padx=10, pady=4); r += 1
        ctk.CTkLabel(win, text=self.tr("script")).grid(row=r, column=0, sticky="nw", padx=10, pady=4)
        script = ctk.CTkTextbox(win, height=220, wrap="word")
        script.insert("1.0", ed.get("script") or v["script"] or "")
        script.grid(row=r, column=1, sticky="nsew", padx=10, pady=4); win.grid_rowconfigure(r, weight=1); r += 1
        ctk.CTkLabel(win, text=self.tr("description")).grid(row=r, column=0, sticky="nw", padx=10, pady=4)
        desc = ctk.CTkTextbox(win, height=80, wrap="word")
        desc.insert("1.0", ed.get("description") or v["description"] or "")
        desc.grid(row=r, column=1, sticky="ew", padx=10, pady=4); r += 1
        ctk.CTkLabel(win, text=self.tr("ed_terms")).grid(row=r, column=0, sticky="w", padx=10, pady=4)
        terms = ctk.CTkEntry(win, placeholder_text="ocean waves, coral reef")
        terms.insert(0, ", ".join(ed.get("search_terms") or []))
        terms.grid(row=r, column=1, sticky="ew", padx=10, pady=4); r += 1
        from . import languages
        lang = self.ch.get("content_language", "en")
        voices = [self.tr("ed_keep")] + languages.voices_for(lang, "male") + languages.voices_for(lang, "female")
        ctk.CTkLabel(win, text=self.tr("f_voice")).grid(row=r, column=0, sticky="w", padx=10, pady=4)
        voice = ctk.CTkComboBox(win, values=voices)
        voice.set(ed.get("voice_name") or voices[0])
        voice.grid(row=r, column=1, sticky="ew", padx=10, pady=4); r += 1
        lengths = {self.tr("ed_keep"): "", "~20 s": "short", "~35 s": "medium", "~55 s": "long"}
        ctk.CTkLabel(win, text=self.tr("ed_length")).grid(row=r, column=0, sticky="w", padx=10, pady=4)
        length = ctk.CTkOptionMenu(win, values=list(lengths))
        length.set(next((k for k, x in lengths.items() if x and x == ed.get("video_length")), self.tr("ed_keep")))
        length.grid(row=r, column=1, sticky="w", padx=10, pady=4); r += 1
        musics = {self.tr("ed_keep"): "", self.tr("music_none"): "none", self.tr("music_engine"): "engine",
                  self.tr("music_own"): "own"}
        ctk.CTkLabel(win, text=self.tr("f_music")).grid(row=r, column=0, sticky="w", padx=10, pady=4)
        music = ctk.CTkOptionMenu(win, values=list(musics))
        music.set(next((k for k, x in musics.items() if x and x == ed.get("music")), self.tr("ed_keep")))
        music.grid(row=r, column=1, sticky="w", padx=10, pady=4); r += 1

        def save():
            edits = {"title": title.get().strip(), "script": script.get("1.0", "end").strip(),
                     "description": desc.get("1.0", "end").strip(),
                     "search_terms": [x.strip() for x in terms.get().split(",") if x.strip()],
                     "voice_name": "" if voice.get() == self.tr("ed_keep") else voice.get(),
                     "video_length": lengths.get(length.get(), ""), "music": musics.get(music.get(), "")}
            actions.save_edit(self.ch, v["id"], edits)
            self.engine.submit(self.ch["id"], f"rerender:{v['id']}")
            win.destroy()
            messagebox.showinfo(self.tr("tab_videos"), self.tr("ed_started"))
        self._btn(win, "🎬 " + self.tr("ed_save_render"), save, primary=True, height=38).grid(
            row=r, column=1, sticky="e", padx=10, pady=12)

    def _retry_selected(self):
        v = self._selected_video()
        if v and not actions.retry(self.engine, self.ch, v["id"]):
            messagebox.showinfo(self.tr("tab_videos"), self.tr("retry_not_possible"))
        self._mark_dirty()

    def _delay_selected(self):
        v = self._selected_video()
        if v:
            self._bg(lambda: log.info("%s: %s", self.tr("delay_1h"), actions.delay(self.engine, self.ch, v["id"], 60)))

    def _cancel_selected(self):
        v = self._selected_video()
        if v and messagebox.askyesno(self.tr("cal_cancel"), self.tr("confirm_cancel")):
            self._bg(lambda: log.info("%s: %s", self.tr("cal_cancel"), actions.cancel(self.engine, self.ch, v["id"])))

    def _bg(self, fn):
        """Run a YouTube call off the UI thread, then refresh."""
        def work():
            try:
                fn()
            except Exception as e:  # noqa: BLE001 - shown in the log
                log.error("%s", e)
            self._mark_dirty()
        threading.Thread(target=work, daemon=True).start()

    # =========================================================== channel form (v1.4 part)
    def _channel_form14(self, sf, f, ch: dict, r: int) -> int:
        self._section(sf, r, "🎙 " + self.tr("sec_profile")); r += 1
        self.tone_map = {self.tr("tone_" + k): k for k in ("auto", "educational", "fun", "formal", "friendly")}
        inv = {v: k for k, v in self.tone_map.items()}
        f(r, "tone", self.tr("f_tone"), inv.get(ch.get("tone", "auto"), list(self.tone_map)[0]), kind="option",
          options=list(self.tone_map)); r += 1
        f(r, "custom_instructions", self.tr("f_custom_instr"), ch.get("custom_instructions", ""),
          hint=self.tr("h_custom_instr")); r += 1
        f(r, "banned_terms", self.tr("f_banned"), ", ".join(ch.get("banned_terms") or []), hint=self.tr("h_banned")); r += 1
        f(r, "brand_color", self.tr("f_brand_color"), ch.get("brand_color", ""), hint="#FFCC00"); r += 1
        for key in ("brand_logo", "brand_font", "intro_clip", "outro_clip"):
            f(r, key, self.tr("f_" + key), ch.get(key, ""), hint=self.tr("h_file_path")); r += 1
        self._section(sf, r, "🔤 " + self.tr("sec_captions")); r += 1
        f(r, "caption_font", self.tr("f_caption_font"), ch.get("caption_font", ""), hint=self.tr("h_file_path")); r += 1
        f(r, "caption_color", self.tr("f_caption_color"), ch.get("caption_color", ""), hint="#FFFFFF"); r += 1
        f(r, "caption_outline_color", self.tr("f_caption_outline"), ch.get("caption_outline_color", ""), hint="#000000"); r += 1
        f(r, "caption_size", self.tr("f_caption_size"), ch.get("caption_size", 0) or self.tr("auto"),
          kind="option", options=[self.tr("auto"), "60", "75", "90", "110", "130"]); r += 1
        self.hl_map = {self.tr("hl_keyword"): "keyword", self.tr("hl_word"): "word", self.tr("hl_none"): "none"}
        f(r, "caption_highlight", self.tr("f_caption_hl"), {v: k for k, v in self.hl_map.items()}.get(
            ch.get("caption_highlight", "keyword")), kind="option", options=list(self.hl_map)); r += 1
        self.pos_map = {self.tr("auto"): "auto", self.tr("pos_top"): "top", self.tr("pos_center"): "center",
                        self.tr("pos_bottom"): "bottom"}
        f(r, "caption_pos", self.tr("f_caption_pos"), {v: k for k, v in self.pos_map.items()}.get(
            ch.get("caption_pos", "auto")), kind="option", options=list(self.pos_map)); r += 1
        self._section(sf, r, "🧭 " + self.tr("sec_policy")); r += 1
        f(r, "originality", self.tr("f_originality"), ch.get("originality", True), kind="switch",
          hint=self.tr("h_originality")); r += 1
        f(r, "sensitive_guard", self.tr("f_sensitive"), ch.get("sensitive_guard", True), kind="switch",
          hint=self.tr("h_sensitive")); r += 1
        f(r, "approve_first", self.tr("f_approve_first"), str(ch.get("approve_first", 5)), kind="option",
          options=["0", "3", "5", "10", "20"], hint=self.tr("h_approve_first")); r += 1
        f(r, "ab_titles", self.tr("f_ab_titles"), ch.get("ab_titles", True), kind="switch", hint=self.tr("h_ab")); r += 1
        f(r, "ab_thumbnails", self.tr("f_ab_thumbs"), ch.get("ab_thumbnails", True), kind="switch"); r += 1
        self._section(sf, r, "🎞 " + self.tr("sec_long")); r += 1
        f(r, "longform", self.tr("f_longform"), ch.get("longform", False), kind="switch", hint=self.tr("h_longform")); r += 1
        f(r, "longform_minutes", self.tr("f_long_minutes"), str(ch.get("longform_minutes", 6)), kind="option",
          options=["4", "6", "8", "10", "12"]); r += 1
        self.day_map = {self.tr("day_" + k): k for k in ("mon", "tue", "wed", "thu", "fri", "sat", "sun")}
        f(r, "longform_day", self.tr("f_long_day"), {v: k for k, v in self.day_map.items()}.get(
            ch.get("longform_day", "sat")), kind="option", options=list(self.day_map)); r += 1
        f(r, "longform_time", self.tr("f_long_time"), ch.get("longform_time", "14:00")); r += 1
        f(r, "teaser", self.tr("f_teaser"), ch.get("teaser", True), kind="switch", hint=self.tr("h_teaser")); r += 1
        f(r, "clips_per_long", self.tr("f_clips_per_long"), str(ch.get("clips_per_long", 2)), kind="option",
          options=["0", "1", "2", "3", "4"]); r += 1
        self._section(sf, r, "📰 " + self.tr("sec_news")); r += 1
        f(r, "news", self.tr("f_news"), ch.get("news", False), kind="switch", hint=self.tr("h_news")); r += 1
        f(r, "news_keywords", self.tr("f_news_keywords"), ", ".join(ch.get("news_keywords") or [])); r += 1
        f(r, "news_feeds", self.tr("f_news_feeds"), ", ".join(ch.get("news_feeds") or []), hint=self.tr("h_news_feeds")); r += 1
        f(r, "news_per_day", self.tr("f_news_per_day"), str(ch.get("news_per_day", 1)), kind="option",
          options=["1", "2", "3"]); r += 1
        f(r, "news_hot", self.tr("f_news_hot"), ch.get("news_hot", True), kind="switch", hint=self.tr("h_news_hot")); r += 1
        self._section(sf, r, "🌐 " + self.tr("sec_platforms")); r += 1
        pl = ch.get("platforms") or []
        f(r, "pl_tiktok", "TikTok", "tiktok" in pl, kind="switch", hint=self.tr("h_tiktok")); r += 1
        f(r, "pl_instagram", "Instagram Reels", "instagram" in pl, kind="switch", hint=self.tr("h_instagram")); r += 1
        dl = ch.get("platform_delay_minutes") or {}
        f(r, "delay_tiktok", self.tr("f_delay_tiktok"), str(dl.get("tiktok", 60)), kind="option",
          options=["0", "30", "60", "120", "240"]); r += 1
        f(r, "delay_instagram", self.tr("f_delay_instagram"), str(dl.get("instagram", 120)), kind="option",
          options=["0", "30", "60", "120", "240"]); r += 1
        prow = ctk.CTkFrame(sf, fg_color="transparent")
        prow.grid(row=r, column=0, columnspan=3, sticky="w", padx=8, pady=4)
        ctk.CTkButton(prow, text="🎵 " + self.tr("connect_tiktok"), command=self._connect_tiktok).pack(side="left", padx=(0, 6))
        ctk.CTkButton(prow, text="📸 " + self.tr("connect_instagram"), command=self._connect_instagram).pack(side="left")
        self.pl_state = ctk.CTkLabel(prow, text=self._platform_state(), text_color=MUTED)
        self.pl_state.pack(side="left", padx=10)
        r += 1
        self._section(sf, r, "💬 " + self.tr("sec_comments14")); r += 1
        f(r, "comment_classify", self.tr("f_classify"), ch.get("comment_classify", True), kind="switch",
          hint=self.tr("h_classify")); r += 1
        self.mod_map = {self.tr("mod_off"): "off", self.tr("mod_flag"): "flag", self.tr("mod_hold"): "hold"}
        f(r, "comment_moderation", self.tr("f_moderation"), {v: k for k, v in self.mod_map.items()}.get(
            ch.get("comment_moderation", "flag")), kind="option", options=list(self.mod_map), hint=self.tr("h_moderation")); r += 1
        f(r, "reply_drafts", self.tr("f_reply_drafts"), ch.get("reply_drafts", True), kind="switch"); r += 1
        f(r, "competitors", self.tr("f_competitors"), ", ".join(ch.get("competitors") or []), hint=self.tr("h_competitors")); r += 1
        f(r, "weekly_report", self.tr("f_weekly"), ch.get("weekly_report", True), kind="switch", hint=self.tr("h_weekly")); r += 1
        return r

    def _channel_values14(self) -> dict:
        f = self.cf
        lst = lambda k: [x.strip() for x in f[k].get().split(",") if x.strip()]  # noqa: E731
        size = f["caption_size"].get()
        pl = [p for p in ("tiktok", "instagram") if f[f"pl_{p}"].get()]
        return {
            "tone": self.tone_map[f["tone"].get()], "custom_instructions": f["custom_instructions"].get().strip(),
            "banned_terms": lst("banned_terms"), "brand_color": f["brand_color"].get().strip(),
            **{k: f[k].get().strip() for k in ("brand_logo", "brand_font", "intro_clip", "outro_clip", "caption_font",
                                               "caption_color", "caption_outline_color")},
            "caption_size": int(size) if size.isdigit() else 0,
            "caption_highlight": self.hl_map[f["caption_highlight"].get()],
            "caption_pos": self.pos_map[f["caption_pos"].get()],
            "originality": bool(f["originality"].get()), "sensitive_guard": bool(f["sensitive_guard"].get()),
            "approve_first": int(f["approve_first"].get()), "ab_titles": bool(f["ab_titles"].get()),
            "ab_thumbnails": bool(f["ab_thumbnails"].get()), "longform": bool(f["longform"].get()),
            "longform_minutes": int(f["longform_minutes"].get()), "longform_day": self.day_map[f["longform_day"].get()],
            "longform_time": f["longform_time"].get().strip() or "14:00", "teaser": bool(f["teaser"].get()),
            "clips_per_long": int(f["clips_per_long"].get()), "news": bool(f["news"].get()),
            "news_keywords": lst("news_keywords")[:6], "news_feeds": lst("news_feeds")[:10],
            "news_per_day": int(f["news_per_day"].get()), "news_hot": bool(f["news_hot"].get()),
            "platforms": pl, "platform_delay_minutes": {"tiktok": int(f["delay_tiktok"].get()),
                                                        "instagram": int(f["delay_instagram"].get())},
            "comment_classify": bool(f["comment_classify"].get()),
            "comment_moderation": self.mod_map[f["comment_moderation"].get()],
            "reply_drafts": bool(f["reply_drafts"].get()), "competitors": lst("competitors")[:10],
            "weekly_report": bool(f["weekly_report"].get()),
        }

    def _platform_state(self) -> str:
        from . import platforms
        out = []
        for name in ("tiktok", "instagram"):
            try:
                ok = platforms.publisher(name, self.cfg, self.ch).ready()
            except Exception:  # noqa: BLE001
                ok = False
            out.append(f"{name.capitalize()}: {'✓' if ok else '–'}")
        return "   ".join(out)

    def _connect_tiktok(self):
        from . import platforms
        pl = platforms.publisher("tiktok", self.cfg, self.ch)
        missing = [m for m in pl.missing() if not m.endswith("_login")]
        if missing:
            messagebox.showinfo("TikTok", self.tr("tiktok_setup").format(keys=", ".join(missing)))
            return

        def work():
            try:
                pl.connect()
                log.info("TikTok ✓")
            except Exception as e:  # noqa: BLE001
                log.error("TikTok: %s", e)
            self.after(0, lambda: self.pl_state.configure(text=self._platform_state()))
        threading.Thread(target=work, daemon=True).start()

    def _connect_instagram(self):
        from . import platforms
        token = ctk.CTkInputDialog(title="Instagram", text=self.tr("ig_paste_token")).get_input()
        if not token:
            return
        try:
            platforms.publisher("instagram", self.cfg, self.ch).connect(token.strip())
            log.info("Instagram ✓")
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Instagram", str(e)[:400])
        self.pl_state.configure(text=self._platform_state())

    # =========================================================== settings (v1.4 part)
    def _settings14(self, sf, f, r: int) -> int:
        c = self.cfg
        self._section(sf, r, "🖥 " + self.tr("sec_background")); r += 1
        f(r, "ui.close_to_tray", self.tr("f_close_to_tray"), c["ui"].get("close_to_tray", True), kind="switch",
          hint=self.tr("h_close_to_tray")); r += 1
        f(r, "ui.autostart", self.tr("f_autostart"), autostart.enabled(), kind="switch", hint=self.tr("h_autostart")); r += 1
        f(r, "ui.start_minimized", self.tr("f_start_min"), c["ui"].get("start_minimized", True), kind="switch"); r += 1
        self._section(sf, r, "📁 " + self.tr("sec_drive")); r += 1
        drow = ctk.CTkFrame(sf, fg_color="transparent")
        drow.grid(row=r, column=0, columnspan=3, sticky="w", padx=8, pady=4)
        self._btn(drow, self.tr("drive_connect"), self._drive_connect, primary=True).pack(side="left")
        ctk.CTkButton(drow, text=self.tr("disconnect"), fg_color="#444", width=110,
                      command=self._drive_disconnect).pack(side="left", padx=6)
        self.drive_state = ctk.CTkLabel(drow, text="✓ " + self.tr("connected") if drive.connected()
                                        else self.tr("not_connected"))
        self.drive_state.pack(side="left", padx=8)
        r += 1
        ctk.CTkLabel(sf, text=self.tr("h_drive"), text_color=MUTED, wraplength=900, justify="left", anchor="w").grid(
            row=r, column=0, columnspan=3, sticky="w", padx=8); r += 1
        f(r, "update.drive_reports", self.tr("f_drive_reports"), c["update"].get("drive_reports", True), kind="switch"); r += 1
        self._section(sf, r, "🔔 " + self.tr("sec_notify")); r += 1
        n = c.get("notify", {})
        f(r, "notify.telegram_token", "Telegram bot token", n.get("telegram_token", ""), secret=True,
          hint=self.tr("h_telegram")); r += 1
        f(r, "notify.telegram_chat", "Telegram chat id", n.get("telegram_chat", "")); r += 1
        f(r, "notify.smtp_host", "SMTP server", n.get("smtp_host", ""), hint="smtp.gmail.com"); r += 1
        f(r, "notify.smtp_port", "SMTP port", str(n.get("smtp_port", 587))); r += 1
        f(r, "notify.smtp_user", self.tr("f_smtp_user"), n.get("smtp_user", "")); r += 1
        f(r, "notify.smtp_password", self.tr("f_smtp_pass"), n.get("smtp_password", ""), secret=True,
          hint=self.tr("h_smtp")); r += 1
        f(r, "notify.email_to", self.tr("f_email_to"), n.get("email_to", "")); r += 1
        self._section(sf, r, "🌐 " + self.tr("sec_platform_keys")); r += 1
        p = c.get("platforms", {})
        f(r, "platforms.tiktok.client_key", "TikTok client key", p.get("tiktok", {}).get("client_key", "")); r += 1
        f(r, "platforms.tiktok.client_secret", "TikTok client secret", p.get("tiktok", {}).get("client_secret", ""),
          secret=True, hint=self.tr("h_tiktok_keys")); r += 1
        f(r, "platforms.instagram.app_id", "Instagram app id", p.get("instagram", {}).get("app_id", "")); r += 1
        f(r, "platforms.instagram.app_secret", "Instagram app secret", p.get("instagram", {}).get("app_secret", ""),
          secret=True, hint=self.tr("h_instagram_keys")); r += 1
        self._section(sf, r, "🕸 " + self.tr("sec_web")); r += 1
        w = c.get("web", {})
        f(r, "web.enabled", self.tr("f_web_enabled"), w.get("enabled", False), kind="switch", hint=self.tr("h_web")); r += 1
        f(r, "web.port", self.tr("f_web_port"), str(w.get("port", 8765))); r += 1
        f(r, "web.lan", self.tr("f_web_lan"), w.get("lan", False), kind="switch", hint=self.tr("h_web_lan")); r += 1
        f(r, "web.web_token", self.tr("f_web_token"), w.get("web_token", ""), secret=True); r += 1
        ctk.CTkButton(sf, text="🌐 " + self.tr("web_open"), command=self._open_web, width=180).grid(
            row=r, column=1, sticky="w", padx=8, pady=4); r += 1
        self._section(sf, r, "🗂 " + self.tr("sec_versions")); r += 1
        vrow = ctk.CTkFrame(sf, fg_color="transparent")
        vrow.grid(row=r, column=0, columnspan=3, sticky="w", padx=8, pady=4)
        self.ver_menu = ctk.CTkOptionMenu(vrow, values=[self.tr("ver_latest")], width=220)
        self.ver_menu.set(c["update"].get("pinned_version") or self.tr("ver_latest"))
        self.ver_menu.pack(side="left")
        ctk.CTkButton(vrow, text="↻", width=34, command=self._load_versions).pack(side="left", padx=4)
        self._btn(vrow, self.tr("ver_install"), self._install_version, primary=True).pack(side="left", padx=4)
        ctk.CTkButton(vrow, text=self.tr("ver_page"), fg_color="#444",
                      command=lambda: webbrowser.open(updater.releases_page(self.cfg))).pack(side="left", padx=4)
        r += 1
        ctk.CTkLabel(sf, text=self.tr("h_versions"), text_color=MUTED, wraplength=900, justify="left", anchor="w").grid(
            row=r, column=0, columnspan=3, sticky="w", padx=8); r += 1
        return r

    def _save_settings14(self, c: dict, s: dict) -> None:
        c["ui"]["close_to_tray"] = bool(s["ui.close_to_tray"].get())
        c["ui"]["start_minimized"] = bool(s["ui.start_minimized"].get())
        want = bool(s["ui.autostart"].get())
        if want != autostart.enabled():
            try:
                autostart.set_enabled(want)
            except Exception as e:  # noqa: BLE001
                log.warning("Start with Windows: %s", e)
        c["update"]["drive_reports"] = bool(s["update.drive_reports"].get())
        for k in ("telegram_token", "telegram_chat", "smtp_host", "smtp_user", "smtp_password", "email_to"):
            c["notify"][k] = s[f"notify.{k}"].get().strip()
        port = s["notify.smtp_port"].get().strip()
        c["notify"]["smtp_port"] = int(port) if port.isdigit() else 587
        c["platforms"].setdefault("tiktok", {})
        c["platforms"].setdefault("instagram", {})
        for k in ("client_key", "client_secret"):
            c["platforms"]["tiktok"][k] = s[f"platforms.tiktok.{k}"].get().strip()
        for k in ("app_id", "app_secret"):
            c["platforms"]["instagram"][k] = s[f"platforms.instagram.{k}"].get().strip()
        was = dict(c["web"])
        c["web"]["enabled"] = bool(s["web.enabled"].get())
        c["web"]["lan"] = bool(s["web.lan"].get())
        port = s["web.port"].get().strip()
        c["web"]["port"] = int(port) if port.isdigit() and 1024 <= int(port) <= 65535 else 8765
        c["web"]["web_token"] = s["web.web_token"].get().strip() or was.get("web_token") or ""
        if was != c["web"]:
            from . import webpanel
            webpanel.stop()
            if c["web"]["enabled"]:
                webpanel.start(self.engine)

    def _drive_connect(self):
        def work():
            try:
                drive.connect()
                drive.folder_id(self.cfg)
                msg = "✓ " + self.tr("connected")
            except Exception as e:  # noqa: BLE001
                msg = str(e)[:300]
                log.error("Drive: %s", e)
            self.after(0, lambda: self.drive_state.configure(text=msg))
        threading.Thread(target=work, daemon=True).start()

    def _drive_disconnect(self):
        drive.disconnect()
        self.drive_state.configure(text=self.tr("not_connected"))

    def _open_web(self):
        w = self.cfg["web"]
        if not w.get("enabled"):
            messagebox.showinfo(self.tr("sec_web"), self.tr("web_off"))
            return
        webbrowser.open(f"http://127.0.0.1:{w.get('port', 8765)}/?token={w.get('web_token', '')}")

    def _load_versions(self):
        def work():
            try:
                tags = [r["tag"] for r in updater.releases(self.cfg)]
            except Exception as e:  # noqa: BLE001
                log.error("Releases: %s", e)
                return
            self.after(0, lambda: self.ver_menu.configure(values=[self.tr("ver_latest")] + tags))
        threading.Thread(target=work, daemon=True).start()

    def _install_version(self):
        choice = self.ver_menu.get()
        tag = "" if choice == self.tr("ver_latest") else choice
        self.cfg["update"]["pinned_version"] = tag
        config.save(self.cfg)
        if not messagebox.askyesno(self.tr("sec_versions"), self.tr("ver_confirm").format(v=tag or self.tr("ver_latest"))):
            return
        self._check_update_tag(tag)

    def _check_update_tag(self, tag: str):
        def work():
            try:
                info = updater.check(self.cfg, tag)
            except Exception as e:  # noqa: BLE001
                msg = str(e)[:300]
                self.after(0, lambda: messagebox.showerror(self.tr("sec_versions"), msg))
                return
            self.update_info = info
            self.after(0, self._do_update)
        threading.Thread(target=work, daemon=True).start()

    def _migrate_shortcuts(self):
        """Once on Windows: the desktop / startup shortcuts get the new name and icon (SG Studio)."""
        if os.name != "nt" or self.cfg["ui"].get("shortcuts_14"):
            return

        def work():
            import subprocess
            try:
                had_startup = autostart.enabled()
                script = config.APP_DIR / "create_shortcuts.py"
                if script.exists():
                    subprocess.run([sys.executable, str(script), "--no-startup"], cwd=str(config.APP_DIR), check=False,
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=60)
                if had_startup:
                    autostart.set_enabled(True)
                self.cfg["ui"]["shortcuts_14"] = True
                config.save(self.cfg)
            except Exception as e:  # noqa: BLE001
                log.info("Shortcut update skipped: %s", e)
        threading.Thread(target=work, daemon=True).start()

    # =========================================================== tray + mini window
    def _init_tray(self):
        self._tray = None
        self._mini = None
        self._quitting = False
        self.after(5000, self._migrate_shortcuts)
        import importlib.util
        # Without pystray/Pillow (old install) closing just minimises the window; work goes on.
        self._tray_ok = all(importlib.util.find_spec(m) for m in ("pystray", "PIL"))

    def _tray_image(self):
        from PIL import Image
        png = config.APP_DIR / "logo.png"
        if png.exists():
            return Image.open(png).convert("RGBA").resize((64, 64))
        img = Image.new("RGBA", (64, 64), self.accent)
        return img

    def _hide_to_tray(self):
        if not self._tray_ok:
            self.iconify()
            return
        if self._tray is None:
            try:
                self._tray = self._make_tray()
            except Exception as e:  # noqa: BLE001 - no tray on this system: minimise, keep working
                log.info("Tray not available: %s", e)
                self._tray_ok = False
                self.iconify()
                return
        self.withdraw()
        if not self.cfg["ui"].get("tray_hint_shown"):
            self.cfg["ui"]["tray_hint_shown"] = True
            config.save(self.cfg)
            try:
                self._tray.notify(self.tr("tray_hint"), APP_NAME)
            except Exception:  # noqa: BLE001
                pass

    def _make_tray(self):
        import pystray
        t = self.tr
        menu = pystray.Menu(
            pystray.MenuItem(t("tray_open"), lambda: self.after(0, self._show_window), default=True),
            pystray.MenuItem(t("tray_mini"), lambda: self.after(0, self._toggle_mini)),
            pystray.MenuItem(t("tray_pause"), lambda: self.after(0, self._toggle_pause_all)),
            pystray.MenuItem(t("btn_produce").replace("🎬 ", ""), lambda: self.after(0, lambda: self._run("produce"))),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(t("tray_quit"), lambda: self.after(0, self._quit_app)))
        icon = pystray.Icon("sgstudio", self._tray_image(), APP_NAME, menu)
        threading.Thread(target=icon.run, daemon=True, name="tray").start()
        return icon

    def _show_window(self):
        self.deiconify()
        self.lift()
        self.focus_force()
        self._mark_dirty()

    def _toggle_mini(self):
        if self._mini is not None and self._mini.winfo_exists():
            self._mini.destroy()
            self._mini = None
            return
        m = ctk.CTkToplevel(self)
        m.title(APP_NAME)
        m.geometry("340x150")
        m.resizable(False, False)
        m.attributes("-topmost", True)
        ctk.CTkLabel(m, text="▶ " + APP_NAME, text_color=self.accent,
                     font=ctk.CTkFont(size=15, weight="bold")).pack(anchor="w", padx=12, pady=(10, 0))
        self._mini_status = ctk.CTkLabel(m, text="", anchor="w", wraplength=310, justify="left")
        self._mini_status.pack(fill="x", padx=12)
        self._mini_bar = ctk.CTkProgressBar(m, height=8, progress_color=self.accent)
        self._mini_bar.pack(fill="x", padx=12, pady=4)
        self._mini_next = ctk.CTkLabel(m, text="", anchor="w", text_color=MUTED, font=ctk.CTkFont(size=11))
        self._mini_next.pack(fill="x", padx=12)
        row = ctk.CTkFrame(m, fg_color="transparent")
        row.pack(fill="x", padx=8, pady=4)
        ctk.CTkButton(row, text=self.tr("tray_open"), width=90, command=self._show_window).pack(side="left", padx=3)
        ctk.CTkButton(row, text="⏸", width=40, fg_color="#444", command=self._toggle_pause_all).pack(side="left", padx=3)
        m.protocol("WM_DELETE_WINDOW", self._toggle_mini)
        self._mini = m
        self._refresh_mini()

    def _refresh_mini(self):
        if self._mini is None or not self._mini.winfo_exists():
            return
        busy = self.engine.busy
        self._mini_status.configure(text=("⏳ " if busy else "") + (self.engine.status or self.tr("ready"))[:120])
        self._mini_bar.set(self.engine.progress / 100 if busy else 0)
        nxt = self._next_slot()
        self._mini_next.configure(text=f"{self.tr('kpi_next')}: {nxt}" + ("   ⏸" if self.cfg["schedule"].get("paused") else ""))

    def _stop_background(self):
        """Stop the tray icon, the engine and free the single-copy lock (before quit / restart / update)."""
        self._quitting = True
        if self._tray is not None:
            try:
                self._tray.stop()
            except Exception:  # noqa: BLE001
                pass
            self._tray = None
        self.engine.stop()
        from . import lock
        lock.release()

    def _quit_app(self):
        self._stop_background()
        self.destroy()

    def _close_requested(self):
        """The window's X: keep working in the tray (default) or quit."""
        if self.cfg["ui"].get("close_to_tray", True):
            self._hide_to_tray()
            return
        if self.engine.busy and not messagebox.askyesno(self.tr("quit"), self.tr("quit_busy")):
            return
        self._quit_app()


def open_path(path: str) -> None:
    if sys.platform == "win32":
        os.startfile(path)  # noqa: S606
    else:
        import subprocess
        subprocess.Popen(["xdg-open", path])


def video_row_times(ch: dict, v: dict) -> tuple[str, str, str]:
    """(local, audience, countdown) for a scheduled video, else empty."""
    t = v.get("times") or {}
    return t.get("local", ""), t.get("audience", ""), t.get("in", "")


__all__ = ["Studio14", "APP_NAME", "json"]
