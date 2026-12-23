"""Content languages a channel can publish in (voice, subtitles font, trend search)."""

import re

from . import config
from .i18n import LANGUAGE_NAMES_EN

# font: a font that ships with MoneyPrinterTurbo (resource/fonts) and covers the script.
CONTENT_LANGUAGES: dict[str, dict] = {
    "en": {"name": "English", "mpt": "en-US", "region": "US", "font": "BeVietnamPro-Bold.ttf",
           "voices": ["en-US-AndrewMultilingualNeural-Male", "en-US-AvaMultilingualNeural-Female",
                      "en-US-BrianMultilingualNeural-Male", "en-US-EmmaMultilingualNeural-Female",
                      "en-US-AndrewNeural-Male", "en-US-ChristopherNeural-Male", "en-US-GuyNeural-Male",
                      "en-US-BrianNeural-Male", "en-US-JennyNeural-Female", "en-US-AriaNeural-Female",
                      "en-US-EmmaNeural-Female", "en-GB-RyanNeural-Male", "en-GB-SoniaNeural-Female"]},
    "tr": {"name": "Türkçe", "mpt": "tr-TR", "region": "TR", "font": "BeVietnamPro-Bold.ttf",
           "voices": ["tr-TR-AhmetNeural-Male", "tr-TR-EmelNeural-Female",
                      "en-US-AndrewMultilingualNeural-Male", "en-US-AvaMultilingualNeural-Female"]},
    "es": {"name": "Español", "mpt": "es-ES", "region": "ES", "font": "BeVietnamPro-Bold.ttf",
           "voices": ["es-ES-AlvaroNeural-Male", "es-ES-ElviraNeural-Female",
                      "es-MX-JorgeNeural-Male", "es-MX-DaliaNeural-Female",
                      "en-US-AndrewMultilingualNeural-Male", "en-US-AvaMultilingualNeural-Female"]},
    "de": {"name": "Deutsch", "mpt": "de-DE", "region": "DE", "font": "BeVietnamPro-Bold.ttf",
           "voices": ["de-DE-FlorianMultilingualNeural-Male", "de-DE-SeraphinaMultilingualNeural-Female",
                      "de-DE-ConradNeural-Male", "de-DE-KatjaNeural-Female", "de-DE-KillianNeural-Male"]},
    "fr": {"name": "Français", "mpt": "fr-FR", "region": "FR", "font": "BeVietnamPro-Bold.ttf",
           "voices": ["fr-FR-RemyMultilingualNeural-Male", "fr-FR-VivienneMultilingualNeural-Female",
                      "fr-FR-HenriNeural-Male", "fr-FR-DeniseNeural-Female", "fr-FR-EloiseNeural-Female"]},
    "pt": {"name": "Português", "mpt": "pt-BR", "region": "BR", "font": "BeVietnamPro-Bold.ttf",
           "voices": ["pt-BR-AntonioNeural-Male", "pt-BR-ThalitaMultilingualNeural-Female", "pt-BR-FranciscaNeural-Female"]},
    "it": {"name": "Italiano", "mpt": "it-IT", "region": "IT", "font": "BeVietnamPro-Bold.ttf",
           "voices": ["it-IT-GiuseppeMultilingualNeural-Male", "it-IT-DiegoNeural-Male", "it-IT-ElsaNeural-Female", "it-IT-IsabellaNeural-Female"]},
    "id": {"name": "Bahasa Indonesia", "mpt": "id-ID", "region": "ID", "font": "BeVietnamPro-Bold.ttf",
           "voices": ["id-ID-ArdiNeural-Male", "id-ID-GadisNeural-Female"]},
    "ru": {"name": "Русский", "mpt": "ru-RU", "region": "RU", "font": "MicrosoftYaHeiBold.ttc",
           "voices": ["ru-RU-DmitryNeural-Male", "ru-RU-SvetlanaNeural-Female"]},
    "hi": {"name": "हिन्दी (Hindi)", "mpt": "hi-IN", "region": "IN", "font": "NotoSansDevanagari-Regular.ttf",
           "voices": ["hi-IN-MadhurNeural-Male", "hi-IN-SwaraNeural-Female"]},
    "ja": {"name": "日本語", "mpt": "ja-JP", "region": "JP", "font": "MicrosoftYaHeiBold.ttc",
           "voices": ["ja-JP-KeitaNeural-Male", "ja-JP-NanamiNeural-Female"]},
    "zh": {"name": "中文", "mpt": "zh-CN", "region": "TW", "font": "MicrosoftYaHeiBold.ttc",
           "voices": ["zh-CN-YunxiNeural-Male", "zh-CN-XiaoxiaoNeural-Female", "zh-CN-YunjianNeural-Male"]},
}

