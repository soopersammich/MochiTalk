"""Language catalog. Codes are ISO 639-1 unless noted."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Language:
    code: str
    name: str
    native: str
    # BCP-47 tag for Google Web Speech and similar STT endpoints.
    google_stt: str
    # ISO 639-1 tag sent to Whisper.
    whisper: str
    # Code for MyMemory and deep-translator.
    translate: str
    espeak: str
    edge: str


LANGUAGES: tuple[Language, ...] = (
    Language("en", "English", "English", "en-US", "en", "en", "en-us", "en-US-JennyNeural"),
    Language("ja", "Japanese", "日本語", "ja-JP", "ja", "ja", "ja", "ja-JP-NanamiNeural"),
    Language("es", "Spanish", "Español", "es-ES", "es", "es", "es", "es-ES-ElviraNeural"),
    Language("fr", "French", "Français", "fr-FR", "fr", "fr", "fr", "fr-FR-DeniseNeural"),
    Language("de", "German", "Deutsch", "de-DE", "de", "de", "de", "de-DE-KatjaNeural"),
    Language("ko", "Korean", "한국어", "ko-KR", "ko", "ko", "ko", "ko-KR-SunHiNeural"),
    Language("zh", "Chinese", "中文", "zh-CN", "zh", "zh-CN", "cmn", "zh-CN-XiaoxiaoNeural"),
    Language("it", "Italian", "Italiano", "it-IT", "it", "it", "it", "it-IT-ElsaNeural"),
    Language("pt", "Portuguese", "Português", "pt-BR", "pt", "pt", "pt", "pt-BR-FranciscaNeural"),
    Language("ru", "Russian", "Русский", "ru-RU", "ru", "ru", "ru", "ru-RU-SvetlanaNeural"),
    Language("ar", "Arabic", "العربية", "ar-SA", "ar", "ar", "ar", "ar-SA-ZariyahNeural"),
    Language("hi", "Hindi", "हिन्दी", "hi-IN", "hi", "hi", "hi", "hi-IN-SwaraNeural"),
    Language("vi", "Vietnamese", "Tiếng Việt", "vi-VN", "vi", "vi", "vi", "vi-VN-HoaiMyNeural"),
    Language("th", "Thai", "ไทย", "th-TH", "th", "th", "th", "th-TH-PremwadeeNeural"),
    Language("id", "Indonesian", "Bahasa", "id-ID", "id", "id", "id", "id-ID-GadisNeural"),
    Language("tr", "Turkish", "Türkçe", "tr-TR", "tr", "tr", "tr", "tr-TR-EmelNeural"),
    Language("pl", "Polish", "Polski", "pl-PL", "pl", "pl", "pl", "pl-PL-ZofiaNeural"),
    Language("nl", "Dutch", "Nederlands", "nl-NL", "nl", "nl", "nl", "nl-NL-ColetteNeural"),
    Language("uk", "Ukrainian", "Українська", "uk-UA", "uk", "uk", "uk", "uk-UA-PolinaNeural"),
    Language("sv", "Swedish", "Svenska", "sv-SE", "sv", "sv", "sv", "sv-SE-SofieNeural"),
)

BY_CODE: dict[str, Language] = {lang.code: lang for lang in LANGUAGES}

_ALIASES = {
    "jp": "ja",
    "cn": "zh",
    "zh-cn": "zh",
    "zh-hans": "zh",
    "zh-tw": "zh",
    "pt-br": "pt",
    "pt-pt": "pt",
    "en-us": "en",
    "en-gb": "en",
    "kr": "ko",
    "ua": "uk",
}


def normalize_code(code: str, default: str = "en") -> str:
    """Return a known language code, or `default` when the value is not recognized."""
    if not code:
        return default
    key = code.strip().lower().replace("_", "-")
    key = _ALIASES.get(key, key)
    if key in BY_CODE:
        return key
    primary = key.split("-")[0]
    primary = _ALIASES.get(primary, primary)
    if primary in BY_CODE:
        return primary
    return default


def language(code: str) -> Language:
    return BY_CODE[normalize_code(code)]


def language_index(code: str) -> int:
    code = normalize_code(code)
    for i, lang in enumerate(LANGUAGES):
        if lang.code == code:
            return i
    return 0
