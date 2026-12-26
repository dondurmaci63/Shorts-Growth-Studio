"""Every word the window shows, Turkish first then English, plus number and date formats."""

from __future__ import annotations

import datetime as dt

LANGS = {"tr": "Türkçe", "en": "English"}
CREATOR = "Konserve"

# key: (Turkish, English)
T: dict[str, tuple[str, str]] = {
    "made_by": ("Yapımcı", "Made by"),
    "nav_home": ("Kanallar", "Channels"), "nav_compare": ("Karşılaştır", "Compare"), "nav_videos": ("Videolar", "Videos"),
    "nav_ideas": ("Fikirler", "Ideas"), "nav_comments": ("Yorumlar", "Comments"), "nav_settings": ("Ayarlar", "Settings"),
    "nav_channel": ("Kanal", "Channel"), "nav_community": ("Topluluk", "Community"),
    "loading": ("Yükleniyor…", "Loading…"), "page_error": ("Bu sayfada bir sorun oldu: {e}", "This page had a problem: {e}"),
    "ui_error": ("Bir sorun oldu, kayda geçti: {e}", "Something went wrong and was logged: {e}"),
    "not_yet": ("henüz yok", "not yet"), "today": ("bugün", "today"), "tomorrow": ("yarın", "tomorrow"),
    "save": ("Kaydet", "Save"), "cancel": ("Vazgeç", "Cancel"), "close": ("Kapat", "Close"), "all": ("Tüm kanallar", "All channels"),
    "channel": ("Kanal", "Channel"), "title": ("Başlık", "Title"), "date": ("Tarih", "Date"), "status": ("Durum", "Status"),
    "time": ("Saat", "Time"), "open": ("Aç", "Open"), "delete": ("Sil", "Delete"),
    # home
    "auto_on": ("Otomatik çalışma: AÇIK", "Automatic mode: ON"), "auto_off": ("Otomatik çalışma: DURDURULDU", "Automatic mode: STOPPED"),
    "stop_all": ("Hepsini durdur", "Stop all"), "start_all": ("Hepsini başlat", "Start all"),
    "add_channel": ("Kanal ekle", "Add channel"), "new_channel_name": ("YouTube'da açtığın yeni kanalın adı:", "Name of the channel you opened on YouTube:"),
    "topic_given": ("Konusunu seçtim: {x}. İstersen buradan değiştir. YouTube'u bağlayınca logo, banner ve açıklamayı da hazırlarım.",
                    "I picked its topic: {x}. You can change it here. Once YouTube is connected I also prepare the logo, banner and description."),
    "make_now": ("Şimdi video yap", "Make a video now"), "on": ("Açık", "On"), "off": ("Kapalı", "Off"),
    "now": ("Şimdi: {x}", "Now: {x}"), "idle": ("bekliyor", "waiting"), "stopped": ("durduruldu", "stopped"),
    "channel_off": ("kapalı", "off"), "in_queue": ("sırada: {x}", "queued: {x}"),
    "next_video": ("Sıradaki video: {x}", "Next video: {x}"), "today_count": ("Bugün: {done}/{total} video", "Today: {done}/{total} videos"),
    "waiting_n": ("{n} onay bekliyor", "{n} to approve"),
    "plan_today": ("Bugünün planı", "Today's plan"), "plan_empty": ("Bugün için plan yok.", "Nothing planned for today."),
    "st_done": ("yapıldı", "done"), "st_making": ("yapılıyor", "being made"), "st_ready": ("hazır", "ready"), "st_review": ("onay bekliyor", "to approve"), "st_waiting": ("bekliyor", "waiting"),
    "p_key": ("Yapay zekâ anahtarı yok.", "No AI key yet."), "b_key": ("Anahtar ekle", "Add key"),
    "p_secret": ("Google giriş dosyası (client_secret.json) yok.", "The Google sign-in file (client_secret.json) is missing."),
    "b_secret": ("Dosyayı seç", "Choose file"),
    "p_connect": ("YouTube bağlı değil.", "YouTube is not connected."), "b_connect": ("YouTube'u bağla", "Connect YouTube"),
    "p_stock": ("Pixabay anahtarı yok (görüntüler için).", "No Pixabay key (needed for footage)."),
    "p_failed": ("Son video yapılamadı: {e}", "The last video failed: {e}"), "b_retry": ("Tekrar dene", "Try again"),
    "b_logs": ("Kayıtlara bak", "See the log"),
    "already_queued": ("Bu iş zaten sırada.", "That job is already queued."), "queued_ok": ("Sıraya alındı.", "Queued."),
    "job_produce": ("video yapma", "making a video"), "job_trends": ("trend tarama", "trend scan"),
    "job_analyze": ("inceleme", "analysis"), "job_stats": ("sayıları alma", "reading numbers"), "job_report": ("rapor", "report"),
    "job_upkeep": ("bakım", "upkeep"), "job_connect": ("bağlanma", "connecting"), "job_backup": ("yedekleme", "backup"),
    "job_profile": ("kanal sayfası", "channel page"), "job_community": ("topluluk gönderisi", "community post"),
    # channel page
    "ch_auto": ("Uygulama kanalı kendisi yönetsin", "Let the app manage the channel"),
    "ch_managed": ("Açıklama, anahtar kelimeler, ülke, dil, tanıtım videosu, banner, filigran ve ana sayfa sıralarını uygulama ayarlar. Son değişiklik: {last}.",
                   "The app sets the description, keywords, country, language, trailer, banner, watermark and home page rows. Last change: {last}."),
    "ch_manual": ("Kapalı: uygulama yalnızca öneri hazırlar, YouTube'da kendiliğinden bir şey değiştirmez. Son değişiklik: {last}.",
                  "Off: the app only prepares suggestions and changes nothing on YouTube by itself. Last change: {last}."),
    "ch_offline": ("Bu kanal YouTube'a bağlı değil.", "This channel is not connected to YouTube."),
    "go_settings": ("Ayarlar'a git", "Go to Settings"),
    "art_banner": ("Banner", "Banner"), "art_logo": ("Logo", "Logo"), "art_watermark": ("Filigran", "Watermark"),
    "not_drawn": ("Henüz çizilmedi", "Not drawn yet"), "put_banner": ("Bu bannerı kanala koy", "Put this banner on"),
    "redraw": ("Yeniden çiz", "Redraw"), "put_logo": ("Logoyu tak", "Set the logo"),
    "rename_channel": ("Kanal adını değiştir", "Rename channel"),
    "logo_steps": ("Logoyu YouTube uygulamalara kapalı tutuyor. “Logoyu tak”a bas: dosya ve YouTube Studio açılır.\nStudio'da Resim bölümünden “Yükle”ye bas, logo.png dosyasını seç ve “Yayınla”ya bas.",
                   "YouTube doesn't let apps set the logo. Press “Set the logo”: the file and YouTube Studio open.\nIn Studio, under Picture press “Upload”, choose logo.png and press “Publish”."),
    "f_description": ("Açıklama", "Description"), "f_keywords": ("Anahtar kelimeler", "Keywords"),
    "f_language": ("Kanal dili", "Channel language"), "f_trailer": ("Tanıtım videosu", "Trailer video"),
    "f_kids": ("Çocuklara özel", "Made for kids"), "no_trailer": ("Yok", "None"), "yes": ("Evet", "Yes"), "no": ("Hayır", "No"),
    "kids_warning": ("Çocuklara özel kanalda yorumlar ve Topluluk kapanır.", "Comments and Community are switched off for kids' channels."),
    "by_app": ("Otomatik", "Automatic"), "by_hand": ("Elle", "By hand"), "back_auto": ("Otomatiğe döndür", "Back to automatic"),
    "save_youtube": ("YouTube'a kaydet", "Save to YouTube"), "best_now": ("Şimdi en iyisini yap", "Do the best now"),
    "restore": ("Eski haline döndür", "Put it back"),
    "confirm_restore": ("Kanal sayfası uygulamadan önceki haline döndürülsün mü? Yazılar ve eski banner geri gelir; filigran ve ana sayfa sıraları kalır, onları YouTube Studio'dan kaldırabilirsin. Otomatik yönetim de kapanır.",
                        "Put the channel page back as it was before the app? The texts and the old banner come back; the watermark and the home page rows stay and can be removed in YouTube Studio. Automatic managing is switched off too."),
    "restored": ("Eski haline döndürüldü.", "Put back as it was."), "saving": ("YouTube'a gönderiliyor…", "Sending to YouTube…"),
    "saved_youtube": ("YouTube'a kaydedildi.", "Saved to YouTube."), "banner_on": ("Banner kanala kondu.", "The banner is on the channel."),
    "nothing_changed": ("Değiştirilen bir şey yok.", "Nothing was changed."),
    # community
    "new_post": ("Yeni gönderi hazırla", "Write a new post"), "post_auto_on": ("Gönderiler otomatik yayınlansın", "Publish posts automatically"),
    "per_week": ("Haftada gönderi:", "Posts per week:"), "mixed": ("Farklı", "Mixed"),
    "poll_why": ("Anketleri sen paylaşırsın (tek tık): YouTube uygulamaların anket yayınlamasına henüz izin vermiyor.",
                 "You share polls yourself (one click): YouTube doesn't let apps publish polls yet."),
    "kind_text": ("Yazı", "Text"), "kind_poll": ("Anket", "Poll"), "kind_image": ("Resimli", "Picture"), "kind_news": ("Duyuru", "News"),
    "kind": ("Tür", "Kind"), "text": ("Metin", "Text"),
    "post_you": ("Senin paylaşman gerekiyor.", "Waiting for you to share it."),
    "post_auto": ("Kendiliğinden yayınlanacak: {at}", "Will be published by itself: {at}"),
    "copy_open": ("Kopyala ve YouTube'u aç", "Copy and open YouTube"), "posted": ("Paylaştım", "I shared it"),
    "show_image": ("Resmi göster", "Show picture"),
    "copy": ("Kopyala", "Copy"),
    "copied": ("Kopyalandı. YouTube'da yapıştır ve paylaş.", "Copied. Paste it on YouTube and post."),
    "no_posts": ("Bekleyen gönderi yok.", "No posts waiting."), "post_history": ("Geçmiş", "History"),
    "ps_published": ("yayınlandı", "published"), "ps_done": ("sen paylaştın", "shared by you"),
    "ps_skipped": ("geçildi", "skipped"), "ps_unclear": ("YouTube'da kontrol et", "check on YouTube"),
    "com_offline": ("YouTube'a bağlı değil: {names}", "Not connected to YouTube: {names}"),
    "com_kids": ("Çocuklara özel kanalda Topluluk yok: {names}", "Kids' channels have no Community: {names}"),
    "todo_wait": ("Senden {n} küçük iş bekleniyor (logo, kanal adı).",
                  "{n} small jobs wait for you (logo, channel name)."),
    "todo_go": ("Hallet", "Do it"), "todo_title": ("Hallet", "To do"),
    "todo_done": ("Yaptım, sonraki", "Done, next"),
    "todo_none": ("Senden beklenen bir iş yok.", "Nothing is waiting for you."),
    "todo_finished": ("Hepsi bitti.", "All done."),
    "todo_logo": ("logo", "logo"), "todo_name": ("kanal adı", "channel name"),
    "todo_post": ("gönderi", "post"), "todo_poll": ("anket", "poll"),
    "todo_how_logo": ("Hallet'e bas. Açılan sayfada \"Resim\" bölümünden, klasörde seçili duran logoyu yükle ve Yayınla'ya "
                      "bas.",
                      "Press Do it. On the page, upload the logo shown in the folder under \"Picture\" and press "
                      "Publish."),
    "todo_how_name": ("Şu anki ad: {old}. Hallet'e bas, açılan sayfada ad kutusuna İngilizce adı yapıştır ve Yayınla'ya bas. "
                      "Aşağıda öneri varsa kopyalanır.",
                      "Current name: {old}. Press Do it, paste the English name on the page and press Publish. If a "
                      "suggestion is shown below, it is copied."),
    "todo_how_post": ("Hallet'e bas. Metin kopyalanır; açılan sayfada yapıştır ve Yayınla'ya bas.",
                      "Press Do it. The text is copied; paste it on the page and press Post."),
    "todo_how_poll": ("Hallet'e bas. Soru kopyalanır; açılan sayfada metin anketi seç, soruyu yapıştır, sonra şıkları "
                      "aşağıdan tek tek kopyala.",
                      "Press Do it. The question is copied; choose a text poll on the page, paste it, then copy the "
                      "options one by one."),
    "todo_picture": ("Resmi klasörde seçili durur, gönderiye ekle.", "Its picture is shown in the folder, add it."),
    "todo_account": ("Sayfada doğru kanalın seçili olduğuna bak: sağ üstteki profil resminden kanal değiştirebilirsin.",
                     "Check that the right channel is selected: switch it from your picture at the top right."),
    # compare
    "days_n": ("Son {n} gün", "Last {n} days"), "refresh_numbers": ("Sayıları yenile", "Refresh numbers"),
    "metric": ("Ölçü", "Metric"), "best_note": ("★ = o satırda en iyi kanal", "★ = best channel in that row"),
    "m_subscribers": ("Abone", "Subscribers"), "m_subs_gain": ("Abone artışı", "Subscribers gained"),
    "m_total": ("Toplam izlenme", "Total views"), "m_period": ("Dönem izlenmesi", "Views in period"),
    "m_change": ("Değişim", "Change"), "m_per_video": ("Video başına izlenme", "Views per video"),
    "m_watched": ("İzlenme oranı", "Watched share"), "m_likes": ("Beğeni", "Likes"), "m_like_rate": ("Beğeni oranı", "Like rate"),
    "m_comments": ("Yorum", "Comments"), "m_videos_total": ("Toplam video", "All videos"),
    "m_videos_period": ("Dönemde video", "Videos in period"), "m_quality": ("Kalite puanı", "Quality score"),
    "m_best_video": ("En iyi video", "Best video"), "m_last_at": ("Son video", "Last video"), "m_next_at": ("Sıradaki video", "Next video"),
    "m_updated": ("Güncellendi", "Updated"), "few_data": ("(az veri)", "(little data)"),
    "chart_title": ("Günlük izlenme", "Views per day"), "chart_empty": ("Grafik için henüz veri yok.", "No data for a chart yet."),
    "detail_title": ("Kanalın videoları", "Videos of the channel"), "views": ("İzlenme", "Views"), "watched": ("İzlenme %", "Watched %"),
    "result": ("Sonuç", "Result"), "channel_report": ("Kanal raporu", "Channel report"), "video_detail": ("Video ayrıntısı", "Video details"),
    "v_hit": ("Tuttu", "Hit"), "v_good": ("İyi", "Good"), "v_normal": ("Normal", "Normal"), "v_low": ("Zayıf", "Weak"), "v_new": ("Yeni", "New"),
    "times_usual": ("Kanalın olağan videosunun {x} katı (ilk 48 saat).", "{x} times the channel's usual video (first 48 hours)."),
    "retention": ("İlk 3 saniyeden sonra %{start} izliyor. En büyük kayıp {at}. saniyede. Sona kalan: %{end}.",
                  "{start}% still watch after 3 s. Biggest loss at second {at}. {end}% reach the end."),
    "ypp": ("Para kazanma yolu: {subs} / 1.000 abone, {views} / 10 milyon Shorts izlenmesi (90 gün).",
            "Partner Program: {subs} / 1,000 subscribers, {views} / 10 million Shorts views (90 days)."),
    "best_hours": ("En iyi yayın saatleri: {x}", "Best publish hours: {x}"), "best_looks": ("Görünümler (ilk 48 saat): {x}", "Looks (first 48 hours): {x}"),
    "no_reports": ("Henüz rapor yok.", "No reports yet."), "open_youtube": ("YouTube'da aç", "Open on YouTube"),
    # videos
    "g_review": ("Onay bekliyor", "Waiting for approval"), "g_upcoming": ("Sırada", "Upcoming"), "g_published": ("Yayında", "Published"),
    "g_failed": ("Yapılamadı", "Failed"), "open_file": ("Videoyu izle", "Watch video"), "edit_title": ("Başlığı değiştir", "Edit title"),
    "new_title": ("Yeni başlık:", "New title:"), "approve": ("Onayla ve yayınla", "Approve and publish"), "reject": ("Reddet", "Reject"),
    "retry": ("Tekrar dene", "Try again"), "cancel_job": ("İşi iptal et", "Cancel job"), "cancel_publish": ("Yayını iptal et", "Cancel publishing"),
    "confirm_cancel_publish": ("YouTube'daki zamanlanmış yayın iptal edilsin mi? Video silinmez, gizli kalır.",
                               "Cancel the scheduled publishing on YouTube? The video is kept, as private."),
    "too_late": ("Video zaten yayında; iptal edilemedi.", "The video is already public; nothing was cancelled."),
    "script": ("Metni oku", "Read the script"), "no_script": ("Bu videonun kayıtlı metni yok.", "No script saved."),
    "confirm_reject": ("Bu video reddedilsin mi?", "Reject this video?"),
    "no_file": ("Video dosyası bulunamadı.", "The video file was not found."), "vs_scheduled": ("YouTube'da zamanlı", "scheduled on YouTube"),
    "vs_ready": ("hazır", "ready"), "vs_generating": ("yapılıyor", "being made"), "vs_public": ("yayında", "public"),
    "vs_private": ("gizli", "private"), "vs_review": ("onay bekliyor", "needs approval"), "vs_failed": ("hata", "error"),
    "vs_interrupted": ("yarım kaldı", "interrupted"), "vs_queued": ("sırada", "queued"), "vs_waiting": ("bekliyor", "waiting"),
    "reason": ("Neden: {x}", "Reason: {x}"), "notes": ("Kontrol notları: {x}", "Check notes: {x}"),
    "empty_videos": ("Henüz video yok.", "No videos yet."), "select_row": ("Listeden bir video seç.", "Pick a video in the list."),
    # ideas
    "add_topic": ("Konu ekle", "Add topic"), "topic_hint": ("Sıradaki videoda anlatılmasını istediğin konuyu yaz.", "Type a topic you want in a coming video."),
    "queue": ("Sıradaki konular", "Topic queue"), "source": ("Nereden", "Source"), "src_you": ("sen", "you"), "src_followup": ("devam", "follow-up"),
    "src_trend": ("trend", "trend"), "src_comment": ("yorum", "comment"), "remove": ("Sıradan çıkar", "Remove"),
    "trends": ("Trend konular", "Trending topics"), "scan_now": ("Şimdi tara", "Scan now"), "to_queue": ("Sıraya ekle", "Add to queue"),
    "per_hour": ("Saatte izlenme", "Views per hour"), "comment_ideas": ("Yorumlardan fikirler", "Ideas from comments"), "votes": ("Oy", "Votes"),
    "hit": ("Bu video tuttu: “{title}”. Devamı yapılsın mı?", "This video was a hit: “{title}”. Make a follow-up?"),
    "make_followup": ("Devamını yap", "Make follow-up"),
    # comments
    "author": ("Yazan", "Author"), "comment": ("Yorum", "Comment"), "c_pending": ("cevap bekliyor", "reply waiting"),
    "c_new": ("yeni", "new"), "c_flagged": ("işaretli", "flagged"), "c_held": ("gizlendi", "held"),
    "reply_text": ("Cevap (değiştirebilirsin)", "Reply (you can change it)"), "send_reply": ("Cevabı gönder", "Send reply"),
    "dismiss": ("Geç", "Dismiss"), "no_comments": ("Yeni yorum yok.", "No new comments."), "sent": ("Cevap gönderiliyor.", "Sending the reply."),
    # settings
    "box_channel": ("Kanal ayarları", "Channel settings"), "box_common": ("Genel", "General"), "box_tools": ("Araçlar", "Tools"),
    "name": ("Kanal adı", "Channel name"), "topic": ("Kanalın konusu", "Channel topic"), "language": ("Video dili", "Video language"),
    "region": ("Hedef ülke", "Target country"), "per_day": ("Günde video", "Videos per day"), "automatic": ("Otomatik", "Automatic"),
    "approval": ("Videolar yayından önce onayımı beklesin", "Videos wait for my approval before publishing"),
    "voice": ("Ses", "Voice"), "voice_free": ("Ücretsiz", "Free"), "voice_paid": ("ElevenLabs (ücretli)", "ElevenLabs (paid)"),
    "gender": ("Ses tipi", "Voice type"), "male": ("Erkek", "Male"), "female": ("Kadın", "Female"),
    "listen": ("Sesi dinle", "Listen"), "preparing": ("Hazırlanıyor…", "Preparing…"),
    "disconnect": ("Bağlantıyı kes", "Disconnect"), "confirm_disconnect": ("YouTube bağlantısı kesilsin mi?", "Disconnect YouTube?"),
    "delete_channel": ("Kanalı sil", "Delete channel"), "confirm_delete": ("“{name}” silinsin mi? Verileri diskte saklanır.", "Delete “{name}”? Its data is kept on disk."),
    "last_channel": ("Son kanal silinemez.", "The last channel cannot be deleted."), "busy_wait": ("Şu an bir iş sürüyor, bitince tekrar dene.", "A job is running; try again when it is done."),
    "yt_connected": ("YouTube bağlı: {name}", "YouTube connected: {name}"),
    "ui_language": ("Program dili", "App language"), "theme": ("Görünüm", "Theme"), "dark": ("Koyu", "Dark"), "light": ("Açık", "Light"),
    "size": ("Yazı boyutu", "Text size"), "ai": ("Yapay zekâ", "AI service"),
    "gemini_key": ("Gemini anahtarı (ücretsiz)", "Gemini key (free)"), "claude_key": ("Claude anahtarı (isteğe bağlı)", "Claude key (optional)"),
    "pixabay_key": ("Pixabay anahtarı", "Pixabay key"), "eleven_key": ("ElevenLabs anahtarı (isteğe bağlı)", "ElevenLabs key (optional)"),
    "github_token": ("GitHub anahtarı (hata bildirimi)", "GitHub token (bug reports)"), "get_key": ("Anahtar al", "Get key"),
    "autostart": ("Windows açılınca başlasın", "Start with Windows"), "to_tray": ("Kapatınca saat yanında çalışmaya devam etsin", "Keep running in the tray when closed"),
    "drive_backup": ("Google Drive'a yedekle", "Back up to Google Drive"), "saved": ("Kaydedildi.", "Saved."),
    "secret_file": ("Google giriş dosyası", "Google sign-in file"), "secret_ok": ("seçildi", "chosen"), "choose": ("Seç", "Choose"),
    "bad_secret": ("Bu dosya Google giriş dosyası değil.", "That is not a Google sign-in file."),
    "logs": ("Kayıtlar", "Log"), "report_bug": ("Hata bildir", "Report a bug"), "check_update": ("Güncelleme ara", "Check for updates"),
    "release_notes": ("Sürüm notları", "Release notes"), "backup_now": ("Şimdi yedekle", "Back up now"),
    "drive_connect": ("Drive'ı bağla", "Connect Drive"), "drive_open": ("Drive'ı aç", "Open Drive"),
    "drive_on": ("Drive bağlı {name}", "Drive connected {name}"), "drive_off": ("Drive bağlı değil", "Drive not connected"),
    "version": ("Sürüm {v}", "Version {v}"),
    # tools
    "bug_hint": ("Ne oldu? Kısaca yaz. Anahtarların gönderilmez.", "What happened? Write briefly. Your keys are never sent."),
    "bug_logs": ("Son kayıtları da ekle", "Attach the recent log"), "send": ("Gönder", "Send"), "bug_sent": ("Gönderildi, teşekkürler.", "Sent, thank you."),
    "up_to_date": ("Program güncel.", "The app is up to date."), "update_ready": ("Güncelleme var", "Update available"),
    "update_tray": ("Yeni sürüm hazır: {v}. Pencereyi açıp Güncelle'ye bas.", "New version ready: {v}. Open the window and press Update."),
    "update_ask": ("Yeni sürüm: {v}\n\n{notes}\n\nŞimdi kurulsun mu? Program kapanıp açılacak.", "New version: {v}\n\n{notes}\n\nInstall now? The app will restart."),
    "downloading": ("Güncelleme indiriliyor…", "Downloading the update…"), "whats_new": ("Yenilikler", "What's new"),
    "quit_busy": ("Bir iş sürüyor. Yine de kapatılsın mı?", "A job is running. Quit anyway?"),
    # setup
    "setup_title": ("Hoş geldin! Birkaç adımda başlayalım.", "Welcome! A few steps and you are ready."),
    "setup_1": ("1. Kanalını tanımla", "1. Describe your channel"), "setup_2": ("2. Ücretsiz anahtarlarını yapıştır", "2. Paste your free keys"),
    "setup_3": ("3. Google giriş dosyasını seç, kaydet, sonra YouTube'u bağla", "3. Choose the Google sign-in file, save, then connect YouTube"),
    "setup_save": ("Kaydet ve başla", "Save and start"), "setup_skip": ("Şimdilik geç", "Skip for now"),
    # tray
    "tray_open": ("SG Studio'yu aç", "Open SG Studio"), "tray_quit": ("Çıkış", "Quit"),
    "tray_hint": ("SG Studio burada çalışmaya devam ediyor.", "SG Studio keeps running here."),
}

