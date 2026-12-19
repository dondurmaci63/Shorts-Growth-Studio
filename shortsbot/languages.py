"""Content languages a channel can publish in (voice, subtitles font, trend search)."""

# font: a font that ships with MoneyPrinterTurbo (resource/fonts) and covers the script.
CONTENT_LANGUAGES: dict[str, dict] = {
    "en": {"name": "English", "mpt": "en-US", "region": "US", "font": "BeVietnamPro-Bold.ttf",
           "voices": ["en-US-AndrewNeural-Male", "en-US-ChristopherNeural-Male", "en-US-GuyNeural-Male",
                      "en-US-BrianNeural-Male", "en-US-JennyNeural-Female", "en-US-AriaNeural-Female",
                      "en-US-EmmaNeural-Female", "en-GB-RyanNeural-Male", "en-GB-SoniaNeural-Female"]},
    "tr": {"name": "Türkçe", "mpt": "tr-TR", "region": "TR", "font": "BeVietnamPro-Bold.ttf",
           "voices": ["tr-TR-AhmetNeural-Male", "tr-TR-EmelNeural-Female"]},
    "es": {"name": "Español", "mpt": "es-ES", "region": "ES", "font": "BeVietnamPro-Bold.ttf",
           "voices": ["es-ES-AlvaroNeural-Male", "es-ES-ElviraNeural-Female",
                      "es-MX-JorgeNeural-Male", "es-MX-DaliaNeural-Female"]},
    "de": {"name": "Deutsch", "mpt": "de-DE", "region": "DE", "font": "BeVietnamPro-Bold.ttf",
           "voices": ["de-DE-ConradNeural-Male", "de-DE-KatjaNeural-Female", "de-DE-KillianNeural-Male"]},
    "fr": {"name": "Français", "mpt": "fr-FR", "region": "FR", "font": "BeVietnamPro-Bold.ttf",
           "voices": ["fr-FR-HenriNeural-Male", "fr-FR-DeniseNeural-Female", "fr-FR-EloiseNeural-Female"]},
    "pt": {"name": "Português", "mpt": "pt-BR", "region": "BR", "font": "BeVietnamPro-Bold.ttf",
           "voices": ["pt-BR-AntonioNeural-Male", "pt-BR-FranciscaNeural-Female"]},
    "it": {"name": "Italiano", "mpt": "it-IT", "region": "IT", "font": "BeVietnamPro-Bold.ttf",
           "voices": ["it-IT-DiegoNeural-Male", "it-IT-ElsaNeural-Female", "it-IT-IsabellaNeural-Female"]},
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


def default_voice(code: str) -> str:
    return lang(code)["voices"][0]
