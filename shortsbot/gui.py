"""Desktop window: everything on one simple screen."""

from __future__ import annotations

import datetime as dt
import logging
import queue
import sys
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk

from . import __version__, config, db, updater, youtube
from .engine import Engine

log = logging.getLogger("shortsbot")

ACCENT = "#E53935"
CARD = ("#FFFFFF", "#1F2329")
MUTED = ("#5F6368", "#9AA0A6")
VOICES = [
    "en-US-AndrewNeural-Male", "en-US-ChristopherNeural-Male", "en-US-GuyNeural-Male",
    "en-US-BrianNeural-Male", "en-US-JennyNeural-Female", "en-US-AriaNeural-Female",
    "en-US-EmmaNeural-Female", "en-GB-RyanNeural-Male", "en-GB-SoniaNeural-Female",
]
STATUS_TR = {"planned": "Planlandı", "generating": "Hazırlanıyor", "ready": "Hazır",
             "uploaded": "Yüklendi", "failed": "Hata"}


class QueueLogHandler(logging.Handler):
    def __init__(self, q: queue.Queue):
        super().__init__()
        self.q = q

    def emit(self, record):
        self.q.put(self.format(record))


def fmt_num(n) -> str:
    """Turkish short number: 1,5B (bin), 2,3Mn (milyon)."""
    if n is None:
        return "–"
    n = float(n)
    for unit, div in (("Mn", 1e6), ("B", 1e3)):
        if abs(n) >= div:
            txt = f"{n / div:.1f}"
            txt = txt[:-2] if txt.endswith(".0") else txt
            return txt.replace(".", ",") + unit
    return str(int(n))


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self.title(f"Shorts Growth Studio {__version__}")
        self.geometry("1280x800")
        self.minsize(1100, 700)
        icon = config.APP_DIR / "icon.ico"
        if icon.exists():
            try:
                self.iconbitmap(str(icon))
            except tk.TclError:
                pass

        self.cfg = config.load()
        self.engine = Engine(self.cfg)
        self.log_q: queue.Queue = queue.Queue()
        h = QueueLogHandler(self.log_q)
        h.setFormatter(logging.Formatter("%(asctime)s  %(message)s", "%H:%M:%S"))
        logging.getLogger("shortsbot").addHandler(h)
        self._dirty = True
        self.engine.listeners.append(self._mark_dirty)

        self._style_tables()
        self._build()
        self.engine.start()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(300, self._poll)
        self.after(1500, self._first_run_hint)
        self.after(1200, self._whats_new)
        if self.cfg["update"].get("check_on_start", True):
            self.after(4000, lambda: self._check_update(silent=True))

    # ================================================================ layout
    def _style_tables(self):
        st = ttk.Style()
        st.theme_use("default")
        st.configure("Treeview", background="#1F2329", fieldbackground="#1F2329",
                     foreground="#E8EAED", rowheight=28, borderwidth=0, font=("Segoe UI", 10))
        st.configure("Treeview.Heading", background="#2B3038", foreground="#E8EAED",
                     relief="flat", font=("Segoe UI", 10, "bold"))
        st.map("Treeview", background=[("selected", "#3B4A6B")])

    def _build(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # ---- header: title, status, progress, autopilot
        head = ctk.CTkFrame(self, fg_color=CARD, corner_radius=0)
        head.grid(row=0, column=0, sticky="ew")
        head.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(head, text="▶ Shorts Growth Studio", text_color=ACCENT,
                     font=ctk.CTkFont(size=20, weight="bold")).grid(row=0, column=0, padx=16, pady=10)
        ctk.CTkLabel(head, text=f"v{__version__}", text_color=MUTED,
                     font=ctk.CTkFont(size=12)).grid(row=1, column=0, sticky="w", padx=44, pady=(0, 6))
        mid = ctk.CTkFrame(head, fg_color="transparent")
        mid.grid(row=0, column=1, sticky="ew", padx=10)
        mid.grid_columnconfigure(0, weight=1)
        self.status_lbl = ctk.CTkLabel(mid, text="Hazır", anchor="w", font=ctk.CTkFont(size=13))
        self.status_lbl.grid(row=0, column=0, sticky="ew")
        self.progress = ctk.CTkProgressBar(mid, height=8, progress_color=ACCENT)
        self.progress.set(0)
        self.progress.grid(row=1, column=0, sticky="ew", pady=(2, 0))
        self.autopilot = ctk.CTkSwitch(head, text="Otomatik pilot", command=self._toggle_autopilot,
                                       progress_color=ACCENT, font=ctk.CTkFont(size=13, weight="bold"))
        if self.cfg["schedule"].get("enabled", True):
            self.autopilot.select()
        self.autopilot.grid(row=0, column=3, padx=16)
        self.update_btn = ctk.CTkButton(head, text="⬆  Güncelleme var", fg_color="#2E7D32",
                                        hover_color="#1B5E20", command=self._do_update)
        self.update_info: dict | None = None

        # ---- tabs
        self.tabs = ctk.CTkTabview(self, segmented_button_selected_color=ACCENT,
                                   segmented_button_selected_hover_color="#C62828")
        self.tabs.grid(row=1, column=0, sticky="nsew", padx=10, pady=(4, 10))
        for name in ("Panel", "Videolar", "Trendler", "Raporlar", "Konu Listesi", "Ayarlar", "Kayıtlar"):
            self.tabs.add(name)
        self._build_dashboard(self.tabs.tab("Panel"))
        self._build_videos(self.tabs.tab("Videolar"))
        self._build_trends(self.tabs.tab("Trendler"))
        self._build_reports(self.tabs.tab("Raporlar"))
        self._build_topics(self.tabs.tab("Konu Listesi"))
        self._build_settings(self.tabs.tab("Ayarlar"))
        self._build_logs(self.tabs.tab("Kayıtlar"))

    def _card(self, parent, **grid):
        f = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=12)
        f.grid(**grid)
        return f

    # ------------------------------------------------------------- dashboard
    def _build_dashboard(self, tab):
        tab.grid_columnconfigure((0, 1, 2), weight=1)
        tab.grid_rowconfigure((2, 3), weight=1)

        # KPI tiles
        kpis = ctk.CTkFrame(tab, fg_color="transparent")
        kpis.grid(row=0, column=0, columnspan=3, sticky="ew")
        self.kpi = {}
        labels = [("subs", "Abone"), ("views7", "Son 7 gün izlenme"), ("total", "Toplam izlenme"),
                  ("retention", "Ort. izlenme oranı"), ("today", "Bugün yüklenen"),
                  ("next", "Sıradaki yükleme")]
        for i, (key, text) in enumerate(labels):
            kpis.grid_columnconfigure(i, weight=1)
            c = ctk.CTkFrame(kpis, fg_color=CARD, corner_radius=12)
            c.grid(row=0, column=i, sticky="ew", padx=4, pady=4)
            ctk.CTkLabel(c, text=text, text_color=MUTED, font=ctk.CTkFont(size=12)).pack(
                anchor="w", padx=14, pady=(10, 0))
            v = ctk.CTkLabel(c, text="–", font=ctk.CTkFont(size=24, weight="bold"))
            v.pack(anchor="w", padx=14, pady=(0, 10))
            self.kpi[key] = v

        # Action buttons
        acts = ctk.CTkFrame(tab, fg_color="transparent")
        acts.grid(row=1, column=0, columnspan=3, sticky="ew", pady=4)
        buttons = [
            ("🎬  Şimdi Video Üret ve Yükle", "produce", ACCENT),
            ("📈  Trendleri Tara", "trends", None),
            ("🔄  İstatistikleri Güncelle", "stats", None),
            ("🧠  Rapor Oluştur", "report", None),
        ]
        for i, (text, job, color) in enumerate(buttons):
            acts.grid_columnconfigure(i, weight=1)
            kw = {"fg_color": color, "hover_color": "#C62828"} if color else {}
            ctk.CTkButton(acts, text=text, height=44, font=ctk.CTkFont(size=14, weight="bold"),
                          command=lambda j=job: self._run(j), **kw).grid(
                row=0, column=i, sticky="ew", padx=4)

        # Chart
        chart_card = self._card(tab, row=2, column=0, columnspan=2, sticky="nsew", padx=4, pady=4)
        ctk.CTkLabel(chart_card, text="Günlük izlenme (son 14 gün)",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=14, pady=(10, 0))
        self.chart = tk.Canvas(chart_card, bg="#1F2329", highlightthickness=0, height=200)
        self.chart.pack(fill="both", expand=True, padx=10, pady=10)
        self.chart.bind("<Configure>", lambda e: self._draw_chart())

        # Latest report
        rep_card = self._card(tab, row=2, column=2, sticky="nsew", padx=4, pady=4)
        ctk.CTkLabel(rep_card, text="🧠 Yapay zekanın son analizi",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=14, pady=(10, 0))
        self.dash_report = ctk.CTkTextbox(rep_card, wrap="word", fg_color="transparent",
                                          font=ctk.CTkFont(size=13))
        self.dash_report.pack(fill="both", expand=True, padx=8, pady=8)

        # Recent videos + trends
        vid_card = self._card(tab, row=3, column=0, columnspan=2, sticky="nsew", padx=4, pady=4)
        ctk.CTkLabel(vid_card, text="Son videolar", font=ctk.CTkFont(size=14, weight="bold")).pack(
            anchor="w", padx=14, pady=(10, 0))
        self.dash_videos = self._tree(vid_card, [("date", "Tarih", 110), ("title", "Başlık", 380),
                                                 ("status", "Durum", 90), ("views", "İzlenme", 80),
                                                 ("likes", "Beğeni", 70), ("ret", "İzlenme %", 80)],
                                      height=6)
        self.dash_videos.bind("<Double-1>", lambda e: self._open_video(self.dash_videos))
        tr_card = self._card(tab, row=3, column=2, sticky="nsew", padx=4, pady=4)
        ctk.CTkLabel(tr_card, text="🔥 Şu an hızla büyüyenler",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=14, pady=(10, 0))
        self.dash_trends = self._tree(tr_card, [("title", "Başlık", 260), ("vph", "Saatlik", 70)],
                                      height=6)
        self.dash_trends.bind("<Double-1>", lambda e: self._open_video(self.dash_trends))

    def _tree(self, parent, cols, height=12):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=10, pady=(4, 10))
        tree = ttk.Treeview(frame, columns=[c[0] for c in cols], show="headings", height=height)
        for key, text, width in cols:
            tree.heading(key, text=text)
            tree.column(key, width=width, anchor="w" if key == "title" else "center",
                        stretch=key == "title")
        sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        return tree

    # ---------------------------------------------------------------- videos
    def _build_videos(self, tab):
        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.pack(fill="x", padx=6)
        ctk.CTkLabel(top, text="Tüm videolar (çift tıkla: YouTube'da aç)", text_color=MUTED).pack(side="left")
        ctk.CTkButton(top, text="📂  Videolar klasörünü aç", width=180, fg_color="#444",
                      command=lambda: self._open_folder(config.OUTPUT_DIR)).pack(side="right")
        self.videos_tree = self._tree(tab, [
            ("date", "Tarih", 120), ("title", "Başlık", 360), ("topic", "Konu", 220),
            ("status", "Durum", 90), ("views", "İzlenme", 80), ("likes", "Beğeni", 70),
            ("comments", "Yorum", 70), ("ret", "İzlenme %", 80), ("subs", "+Abone", 70)], height=20)
        self.videos_tree.bind("<Double-1>", lambda e: self._open_video(self.videos_tree))
        self.video_detail = ctk.CTkTextbox(tab, height=150, wrap="word")
        self.video_detail.pack(fill="x", padx=10, pady=(0, 6))
        self.videos_tree.bind("<<TreeviewSelect>>", lambda e: self._show_video_detail())

    def _show_video_detail(self):
        sel = self.videos_tree.selection()
        if not sel:
            return
        v = db.one("SELECT * FROM videos WHERE id=?", (int(sel[0].split(":")[0]),))
        if not v:
            return
        text = (f"Başlık: {v['title']}\nKanca: {v['hook']}\n\nSenaryo:\n{v['script']}\n\n"
                f"Açıklama:\n{v['description']}\n\nEtiketler: {v['tags']}")
        if v.get("error"):
            text = f"HATA: {v['error']}\n\n" + text
        self.video_detail.delete("1.0", "end")
        self.video_detail.insert("1.0", text)

    # ---------------------------------------------------------------- trends
    def _build_trends(self, tab):
        tab.grid_columnconfigure(0, weight=3)
        tab.grid_columnconfigure(1, weight=2)
        tab.grid_rowconfigure(0, weight=1)
        left = self._card(tab, row=0, column=0, sticky="nsew", padx=4, pady=4)
        ctk.CTkLabel(left, text="En hızlı büyüyen Shorts (son 72 saat)",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=14, pady=(10, 0))
        self.trends_tree = self._tree(left, [
            ("title", "Başlık", 360), ("channel", "Kanal", 140), ("views", "İzlenme", 80),
            ("vph", "Saatlik", 80), ("age", "Yaş (sa)", 70)], height=22)
        self.trends_tree.bind("<Double-1>", lambda e: self._open_video(self.trends_tree))
        right = self._card(tab, row=0, column=1, sticky="nsew", padx=4, pady=4)
        ctk.CTkLabel(right, text="Yapay zekanın trend yorumu",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=14, pady=(10, 0))
        self.trend_text = ctk.CTkTextbox(right, wrap="word", font=ctk.CTkFont(size=13))
        self.trend_text.pack(fill="both", expand=True, padx=8, pady=8)

    # --------------------------------------------------------------- reports
    def _build_reports(self, tab):
        tab.grid_columnconfigure(1, weight=1)
        tab.grid_rowconfigure(0, weight=1)
        left = self._card(tab, row=0, column=0, sticky="nsew", padx=4, pady=4)
        self.reports_tree = self._tree(left, [("date", "Tarih", 110), ("kind", "Tür", 70),
                                              ("title", "Başlık", 220)], height=24)
        self.reports_tree.bind("<<TreeviewSelect>>", lambda e: self._show_report())
        right = self._card(tab, row=0, column=1, sticky="nsew", padx=4, pady=4)
        self.report_text = ctk.CTkTextbox(right, wrap="word", font=ctk.CTkFont(size=13))
        self.report_text.pack(fill="both", expand=True, padx=8, pady=8)

    def _show_report(self):
        sel = self.reports_tree.selection()
        if not sel:
            return
        r = db.one("SELECT * FROM reports WHERE id=?", (int(sel[0]),))
        if r:
            self.report_text.delete("1.0", "end")
            self.report_text.insert("1.0", f"{r['title']}\n\n{r['body']}")

    # ---------------------------------------------------------------- topics
    def _build_topics(self, tab):
        ctk.CTkLabel(tab, text=(
            "İstersen kendi konu fikirlerini ekle (İngilizce). Sıradaki videolar önce bunları kullanır. "
            "Liste boşsa yapay zeka trendlere ve kanal verine bakıp konuyu kendisi seçer. "
            "İzleyicilerin yorumlarda istediği konular da buraya otomatik eklenir."),
            wraplength=1100, justify="left", text_color=MUTED).pack(anchor="w", padx=6, pady=4)
        row = ctk.CTkFrame(tab, fg_color="transparent")
        row.pack(fill="x", padx=6, pady=4)
        self.topic_entry = ctk.CTkEntry(row, placeholder_text="ör. Why octopuses have three hearts")
        self.topic_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.topic_entry.bind("<Return>", lambda e: self._add_topic())
        ctk.CTkButton(row, text="Ekle", width=100, command=self._add_topic).pack(side="left")
        ctk.CTkButton(row, text="Seçileni sil", width=120, fg_color="#444",
                      command=self._del_topic).pack(side="left", padx=6)
        self.topics_tree = self._tree(tab, [("topic", "Konu", 700), ("source", "Kaynak", 120),
                                            ("state", "Durum", 100)], height=20)

    def _add_topic(self):
        t = self.topic_entry.get().strip()
        if t:
            db.execute("INSERT INTO topics_queue(topic,source,added_at) VALUES(?,?,?)",
                       (t, "sen", time.time()))
            self.topic_entry.delete(0, "end")
            self._mark_dirty()

    def _del_topic(self):
        for s in self.topics_tree.selection():
            db.execute("DELETE FROM topics_queue WHERE id=?", (int(s),))
        self._mark_dirty()

    # -------------------------------------------------------------- settings
    def _build_settings(self, tab):
        sf = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        sf.pack(fill="both", expand=True)
        sf.grid_columnconfigure(1, weight=1)
        self.fields: dict[str, ctk.CTkBaseClass] = {}
        c = self.cfg
        r = 0

        def section(title):
            nonlocal r
            ctk.CTkLabel(sf, text=title, font=ctk.CTkFont(size=16, weight="bold"),
                         text_color=ACCENT).grid(row=r, column=0, columnspan=3, sticky="w",
                                                 padx=8, pady=(16, 4))
            r += 1

        def field(key, label, value, kind="entry", options=None, secret=False, hint=""):
            nonlocal r
            ctk.CTkLabel(sf, text=label, anchor="w").grid(row=r, column=0, sticky="w", padx=8, pady=4)
            if kind == "option":
                w = ctk.CTkOptionMenu(sf, values=options)
                w.set(str(value))
            elif kind == "switch":
                w = ctk.CTkSwitch(sf, text="")
                if value:
                    w.select()
            else:
                w = ctk.CTkEntry(sf, show="•" if secret else "")
                w.insert(0, str(value))
            w.grid(row=r, column=1, sticky="ew", padx=8, pady=4)
            if hint:
                ctk.CTkLabel(sf, text=hint, text_color=MUTED, anchor="w").grid(
                    row=r, column=2, sticky="w", padx=8)
            self.fields[key] = w
            r += 1

        section("1. YouTube bağlantısı")
        ctk.CTkButton(sf, text="🔗  YouTube'a Bağlan", height=38, fg_color=ACCENT,
                      command=self._connect_youtube).grid(row=r, column=0, sticky="w", padx=8)
        self.yt_state = ctk.CTkLabel(sf, text="", anchor="w")
        self.yt_state.grid(row=r, column=1, sticky="w", padx=8)
        r += 1
        ctk.CTkButton(sf, text="📄  client_secret.json seç", height=34, fg_color="#444",
                      command=self._pick_client_secret).grid(row=r, column=0, sticky="w", padx=8, pady=4)
        self.secret_state = ctk.CTkLabel(sf, text="", anchor="w", text_color=MUTED)
        self.secret_state.grid(row=r, column=1, sticky="w", padx=8)
        r += 1

        section("2. Yapay zeka")
        field("llm.provider", "Sağlayıcı", c["llm"]["provider"], kind="option",
              options=["gemini", "claude"], hint="gemini ücretsiz · claude ücretli API")
        field("llm.gemini_api_key", "Gemini API anahtarı", c["llm"]["gemini_api_key"],
              secret=True, hint="ücretsiz: aistudio.google.com/apikey")
        field("llm.gemini_model", "Gemini modeli", c["llm"]["gemini_model"],
              hint="boş/eskiyse en iyi Flash modeli otomatik seçilir")
        field("llm.anthropic_api_key", "Claude API anahtarı (isteğe bağlı)", c["llm"]["anthropic_api_key"],
              secret=True, hint="platform.claude.com → API Keys")
        field("llm.claude_model", "Claude modeli", c["llm"]["claude_model"], kind="option",
              options=["claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"])

        section("3. Kanal")
        field("channel.niche", "Kanalın konusu (İngilizce)", c["channel"]["niche"])
        field("channel.audience", "Hedef kitle", c["channel"]["audience"])
        field("youtube.trend_queries", "Trend arama kelimeleri", ", ".join(c["youtube"]["trend_queries"]),
              hint="virgülle ayır")
        field("channel.region_code", "Trend ülkesi", c["channel"]["region_code"], kind="option",
              options=["US", "GB", "CA", "AU", "IN"])

        section("4. Video")
        field("video.voice_name", "Seslendirme", c["video"]["voice_name"], kind="option", options=VOICES)
        field("video.voice_rate", "Konuşma hızı", c["video"]["voice_rate"], hint="1.0 normal, 1.1 önerilen")
        field("video.video_source", "Görüntü kaynağı", c["video"]["video_source"], kind="option",
              options=["pixabay", "pexels"], hint="anahtarı olan kaynak otomatik seçilir")
        field("video.delete_after_upload", "Yükledikten sonra dosyayı sil",
              c["video"]["delete_after_upload"], kind="switch")

        section("5. Yükleme ve zamanlama")
        field("schedule.upload_times", "Günlük yükleme saatleri", ", ".join(c["schedule"]["upload_times"]),
              hint="ör. 09:00, 15:00, 21:00")
        field("youtube.privacy_status", "Görünürlük", c["youtube"]["privacy_status"], kind="option",
              options=["public", "unlisted", "private"], hint="ilk testte private önerilir")
        field("youtube.category_id", "Kategori", c["youtube"]["category_id"], kind="option",
              options=["27", "24", "28", "22"], hint="27 Eğitim · 24 Eğlence · 28 Bilim")
        field("schedule.daily_report_time", "Günlük rapor saati", c["schedule"]["daily_report_time"])

        section("6. MoneyPrinterTurbo (video motoru)")
        field("moneyprinter.url", "Adres", c["moneyprinter"]["url"])
        field("moneyprinter.folder", "Klasörü (otomatik başlatma için)", c["moneyprinter"]["folder"],
              hint=r"ör. C:\MoneyPrinterTurbo")
        field("moneyprinter.python", "Python komutu", c["moneyprinter"]["python"],
              hint=r"ör. C:\MoneyPrinterTurbo\.venv\Scripts\python.exe")
        field("moneyprinter.auto_start", "Uygulama açılınca başlat", c["moneyprinter"]["auto_start"],
              kind="switch")
        field("moneyprinter.pixabay_api_key", "Pixabay API anahtarı", c["moneyprinter"]["pixabay_api_key"],
              secret=True, hint="ücretsiz: pixabay.com/api/docs")
        field("moneyprinter.pexels_api_key", "Pexels API anahtarı (varsa)", c["moneyprinter"]["pexels_api_key"],
              secret=True, hint="isteğe bağlı")

        section("7. Güncelleme ve verilerin")
        v = config.installed_version()
        self.version_lbl = ctk.CTkLabel(
            sf, anchor="w", text=f"Kurulu sürüm: {v.get('sha', '')[:7] or 'bilinmiyor'}"
                                 f"{'  (' + v['date'][:10] + ')' if v.get('date') else ''}")
        self.version_lbl.grid(row=r, column=0, columnspan=2, sticky="w", padx=8)
        r += 1
        ub = ctk.CTkFrame(sf, fg_color="transparent")
        ub.grid(row=r, column=0, columnspan=3, sticky="w", padx=8, pady=4)
        ctk.CTkButton(ub, text="🔍  Güncellemeleri kontrol et", command=self._check_update).pack(
            side="left", padx=(0, 8))
        ctk.CTkButton(ub, text="📂  Veri klasörünü aç", fg_color="#444",
                      command=lambda: self._open_folder(config.USER_DIR)).pack(side="left")
        r += 1
        ctk.CTkLabel(sf, anchor="w", text_color=MUTED, wraplength=900, justify="left", text=(
            f"Ayarların, anahtarların, YouTube girişin ve toplanan tüm veriler şu klasörde durur: "
            f"{config.USER_DIR}\nGüncelleme bu klasöre hiç dokunmaz ve her güncellemeden önce "
            f"veritabanının yedeğini alır.")).grid(row=r, column=0, columnspan=3, sticky="w", padx=8)
        r += 1
        field("update.github_token", "GitHub token (sadece repo gizliyse)",
              c["update"]["github_token"], secret=True, hint="salt okunur token yeterli")

        btns = ctk.CTkFrame(sf, fg_color="transparent")
        btns.grid(row=r, column=0, columnspan=3, sticky="w", padx=8, pady=16)
        ctk.CTkButton(btns, text="💾  Kaydet", height=40, fg_color=ACCENT, command=self._save_settings
                      ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(btns, text="🩺  Bağlantıları test et", height=40, command=self._test_all
                      ).pack(side="left")

    def _save_settings(self, quiet=False):
        c = self.cfg
        for key, w in self.fields.items():
            sec, name = key.split(".")
            if isinstance(w, ctk.CTkSwitch):
                val = bool(w.get())
            else:
                val = w.get().strip()
            if key in ("youtube.trend_queries", "schedule.upload_times"):
                val = [x.strip() for x in val.split(",") if x.strip()]
            if key == "video.voice_rate":
                try:
                    val = float(val)
                except ValueError:
                    val = 1.1
            c[sec][name] = val
        try:
            for t in c["schedule"]["upload_times"] + [c["schedule"]["daily_report_time"]]:
                dt.datetime.strptime(t, "%H:%M")
        except ValueError:
            messagebox.showerror("Hatalı saat", "Saatleri SS:DD biçiminde yaz, ör. 09:00")
            return
        config.save(c)
        old_proc = self.engine.mpt._proc
        self.engine.reload(c)
        self.engine.mpt._proc = old_proc
        m = c["moneyprinter"]
        # Use whichever stock-video source has a key (Pixabay if Pexels has none).
        if m.get("pixabay_api_key") and not m.get("pexels_api_key"):
            c["video"]["video_source"] = "pixabay"
        elif m.get("pexels_api_key") and not m.get("pixabay_api_key"):
            c["video"]["video_source"] = "pexels"
        config.save(c)
        threading.Thread(target=self.engine.mpt.write_material_keys,
                         args=({"pexels": m.get("pexels_api_key", ""),
                                "pixabay": m.get("pixabay_api_key", "")},), daemon=True).start()
        if "video.video_source" in self.fields:
            self.fields["video.video_source"].set(c["video"]["video_source"])
        if not quiet:
            messagebox.showinfo("Kaydedildi", "Ayarlar kaydedildi.")
        self._mark_dirty()

    def _pick_client_secret(self):
        path = filedialog.askopenfilename(title="client_secret.json seç",
                                          filetypes=[("JSON", "*.json")])
        if not path:
            return
        import json as _json
        import shutil as _shutil
        try:
            data = _json.loads(open(path, encoding="utf-8").read())
            if "installed" not in data:
                raise ValueError
        except Exception:
            messagebox.showerror("Yanlış dosya", "Bu dosya bir 'Desktop app' OAuth istemcisi değil. "
                                 "Google Cloud'da Desktop app türünde istemci oluşturup JSON'unu indir.")
            return
        _shutil.copy2(path, config.CLIENT_SECRET_PATH)
        messagebox.showinfo("Tamam", "client_secret.json kaydedildi. Şimdi 'YouTube'a Bağlan'a bas.")
        self._mark_dirty()

    @staticmethod
    def _open_folder(path):
        import os as _os
        import subprocess as _sp
        if sys.platform == "win32":
            _os.startfile(str(path))
        else:
            _sp.Popen(["xdg-open", str(path)])

    def _check_update(self, silent=False):
        def work():
            try:
                info = updater.check(self.cfg)
            except Exception as e:
                if not silent:
                    err = str(e)
                    self.after(0, lambda: messagebox.showerror("Güncelleme", err))
                return
            self.update_info = info if info["available"] else None
            def show():
                if info["available"]:
                    self.update_btn.grid(row=0, column=2, padx=(0, 8))
                    if not silent:
                        self._do_update()
                else:
                    self.update_btn.grid_forget()
                    if not silent:
                        messagebox.showinfo("Güncelleme", "Uygulama güncel 👍")
            self.after(0, show)
        threading.Thread(target=work, daemon=True).start()

    def _do_update(self):
        info = self.update_info
        if not info:
            return
        if self.engine.busy:
            messagebox.showwarning("Bekle", "Şu an bir iş çalışıyor. Bitince tekrar dene.")
            return
        if not messagebox.askyesno(
                "Güncelleme var",
                f"Yeni sürüm: {info['message']}\n({info['date'][:10]})\n\n"
                "Uygulama kapanıp güncellenecek ve kendiliğinden yeniden açılacak. "
                "Ayarların ve verilerin korunur. Devam edilsin mi?"):
            return
        self.status_lbl.configure(text="⏳ Güncelleme indiriliyor...")

        def work():
            try:
                updater.backup_database()
                src = updater.download(self.cfg, info["latest_sha"])
                updater.launch_helper(self.cfg, src, info)
            except Exception as e:
                err = str(e)
                self.after(0, lambda: messagebox.showerror("Güncelleme başarısız", err))
                return
            self.after(0, self._close_for_update)
        threading.Thread(target=work, daemon=True).start()

    def _close_for_update(self):
        self.engine.stop()
        self.destroy()

    def _connect_youtube(self):
        def work():
            try:
                ch = youtube.connect()
                db.kv_set("channel", ch)
                self.after(0, lambda: messagebox.showinfo(
                    "Bağlandı", f"YouTube kanalı bağlandı: {ch['title']}"))
            except Exception as e:
                err = str(e)
                self.after(0, lambda: messagebox.showerror("Bağlanamadı", err))
            self._mark_dirty()
        threading.Thread(target=work, daemon=True).start()

    def _test_all(self):
        self._save_settings(quiet=True)

        def work():
            from .llm import LLM
            lines = []
            try:
                LLM(self.cfg).json("Reply in JSON.", "Say ok.",
                                   {"type": "object", "properties": {"ok": {"type": "boolean"}},
                                    "required": ["ok"], "additionalProperties": False}, max_tokens=2000)
                lines.append(f"✓ Yapay zeka çalışıyor ({self.cfg['llm']['provider']})")
                config.save(self.cfg)  # keep an auto-selected Gemini model
            except Exception as e:
                lines.append(f"✗ Yapay zeka: {e}")
            try:
                ch = youtube.channel_info()
                lines.append(f"✓ YouTube bağlı: {ch['title']}")
            except Exception as e:
                lines.append(f"✗ YouTube: {e}")
            m = self.cfg["moneyprinter"]
            lines.append("✓ Stok video anahtarı var" if (m.get("pixabay_api_key") or m.get("pexels_api_key"))
                         else "✗ Pixabay API anahtarı eksik")
            lines.append("✓ MoneyPrinterTurbo çalışıyor" if self.engine.mpt.is_up()
                         else "✗ MoneyPrinterTurbo çalışmıyor (adresi veya klasörü kontrol et)")
            msg = "\n".join(lines)
            self.after(0, lambda: messagebox.showinfo("Bağlantı testi", msg))
        threading.Thread(target=work, daemon=True).start()

    # ------------------------------------------------------------------ logs
    def _build_logs(self, tab):
        self.log_box = ctk.CTkTextbox(tab, wrap="none", font=ctk.CTkFont(family="Consolas", size=12))
        self.log_box.pack(fill="both", expand=True, padx=4, pady=4)

    # ============================================================== actions
    def _run(self, job):
        names = {"produce": "Video üretimi", "trends": "Trend taraması",
                 "stats": "İstatistik güncelleme", "report": "Rapor"}
        if not self.engine.submit(job):
            messagebox.showinfo("Sırada", f"{names[job]} zaten sırada.")

    def _toggle_autopilot(self):
        self.cfg["schedule"]["enabled"] = bool(self.autopilot.get())
        config.save(self.cfg)

    def _open_video(self, tree):
        sel = tree.selection()
        if not sel:
            return
        vid = sel[0].split(":")[-1]
        if len(vid) == 11:
            webbrowser.open(f"https://www.youtube.com/shorts/{vid}")

    def _whats_new(self):
        """Show the changelog once after the app was updated to a new version."""
        seen = db.kv_get("seen_version")
        db.kv_set("seen_version", __version__)
        if seen == __version__:
            return
        if not seen and not config.installed_version():
            return  # fresh install, nothing to announce
        path = config.APP_DIR / "CHANGELOG.md"
        if not path.exists():
            return
        text = path.read_text(encoding="utf-8")
        section = text.split("\n## ")[1] if "\n## " in text else text
        win = ctk.CTkToplevel(self)
        win.title("Yenilikler")
        win.geometry("520x360")
        win.transient(self)
        ctk.CTkLabel(win, text=f"🎉 Güncellendi: v{__version__}",
                     font=ctk.CTkFont(size=18, weight="bold"), text_color=ACCENT).pack(pady=(16, 6))
        box = ctk.CTkTextbox(win, wrap="word", font=ctk.CTkFont(size=13))
        box.pack(fill="both", expand=True, padx=16, pady=8)
        box.insert("1.0", "\n".join(section.splitlines()[1:]).strip())
        box.configure(state="disabled")
        ctk.CTkButton(win, text="Tamam", fg_color=ACCENT, command=win.destroy).pack(pady=(0, 16))

    def _first_run_hint(self):
        missing = []
        from .llm import LLM
        if not LLM(self.cfg).ready():
            missing.append("• Ücretsiz Gemini API anahtarını gir (aistudio.google.com/apikey)")
        m = self.cfg["moneyprinter"]
        if not (m.get("pixabay_api_key") or m.get("pexels_api_key")):
            missing.append("• Ücretsiz Pixabay API anahtarını gir")
        if not youtube.is_connected():
            if not config.find_client_secret().exists():
                missing.append("• client_secret.json dosyasını seç")
            missing.append("• YouTube'a bağlan")
        if missing:
            self.tabs.set("Ayarlar")
            messagebox.showinfo("Hoş geldin!", "Başlamak için Ayarlar sekmesinde:\n\n" + "\n".join(missing))

    def _on_close(self):
        if self.engine.busy and not messagebox.askyesno(
                "Çıkış", "Şu an bir iş çalışıyor. Yine de kapatılsın mı?"):
            return
        self.engine.stop()
        self.destroy()

    # ============================================================== refresh
    def _mark_dirty(self):
        self._dirty = True

    def _poll(self):
        while not self.log_q.empty():
            self.log_box.insert("end", self.log_q.get() + "\n")
            self.log_box.see("end")
        busy = self.engine.busy
        waiting = self.engine.jobs.qsize()
        text = self.engine.status
        if busy:
            text = "⏳ " + text
        if waiting:
            text += f"   (sırada {waiting} iş)"
        self.status_lbl.configure(text=text)
        self.progress.set(self.engine.progress / 100 if busy else (1 if self.engine.progress == 100 else 0))
        if self._dirty:
            self._dirty = False
            try:
                self._refresh_all()
            except Exception as e:
                log.error("UI refresh: %s", e)
        self.after(500, self._poll)

    def _refresh_all(self):
        self._refresh_kpis()
        self._refresh_videos()
        self._refresh_trends()
        self._refresh_reports()
        self._refresh_topics()
        self._draw_chart()
        ch = db.kv_get("channel")
        self.yt_state.configure(text=(f"✓ Bağlı: {ch['title']}" if ch and youtube.is_connected()
                                      else "Bağlı değil"))
        self.secret_state.configure(text="✓ client_secret.json hazır" if config.find_client_secret().exists()
                                    else "Önce Google Cloud'dan indirdiğin client_secret.json dosyasını seç")

    def _latest_stats(self) -> dict[str, dict]:
        rows = db.query(
            "SELECT s.* FROM stats s JOIN (SELECT youtube_id, MAX(taken_at) t FROM stats "
            "GROUP BY youtube_id) m ON m.youtube_id=s.youtube_id AND m.t=s.taken_at")
        return {r["youtube_id"]: r for r in rows}

    def _refresh_kpis(self):
        ch = db.kv_get("channel") or {}
        self.kpi["subs"].configure(text=fmt_num(ch.get("subscribers")))
        self.kpi["total"].configure(text=fmt_num(ch.get("views")))
        daily = self._daily_views(8)
        self.kpi["views7"].configure(text=fmt_num(sum(v for _, v in daily[-7:])) if daily else "–")
        stats = self._latest_stats()
        rets = [s["avg_view_pct"] for s in stats.values() if s.get("avg_view_pct")]
        self.kpi["retention"].configure(text=f"%{sum(rets) / len(rets):.0f}" if rets else "–")
        start = dt.datetime.combine(dt.date.today(), dt.time()).timestamp()
        n = db.one("SELECT COUNT(*) AS n FROM videos WHERE status='uploaded' AND uploaded_at>=?",
                   (start,))["n"]
        self.kpi["today"].configure(text=f"{n} / {len(self.cfg['schedule']['upload_times'])}")
        self.kpi["next"].configure(text=self._next_slot())

    def _next_slot(self) -> str:
        if not self.cfg["schedule"].get("enabled", True):
            return "Kapalı"
        now = dt.datetime.now()
        done = db.kv_get("slots_done", {})
        for day in (0, 1):
            d = now.date() + dt.timedelta(days=day)
            for t in sorted(self.cfg["schedule"]["upload_times"]):
                h, m = (int(x) for x in t.split(":"))
                slot = dt.datetime.combine(d, dt.time(h, m))
                if slot > now and f"{d:%Y-%m-%d} {t}" not in done:
                    return t if day == 0 else f"Yarın {t}"
        return "–"

    def _daily_views(self, days: int) -> list[tuple[str, int]]:
        """Approximate views gained per day from stats snapshots."""
        rows = db.query("SELECT youtube_id, taken_at, views FROM stats WHERE taken_at>=? "
                        "ORDER BY taken_at", (time.time() - (days + 1) * 86400,))
        per_day_max: dict[str, dict[str, int]] = {}
        for r in rows:
            day = dt.date.fromtimestamp(r["taken_at"]).isoformat()
            per_day_max.setdefault(day, {})[r["youtube_id"]] = r["views"] or 0
        out, prev = [], {}
        for i in range(days, -1, -1):
            day = (dt.date.today() - dt.timedelta(days=i)).isoformat()
            cur = dict(prev)
            cur.update(per_day_max.get(day, {}))
            gained = sum(max(cur[k] - prev.get(k, 0), 0) for k in cur)
            if i < days:
                out.append((day, gained))
            prev = cur
        return out

    def _draw_chart(self):
        c = self.chart
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        data = self._daily_views(14)
        if w < 50 or not data:
            return
        peak = max((v for _, v in data), default=0)
        if peak == 0:
            c.create_text(w / 2, h / 2, text="Henüz izlenme verisi yok. Video yüklendikçe burası dolacak.",
                          fill="#9AA0A6", font=("Segoe UI", 11))
            return
        pad_l, pad_b, pad_t = 40, 24, 16
        bw = (w - pad_l - 10) / len(data)
        for i, (day, v) in enumerate(data):
            x0 = pad_l + i * bw + bw * 0.15
            x1 = pad_l + (i + 1) * bw - bw * 0.15
            y1 = h - pad_b
            y0 = y1 - (h - pad_b - pad_t) * v / peak
            c.create_rectangle(x0, y0, x1, y1, fill=ACCENT, width=0)
            c.create_text((x0 + x1) / 2, y1 + 11, text=day[8:10] + "." + day[5:7],
                          fill="#9AA0A6", font=("Segoe UI", 8))
            if v:
                c.create_text((x0 + x1) / 2, y0 - 8, text=fmt_num(v), fill="#E8EAED",
                              font=("Segoe UI", 8))

    def _fill(self, tree, rows):
        tree.delete(*tree.get_children())
        for iid, values in rows:
            tree.insert("", "end", iid=iid, values=values)

    def _refresh_videos(self):
        stats = self._latest_stats()
        vids = db.query("SELECT * FROM videos ORDER BY id DESC LIMIT 300")
        rows = []
        for v in vids:
            s = stats.get(v["youtube_id"] or "", {})
            date = dt.datetime.fromtimestamp(v["uploaded_at"] or v["created_at"]).strftime("%d.%m %H:%M")
            ret = f"%{s['avg_view_pct']:.0f}" if s.get("avg_view_pct") else "–"
            rows.append((f"{v['id']}:{v['youtube_id'] or ''}",
                         (date, v["title"] or v["topic"], v["topic"], STATUS_TR.get(v["status"], v["status"]),
                          fmt_num(s.get("views")), fmt_num(s.get("likes")), fmt_num(s.get("comments")),
                          ret, fmt_num(s.get("subs_gained")))))
        self._fill(self.videos_tree, rows)
        self._fill(self.dash_videos, [(iid, (r[0], r[1], r[3], r[4], r[5], r[7])) for iid, r in rows[:20]])

    def _refresh_trends(self):
        last = db.one("SELECT MAX(scanned_at) AS t FROM trends")
        rows = []
        if last and last["t"]:
            for i, t in enumerate(db.query(
                    "SELECT * FROM trends WHERE scanned_at=? ORDER BY views_per_hour DESC LIMIT 100",
                    (last["t"],))):
                rows.append((f"{i}:{t['youtube_id']}", (t["title"], t["channel"], fmt_num(t["views"]),
                                                       fmt_num(t["views_per_hour"]), t["age_hours"])))
        self._fill(self.trends_tree, rows)
        self._fill(self.dash_trends, [(iid, (r[0], r[3])) for iid, r in rows[:20]])
        rep = db.one("SELECT * FROM reports WHERE kind='trend' ORDER BY id DESC LIMIT 1")
        self.trend_text.delete("1.0", "end")
        self.trend_text.insert("1.0", rep["body"] if rep else "Henüz trend analizi yok. "
                               "Panelde 'Trendleri Tara'ya bas.")

    def _refresh_reports(self):
        reps = db.query("SELECT id, created_at, kind, title FROM reports ORDER BY id DESC LIMIT 200")
        kinds = {"daily": "Günlük", "trend": "Trend", "error": "Hata"}
        self._fill(self.reports_tree, [
            (str(r["id"]), (dt.datetime.fromtimestamp(r["created_at"]).strftime("%d.%m %H:%M"),
                            kinds.get(r["kind"], r["kind"]), r["title"])) for r in reps])
        daily = db.one("SELECT * FROM reports WHERE kind='daily' ORDER BY id DESC LIMIT 1")
        strategy = db.kv_get("strategy")
        self.dash_report.delete("1.0", "end")
        if daily:
            self.dash_report.insert("1.0", f"{daily['title']}\n\n{daily['body']}")
        elif strategy:
            self.dash_report.insert("1.0", str(strategy))
        else:
            self.dash_report.insert("1.0", (
                "Henüz rapor yok.\n\nVideolar yüklendikçe yapay zeka her gün izlenme, beğeni, izlenme "
                "oranı ve yorumları inceleyip burada Türkçe rapor yazacak. Hangi konuların ve "
                "kancaların işe yaradığını öğrenip sonraki videoları buna göre üretecek."))

    def _refresh_topics(self):
        rows = db.query("SELECT * FROM topics_queue ORDER BY used, id DESC LIMIT 300")
        self._fill(self.topics_tree, [
            (str(r["id"]), (r["topic"], {"comment": "izleyici yorumu"}.get(r["source"], r["source"]),
                            "Kullanıldı" if r["used"] else "Sırada")) for r in rows])


def run():
    app = App()
    app.mainloop()
