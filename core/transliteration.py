"""تبدیل متن فارسی به لاتین و نرمال‌سازی برای جستجو.

این ماژول دو کار اصلی انجام می‌دهد:

1. ``transliterate`` / ``slugify``: تولید نام لاتین (slug) از نام فارسی
   برای استفاده روی دیسک. در فارسی مصوت‌های کوتاه نوشته نمی‌شوند
   («اکبری» ← ا-ک-ب-ر-ی)؛ بنابراین چند مصوت تقریبی با قواعد هجیای
   درج می‌شوند. خروجی تقریبی است و کاربر هنگام ساخت می‌تواند آن را
   ویرایش کند.
2. ``normalize_for_search``: نرمال‌سازی متن فارسی برای جستجو، طوری که
   «اکبری» با «اكبری» (ی عربی) هم پیدا شود.
"""
from __future__ import annotations

import re
import unicodedata

# --------------------------------------------------------------------------
# نرمال‌سازی برای جستجو
# --------------------------------------------------------------------------

_SEARCH_CHAR_MAP = {
    "\u064a": "\u06cc",  # ي → ی
    "\u0649": "\u06cc",  # ى → ی
    "\u0626": "\u06cc",  # ئ → ی
    "\u0643": "\u06a9",  # ك → ک
    "\u0623": "\u0627",  # أ → ا
    "\u0625": "\u0627",  # إ → ا
    "\u0622": "\u0627",  # آ → ا
    "\u0671": "\u0627",  # ٱ → ا
    "\u0629": "\u0647",  # ة → ه
    "\u0640": "",        # ـ تطويل
}

_DIACRITICS_RE = re.compile(r"[\u064b-\u0652\u0670\u06d6-\u06ed]")
_ZWNJ = "\u200c"


def normalize_for_search(text: str) -> str:
    """نرمال‌سازی متن فارسی برای مقایسهٔ جستجو.

    - یونیکد NFKC (شکل‌های ارائه‌ای عربی ← فارسی)
    - تبدیل حروف عربی به فارسی معادل
    - حذف اعراب و نیم‌فاصله
    - حروف کوچک لاتین و فاصله‌های پیاپی
    """
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text)
    text = "".join(_SEARCH_CHAR_MAP.get(ch, ch) for ch in text)
    text = _DIACRITICS_RE.sub("", text)
    text = text.replace(_ZWNJ, "")
    text = text.lower()
    text = re.sub(r"\s+", " ", text).strip()
    return text


# --------------------------------------------------------------------------
# ترنسلیت فارسی → لاتین
# --------------------------------------------------------------------------

_LETTER_MAP = {
    "ا": "a", "آ": "a", "ب": "b", "پ": "p", "ت": "t", "ث": "s",
    "ج": "j", "چ": "ch", "ح": "h", "خ": "kh", "د": "d", "ذ": "z",
    "ر": "r", "ز": "z", "ژ": "zh", "س": "s", "ش": "sh", "ص": "s",
    "ض": "z", "ط": "t", "ظ": "z", "ع": "a", "غ": "gh", "ف": "f",
    "ق": "q", "ک": "k", "گ": "g", "ل": "l", "م": "m", "ن": "n",
    "ه": "h", "ة": "e", "ی": "y", "ئ": "y", "ء": "", "ؤ": "o",
}

_DIGIT_MAP = {
    "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4",
    "۵": "5", "۶": "6", "۷": "7", "۸": "8", "۹": "9",
    "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4",
    "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
}

_CONSONANTS = set("بتپجچحخدذرزژسشصضطظعغفقکگلمنهہ")
_VOWELS_BEFORE = set("ا آ")  # بعد از این‌ها، و/ی مصوت‌دار نیستند
_VOWEL_CHARS = set("aeiou")

_WORD_SPLIT_RE = re.compile(r"[^\w\u0600-\u06ff]+", re.UNICODE)


def _normalize_persian(text: str) -> str:
    """نرمال‌سازی مختص ترنسلیت (با حفظ آ)."""
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("\u064a", "\u06cc").replace("\u0649", "\u06cc")  # ي/ى → ی
    text = text.replace("\u0643", "\u06a9")  # ك → ک
    text = text.replace("\u0623", "\u0627").replace("\u0625", "\u0627")  # أ/إ → ا
    text = text.replace("\u0671", "\u0627")  # ٱ → ا
    text = text.replace(_ZWNJ, "")
    text = _DIACRITICS_RE.sub("", text)
    return text


