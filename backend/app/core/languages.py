"""Languages offered by the voice survey."""
import re

LANGUAGES = (
    ("en-IN", "English", "English"),
    ("hi-IN", "Hindi", "हिन्दी"),
    ("bn-IN", "Bengali", "বাংলা"),
    ("ta-IN", "Tamil", "தமிழ்"),
    ("te-IN", "Telugu", "తెలుగు"),
    ("gu-IN", "Gujarati", "ગુજરાતી"),
    ("kn-IN", "Kannada", "ಕನ್ನಡ"),
    ("ml-IN", "Malayalam", "മലയാളം"),
    ("mr-IN", "Marathi", "मराठी"),
    ("pa-IN", "Punjabi", "ਪੰਜਾਬੀ"),
    ("od-IN", "Odia", "ଓଡ଼ିଆ"),
)

_ALIASES = {"oriya": "od-IN", "हिंदी": "hi-IN", "hinglish": "hinglish"}


def resolve_language(text: str) -> str | None:
    """Resolve an explicit language name or code without guessing from its script."""
    normalized = text.casefold().strip()
    for code, name, native in LANGUAGES:
        if normalized == code.casefold():
            return code
        for alias in (name, native):
            if re.search(r"(?<!\w)" + re.escape(alias.casefold()) + r"(?!\w)", normalized):
                return code
    for alias, code in _ALIASES.items():
        if re.search(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", normalized):
            return code
    return None


def speech_language(language: str) -> str:
    return "hi-IN" if language == "hinglish" else language