REGIONS = ["US", "GB", "CA", "AU", "IN", "TR", "DE", "FR", "ES", "MX", "BR", "IT", "ID", "RU", "JP", "TW", "NL", "PL"]

LENGTHS = {
    "short": (60, 80, "20-30"),
    "medium": (110, 140, "35-50"),
    "long": (160, 200, "55-75"),
}


def lang(code: str) -> dict:
    return CONTENT_LANGUAGES.get(code, CONTENT_LANGUAGES["en"])


def for_ai(ch: dict) -> str:
    """The channel's language as the AI is told to write it."""
    code = ch.get("content_language", "en")
    if code == "en" and (ch.get("region_code") or "US") == "US":
        return "American English (US spelling, units and references)"
    return LANGUAGE_NAMES_EN.get(code, "English")


def audience(ch: dict) -> str:
    """Who watches, with the country the channel is made for."""
    who = str(ch.get("audience") or "").strip() or "a general audience"
    return who + ", mainly in the United States" if (ch.get("region_code") or "US") == "US" else who


# Not re.I: with it "ı" and "İ" would match a plain "i".
_TR_LETTERS = re.compile("[ğĞışŞİ]")
_TR_WORDS = re.compile(r"\b(?:ve|bir|bu|için|ile|çok|nasıl|neden|nedir|hangi\w*|daha|değil|olan|gün|sence|"
                       r"kanal[ıi]?|gerçek\w*|bilgi\w*|tarih\w*|kimya\w*|biyoloji\w*|teknoloji\w*|bilim\w*|dünya\w*|"
                       r"günlük|ücretsiz|video(?:lar\w*|su))\b")


def looks_turkish(text: str) -> bool:
    text = str(text or "")
    return bool(_TR_LETTERS.search(text) or _TR_WORDS.search(text.lower()))


# A short line in each language for the "preview voice" button.
SAMPLES = {
    "en": "Hey! Did you know this? Stay with me, because this one is wild.",
    "tr": "Selam! Bunu biliyor muydun? Benimle kal, çünkü bu çok ilginç.",
    "es": "¡Hola! ¿Sabías esto? Quédate, porque esto es alucinante.",
    "de": "Hey! Wusstest du das? Bleib dran, denn das ist verrückt.",
    "fr": "Salut ! Tu savais ça ? Reste avec moi, parce que c'est fou.",
    "pt": "Oi! Você sabia disso? Fica comigo, porque isso é demais.",
    "it": "Ciao! Lo sapevi? Resta con me, perché è pazzesco.",
    "id": "Hai! Tahukah kamu ini? Tetap di sini, karena ini seru.",
    "ru": "Привет! Ты это знал? Оставайся, потому что это невероятно.",
    "hi": "नमस्ते! क्या आप यह जानते हैं? रुकिए, क्योंकि यह गज़ब है।",
    "ja": "やあ！これ知ってた？最後まで見てね、びっくりするよ。",
    "zh": "嘿！你知道这个吗？别走开，这太酷了。",
}

# Speaking speed for each energy level of the channel's voice.
ENERGY_RATE = {"calm": 1.0, "balanced": 1.08, "lively": 1.15}


def voices_for(code: str, gender: str | None = None) -> list[str]:
    voices = lang(code)["voices"]
    if gender in ("male", "female"):
        picked = [v for v in voices if v.lower().endswith("-" + gender)]
        return picked or voices
    return voices


def channel_voice(ch: dict) -> str:
    """The one voice this channel always uses (so every video sounds like the same host)."""
    code = ch.get("content_language", "en")
    chosen = (ch.get("voice_name") or "").strip()
    if chosen:
        return chosen
    return voices_for(code, ch.get("voice_gender"))[0]