_lang = "tr"


def set_language(code: str) -> None:
    global _lang
    _lang = code if code in LANGS else "tr"


def tx(key: str, **kw) -> str:
    text = T[key][0 if _lang == "tr" else 1]
    return text.format(**kw) if kw else text


def num(v, digits: int = 0) -> str:
    """1552 -> '1.552' (Turkish) / '1,552' (English). Unknown is never shown as 0."""
    if v is None:
        return tx("not_yet")
    s = f"{v:,.{digits}f}"
    return s.translate(str.maketrans(",.", ".,")) if _lang == "tr" else s


def pct(v, sign: bool = False, digits: int = 1) -> str:
    if v is None:
        return tx("not_yet")
    s = num(abs(v), 0 if float(v).is_integer() else digits)
    mark = ("-" if v < 0 else "+" if sign and v > 0 else "")
    return f"{mark}%{s}" if _lang == "tr" else f"{mark}{s}%"


def when(ts: float | None, now: float | None = None) -> str:
    """'bugün 18:00', 'yarın 09:00', '21.12 15:00'."""
    if not ts:
        return tx("not_yet")
    t = dt.datetime.fromtimestamp(ts)
    today = (dt.datetime.fromtimestamp(now) if now else dt.datetime.now()).date()
    days = (t.date() - today).days
    day = tx("today") if days == 0 else tx("tomorrow") if days == 1 else f"{t:%d.%m}"
    return f"{day} {t:%H:%M}"


def job(name: str) -> str:
    """'produce' / 'produce:3' -> words."""
    key = "job_" + name.partition(":")[0]
    return tx(key) if key in T else name
