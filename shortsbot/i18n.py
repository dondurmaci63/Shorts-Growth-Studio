"""Texts the engine and reports show (Turkish and English) and number formatting.

The window has its own texts in ui/texts.py. Each row of _TABLE is: key | en | tr
Use \\n inside a cell for a line break.
"""
from __future__ import annotations

# Content languages, by their English name (for the AI).
LANGUAGE_NAMES_EN = {
    "en": "English", "tr": "Turkish", "de": "German", "es": "Spanish", "fr": "French",
    "pt": "Portuguese", "it": "Italian", "ru": "Russian", "ja": "Japanese", "zh": "Chinese",
    "id": "Indonesian", "hi": "Hindi", "pl": "Polish", "ar": "Arabic", "ko": "Korean",
}

_TABLE = r"""
trend_analysis|Trend analysis|Trend analizi
rep_hot_themes|Hot themes|Popüler temalar
rep_top_trends|Top trending Shorts|En çok yükselen Shorts'lar
rep_wins|What worked|İşe yarayanlar
rep_audience|What viewers say|İzleyiciler ne diyor
rep_strategy|Strategy for the next videos|Sonraki videolar için strateji
rep_formula|What works in this category|Bu kategoride işe yarayanlar
rep_title_patterns|Title patterns that work|İşe yarayan başlık kalıpları
rep_topic_ideas|Topic ideas|Konu fikirleri
rep_problems|Problems|Sorunlar
rep_actions|Next steps|Sonraki adımlar
rep_money|Monetization|Para kazanma
rep_last30|Last 30 days: {n} videos, {views} views|Son 30 gün: {n} video, {views} izlenme
subscribers|subscribers|abone
views|views|izlenme
rep_focus|Focus on|Odaklan
rep_avoid|Avoid|Kaçın
rep_hooks|Hook styles|Kanca tarzları
rep_experiment|Next experiment|Sıradaki deneme
st_checking|Checking the video engine…|Video motoru kontrol ediliyor…
st_uploading|Uploading to YouTube…|YouTube'a yükleniyor…
st_trends|Scanning trends…|Trendler taranıyor…
st_trends_done|Trend scan finished.|Trend taraması bitti.
st_stats|Refreshing stats…|İstatistikler yenileniyor…
st_stats_done|Stats are up to date.|İstatistikler güncel.
st_report|Writing the report…|Rapor yazılıyor…
st_report_done|Report ready.|Rapor hazır.
err_no_ai|No AI key yet. Add one in Settings → AI.|Henüz yapay zekâ anahtarı yok. Ayarlar → Yapay zekâ kısmından ekle.
st_planning|Planning the video…|Video planlanıyor…
st_drawing|Drawing the animation|Animasyon çiziliyor
st_qc|Checking the video…|Video kontrol ediliyor…
st_comments|Reading comments…|Yorumlar okunuyor…
err_ai_busy|The AI service is very busy right now (not a problem on your side).|Yapay zekâ servisi şu an çok yoğun (senden kaynaklı bir sorun yok).
error|Error|Hata
err_not_connected|This channel isn't connected to YouTube yet. Open the Channels tab and press "Connect YouTube".|Bu kanal henüz YouTube'a bağlı değil. Kanallar sekmesini aç ve "YouTube'a bağlan"a bas.
st_waiting_review|Waiting for your approval|Onayını bekliyor
st_fact_check|Checking the facts…|Bilgiler doğrulanıyor…
st_rendering|Rendering|Video üretiliyor
st_editing|Editing: captions, effects and sound…|Kurgu: altyazı, efekt ve ses…
st_branding|Adding logo and end card…|Logo ve kapanış kartı ekleniyor…
st_uploaded|Uploaded|Yüklendi
st_trends_found|{n} trending Shorts found, analysing…|{n} trend Shorts bulundu, analiz ediliyor…
err_quota|Today's YouTube quota is used up; it continues after it resets.|Bugünkü YouTube kotası doldu; yenilenince devam edecek.
warn_thumb_verify|Custom thumbnails need a verified channel. Verify your phone number at youtube.com/verify, the app will try again in a week.|Özel thumbnail için kanalın doğrulanmış olması gerekiyor. youtube.com/verify adresinden telefonunu doğrula, uygulama bir hafta sonra tekrar dener.
warn_analytics_off|YouTube Analytics API is turned off in your Google Cloud project, so watch time and Partner Program progress can't be read. Turn it on here (Enable), then wait a few minutes: {url}|Google Cloud projende YouTube Analytics API kapalı, bu yüzden izlenme süresi ve Partner Programı ilerlemesi okunamıyor. Şuradan aç (Enable), birkaç dakika bekle: {url}
err_network|No internet connection or the service did not answer; it will try again later.|İnternet yok ya da servis yanıt vermedi; sonra yeniden denenecek.
st_scheduled|Scheduled on YouTube for {time}|YouTube'da {time} için zamanlandı
hc_other|other reason|başka sebep
al_gone_d|It may have been deleted or removed. Check YouTube Studio.|Silinmiş ya da kaldırılmış olabilir. YouTube Studio'ya bak.
al_rejected_d|Open the video in YouTube Studio to see details and appeal if it's a mistake.|Ayrıntılar için videoyu YouTube Studio'da aç; hata varsa itiraz et.
al_age_d|Fewer people can see it and it earns less. You can appeal in YouTube Studio.|Daha az kişi görebilir ve daha az kazanır. YouTube Studio'dan itiraz edebilirsin.
al_hidden_d|It was public before. If you didn't change it, YouTube may have restricted it.|Daha önce herkese açıktı. Sen değiştirmediysen YouTube kısıtlamış olabilir.
al_gone|Video not found on YouTube: {title}|Video YouTube'da bulunamadı: {title}
al_rejected|Rejected: {title} ({reason})|Reddedildi: {title} ({reason})
al_age|Age-restricted: {title}|Yaş sınırı kondu: {title}
al_blocked|Blocked in {n} countries: {title}|{n} ülkede engellendi: {title}
al_noviews|YouTube is barely showing this channel: {n} videos, {views} views|YouTube bu kanalı neredeyse hiç göstermiyor: {n} video, {views} izlenme
al_noviews_d|Don't delete or re-upload videos. In YouTube Studio check Settings > Channel > Feature eligibility (verify your phone number) and look for warnings. Keep uploading; if nothing changes in 2 weeks, use Help > Send feedback in Studio.|Videoları silme, yeniden yükleme. YouTube Studio'da Ayarlar > Kanal > Özellik uygunluğu bölümünden telefonunu doğrula ve uyarı var mı bak. Yüklemeye devam et; 2 haftada değişmezse Studio'da Yardım > Geri bildirim gönder'i kullan.
al_hidden|No longer public: {title}|Artık herkese açık değil: {title}
pl_desc|Every video of this topic from {name}, in one place.|{name} kanalının bu konudaki tüm videoları tek yerde.
job_produce|making a video|video üretimi
job_trends|trend scan|trend taraması
job_analyze|trend analysis|trend analizi
job_stats|stats refresh|istatistik yenileme
job_report|report|rapor
job_upkeep|Channel check|Kanal kontrolü
job_connect|Connecting|Bağlanma
job_backup|Backup|Yedekleme
job_profile|channel page|kanal sayfası
job_community|community posts|topluluk gönderileri
st_profile|Looking after the channel page…|Kanal sayfası düzenleniyor…
st_profile_done|Channel page is up to date.|Kanal sayfası güncel.
st_community|Preparing community posts…|Topluluk gönderileri hazırlanıyor…
st_community_done|Community is up to date.|Topluluk güncel.
toast_post|A community post is waiting for you.|Bir topluluk gönderisi seni bekliyor.
why_description|Written for your topic and audience.|Konuna ve izleyicine göre yazıldı.
why_keywords|Words people search for on your topic.|Konunu arayanların kullandığı kelimeler.
why_kept|Already set on YouTube, kept.|YouTube'da zaten ayarlı, korundu.
why_country|From the channel's audience country.|Kanalın izleyici ülkesine göre.
why_language|The language of your videos.|Videolarının dili.
why_trailer|Your most watched video.|En çok izlenen videon.
tag_tech|How technology works|Teknoloji nasıl çalışır
tag_biology|The science of life|Hayatın bilimi
tag_chemistry|Chemistry made simple|Kimya artık çok kolay
tag_history|Stories from the past|Geçmişten hikayeler
tag_space|Journeys across the universe|Evrende bir yolculuk
tag_psychology|Why we do what we do|Neden böyle davranırız
tag_geography|The world is stranger than you think|Dünya sandığından ilginç
tag_ocean|Secrets of the deep|Derinlerin sırları
tag_engineering|How big things are built|Dev yapılar nasıl yapılır
tag_mythology|Gods, heroes and monsters|Tanrılar, kahramanlar, canavarlar
tag_physics|The rules of the universe|Evrenin kuralları
tag_food|The science on your plate|Tabağındaki bilim
tag_language|Where words come from|Kelimeler nereden gelir
tag_math|Numbers made fun|Eğlenceli sayılar
tag_generic|Something new every day|Her gün yeni bir bilgi
err_description|The description can be at most 1000 characters and can't contain < or >.|Açıklama en fazla 1000 karakter olabilir; < ve > kullanılamaz.
err_keywords|Keywords can be at most 500 characters and can't contain < or >.|Anahtar kelimeler en fazla 500 karakter olabilir; < ve > kullanılamaz.
err_country|The country is a two-letter code, such as TR or US.|Ülke iki harfli bir koddur (TR, US gibi).
err_language|The language is a short code, such as tr or en.|Dil kısa bir koddur (tr, en gibi).
err_trailer|Pick the trailer from your uploaded videos.|Tanıtım videosunu yüklediğin videolardan seç.
err_no_backup|Nothing to restore: the app has not changed the channel yet.|Geri alınacak bir şey yok: uygulama kanalı henüz değiştirmedi.
err_old_banner|The old banner couldn't be saved, so it wasn't replaced. Try again later.|Eski kapak resmi kaydedilemediği için değiştirilmedi. Sonra tekrar dene.
err_post_text|Write the post first (at most 500 characters).|Önce gönderiyi yaz (en fazla 500 karakter).
err_post_options|A poll needs 2 to 4 answers of at most 65 characters.|Ankette her biri en fazla 65 karakter olan 2-4 seçenek olmalı.
warn_quota_full|YouTube quota is used up for today; work continues after midnight (Pacific time).|YouTube kotası bugün doldu; iş gece yarısından (Pasifik saati) sonra devam eder.
warn_quota_high|YouTube quota is 80% used today; only uploads continue.|YouTube kotasının %80'i bugün kullanıldı; sadece yüklemeler sürüyor.
hc_copyright|copyright|telif
hc_duplicate|duplicate|kopya
hc_inappropriate|inappropriate content|uygunsuz içerik
hc_legal|legal|hukuki
hc_terms|terms of use|kullanım şartları
hc_trademark|trademark|marka hakkı
hc_suspended|account suspended|hesap askıda
hc_closed|account closed|hesap kapalı
"""