def channel_rate(ch: dict) -> float:
    if ch.get("voice_energy") in ENERGY_RATE:
        return ENERGY_RATE[ch["voice_energy"]]
    return float(ch.get("voice_rate", 1.1) or 1.1)

# The end card line, in the video's language.
SUBSCRIBE = {
    "en": "Subscribe for more!", "tr": "Daha fazlası için abone ol!", "es": "¡Suscríbete para más!",
    "de": "Abonnieren für mehr!", "fr": "Abonne-toi pour la suite !", "pt": "Inscreva-se para mais!",
    "it": "Iscriviti per altri video!", "id": "Subscribe untuk lebih banyak!", "ru": "Подпишись, будет ещё!",
    "hi": "और देखने के लिए सब्सक्राइब करें!", "ja": "チャンネル登録してね！", "zh": "订阅看更多！",
}

# Per target country: audience time zone and video language; upload times are built from BEST_TIMES
# in the audience's own clock (lunch break, after school/work, evening: the busiest Shorts hours).
BEST_TIMES = {1: ["17:00"], 2: ["12:00", "18:00"], 3: ["12:00", "17:00", "20:00"], 4: ["11:00", "14:00", "17:00", "20:00"],
              5: ["09:00", "12:00", "15:00", "18:00", "21:00"], 6: ["08:00", "11:00", "13:30", "16:00", "18:30", "21:00"]}


def upload_times(region: str, count: int, worked: list[int] | None = None) -> list[str]:
    """`count` upload times on this PC's clock: hours that worked on this channel first, then the busy hours of the
    audience's country; always at least 2 hours apart, also over midnight."""
    tz = REGION_PRESETS.get(region, ("", "en"))[0]
    count = max(1, min(6, count))

    def far(x, others):
        a = int(x[:2]) * 60 + int(x[3:])
        gaps = [abs(a - int(o[:2]) * 60 - int(o[3:])) for o in others]
        return all(min(g, 1440 - g) >= 120 for g in gaps)
    out: list[str] = []
    more = [t for n in (count, 6, 5, 4, 3) for t in BEST_TIMES[n]]
    for t in [f"{h:02d}:00" for h in worked or []] + [config.to_local(x, tz) for x in more]:
        if len(out) < count and far(t, out):
            out.append(t)
    return sorted(out)
REGION_PRESETS = {
    "US": ("America/New_York", "en"), "GB": ("Europe/London", "en"), "CA": ("America/Toronto", "en"),
    "AU": ("Australia/Sydney", "en"), "IN": ("Asia/Kolkata", "en"), "TR": ("Europe/Istanbul", "tr"),
    "DE": ("Europe/Berlin", "de"), "FR": ("Europe/Paris", "fr"), "ES": ("Europe/Madrid", "es"),
    "MX": ("America/Mexico_City", "es"), "BR": ("America/Sao_Paulo", "pt"), "IT": ("Europe/Rome", "it"),
    "ID": ("Asia/Jakarta", "id"), "RU": ("Europe/Moscow", "ru"), "JP": ("Asia/Tokyo", "ja"),
    "TW": ("Asia/Taipei", "zh"), "NL": ("Europe/Amsterdam", "en"), "PL": ("Europe/Warsaw", "en"),
}


def best_settings(region: str, gender: str = "male") -> dict:
    """Recommended channel settings for an audience in this country."""
    tz, code = REGION_PRESETS.get(region, ("", "en"))
    return {
        "region_code": region, "timezone": "", "content_language": code,
        "daily_report_time": "23:30",
        "voice_name": "", "voice_gender": gender if gender in ("male", "female") else "male",
        "voice_energy": "lively", "video_length": "medium", "captions": "short",
        "subtitle_position": "center", "font_size": 66, "match_visuals": True, "music": "none",
        "watermark": True, "outro": True, "fact_check": True, "quality_loop": True,
        "research_similar": True, "series": True, "first_comment": True, "profanity_filter": True,
        "contains_synthetic_media": True, "made_for_kids": False, "video_clip_duration": 3,
    }