def _map_segment(word: str, i: int) -> tuple[str, bool] | None:
    """نگاشت یک حرف به (متن لاتین، آیا هم‌خوان است؟). None = حذف."""
    ch = word[i]
    n = len(word)

    if ch in _DIGIT_MAP:
        return (_DIGIT_MAP[ch], False)
    if ch.isascii() and ch.isalnum():
        low = ch.lower()
        return (low, low not in _VOWEL_CHARS)

    if ch == "و":
        if i == 0:
            return ("v", True)              # ولی → vali
        if word[i - 1] in _VOWELS_BEFORE:
            return ("v", True)              # کشاورزی → ...var...
        return ("o", False)                 # نوده → node ، خوب → khub
    if ch == "ی":
        if i == n - 1:
            return ("i", False)             # اکبری → ...i
        if word[i - 1] in _VOWELS_BEFORE:
            return ("y", True)              # رضایی → ...y...
        if (
            word[i - 1] in _CONSONANTS
            and i + 1 < n
            and word[i + 1] in _CONSONANTS
        ):
            return ("i", False)             # میز → miz
        return ("y", True)
    if ch == "ه":
        if i == n - 1:
            return ("e", False)             # نوده → node ، خانه → khane
        return ("h", True)

    mapped = _LETTER_MAP.get(ch)
    if mapped is None:
        return None
    if mapped == "":
        return None
    return (mapped, mapped[0] not in _VOWEL_CHARS)


def _insert_vowels(segs: list[tuple[str, bool]]) -> list[str]:
    """درج مصوت‌های نانوشته در زنجیرهٔ هم‌خوان‌ها.

    قواعد (تقریبی، بر اساس الگوی هجیای رایج نام‌ها):
    - زنجیرهٔ ابتدای کلمه: مصوت «e» بعد از اولین هم‌خوان
      (تهران → tehran، کشاورزی → kesh...)
      — مگر اولین حرف «v» باشد که «a» می‌گیرد (ورزش → varzesh)
    - زنجیرهٔ میانی که با «v» شروع شود: «a» بعد از v
      (کشاورزی: v,r,z → varz)
    - زنجیرهٔ میانی ۳ تایی یا بیشتر: «a» بعد از دومین هم‌خوان
      (اکبری: k,b,r → kbar)
    - بقیهٔ زنجیره‌ها بدون درج (سازمان: z,m → zm)
    """
    out: list[str] = []
    i = 0
    n = len(segs)
    while i < n:
        if not segs[i][1]:
            out.append(segs[i][0])
            i += 1
            continue
        j = i
        while j + 1 < n and segs[j + 1][1]:
            j += 1
        run_len = j - i + 1
        if run_len >= 2:
            if i == 0:
                vowel = "a" if segs[i][0] == "v" else "e"
                out.append(segs[i][0])
                out.append(vowel)
                out.extend(t for t, _ in segs[i + 1 : j + 1])
            elif segs[i][0] == "v":
                out.append("v")
                out.append("a")
                out.extend(t for t, _ in segs[i + 1 : j + 1])
            elif run_len >= 3:
                out.extend(t for t, _ in segs[i : i + 2])
                out.append("a")
                out.extend(t for t, _ in segs[i + 2 : j + 1])
            else:
                out.extend(t for t, _ in segs[i : j + 1])
        else:
            out.append(segs[i][0])
        i = j + 1
    return out


def _transliterate_word(word: str) -> str:
    segs: list[tuple[str, bool]] = []
    for i in range(len(word)):
        s = _map_segment(word, i)
        if s is not None:
            segs.append(s)
    if not segs:
        return ""
    return "".join(_insert_vowels(segs))


def transliterate(text: str) -> str:
    """تبدیل متن فارسی به رشتهٔ لاتین؛ کلمات با «-» جدا می‌شوند.

    نمونه: «کشاورزی نوده» ← ``keshavarzi-node``
    """
    if not text:
        return ""
    text = _normalize_persian(text)
    parts = [w for w in _WORD_SPLIT_RE.split(text) if w]
    return "-".join(_transliterate_word(w) for w in parts)


def slugify(text: str) -> str:
    """تولید slug لاتین از نام فارسی (خروجی تمیز برای نام پوشه).

    نمونه: «کشاورزی نوده» ← ``keshavarzi-node`` ، «اکبری» ← ``akbari``
    """
    if not text:
        return ""
    latin = transliterate(text).lower()
    latin = re.sub(r"[^a-z0-9]+", "-", latin)
    latin = re.sub(r"-{2,}", "-", latin).strip("-")
    return latin


def make_unique_slug(base: str, existing: set[str]) -> str:
    """افزودن پسوند عددی در صورت تکراری بودن slug."""
    if not base:
        base = "new"
    if base not in existing:
        return base
    i = 2
    while f"{base}-{i}" in existing:
        i += 1
    return f"{base}-{i}"