STRINGS = {key: {"en": en, "tr": tr} for key, en, tr in
           (line.replace("\\n", "\n").split("|") for line in _TABLE.strip().splitlines())}

_language = "en"


def set_language(lang: str) -> None:
    global _language
    _language = "tr" if lang == "tr" else "en"


def t(key: str, lang: str | None = None, **kw) -> str:
    row = STRINGS.get(key)
    text = (row.get(lang or _language) or row["en"]) if row else key
    return text.format(**kw) if kw else text


def num(n, lang: str = "en", short: bool = False) -> str:
    """Format a number: 12,345 in English, 12.345 in Turkish; `short` gives 12.3K / 12,3 bin."""
    if n is None or n == "":
        return "–"
    try:
        n = float(n)
    except (TypeError, ValueError):
        return str(n)
    th, dec = (".", ",") if lang == "tr" else (",", ".")
    if short and abs(n) >= 10_000:  # 1.552 stays 1.552: "1,6B" looked like a different number
        big = abs(n) >= 1_000_000
        unit = ((" Mn" if big else " bin") if lang == "tr" else ("M" if big else "K"))
        return f"{n / (1_000_000 if big else 1000):.1f}".rstrip("0").rstrip(".").replace(".", dec) + unit
    if n != int(n):
        return f"{n:,.1f}".replace(",", "\0").replace(".", dec).replace("\0", th)
    return f"{int(n):,}".replace(",", th)


def pct(value, lang: str = "en") -> str:
    """78 -> "%78" in Turkish, "78%" elsewhere."""
    if value is None or value == "":
        return "–"
    v = f"{float(value):.0f}"
    return f"%{v}" if lang == "tr" else f"{v}%"
