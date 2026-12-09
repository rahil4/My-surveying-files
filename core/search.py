"""جستجوی فارسی/لاتین در نام‌ها و متادیتا.

قواعد تطبیق برای عبارت کاربر ``q``:

1. نرمال‌سازی فارسی روی هر دو طرف («اكبری» ← «اکبری»)
2. تطبیق زیررشته‌ای با نام نمایشی
3. تطبیق مستقیم با slug لاتین (کاربر «akbari» تایپ کرده)
4. ترنسلیت عبارت فارسی و تطبیق با slug (بدون نیاز به متادیتا)
5. تطبیق با فیلدهای جانبی (CRS، قرارداد، وضعیت و...)
"""
from __future__ import annotations

from .transliteration import normalize_for_search, transliterate


def matches(query: str, *, name: str, slug: str, extra: tuple[str, ...] = ()) -> bool:
    """آیا عبارت جستجو با این رکورد تطبیق دارد؟"""
    q = normalize_for_search(query)
    if not q:
        return True

    # ۱ و ۲: نام نمایشی فارسی
    if q in normalize_for_search(name or ""):
        return True

    # ۳: slug لاتین (کاربر لاتین تایپ کرده)
    raw = query.strip().lower()
    if raw and raw in (slug or "").lower():
        return True

    # ۴: ترنسلیت عبارت فارسی ← slug
    t = transliterate(query).lower()
    if t and t in (slug or "").lower():
        return True

    # ۵: فیلدهای جانبی (وضعیت، CRS و...)
    for field in extra:
        if field and q in normalize_for_search(str(field)):
            return True
    return False
