"""تبدیل و اعتبارسنجی تاریخ شمسی (جلالی).

فرمت استاندارد ذخیره‌سازی: ارقام لاتین، ``YYYY-MM-DD``
نمونه: ۱۸ آذر ۱۴۰۵ ← ``1405-09-18``

الگوریتم تبدیل میلادی ← شمسی بر پایهٔ الگوریتم رایج (jalaali) است و
برای تاریخ‌های معاصر (میلادی ≥ 1600) دقیق است.
"""
from __future__ import annotations

import datetime as _dt
import re

_JALALI_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")

# تعداد روز ماه‌های میلادی تا انتهای هر ماه (سال کبیسه جدا)
_G_DAYS_IN_MONTH = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]


class JalaliError(ValueError):
    """تاریخ شمسی نامعتبر."""


def to_jalali(gy: int, gm: int, gd: int) -> tuple[int, int, int]:
    """تاریخ میلادی ← شمسی. خروجی: (سال، ماه، روز)."""
    if not (1 <= gm <= 12 and 1 <= gd <= 31):
        raise JalaliError(f"تاریخ میلادی نامعتبر: {gy:04d}-{gm:02d}-{gd:02d}")

    if gy > 1600:
        jy = 979
        gy -= 1600
    else:
        jy = 0
        gy -= 621

    gy2 = gy + 1 if gm > 2 else gy
    days = (
        365 * gy
        + (gy2 + 3) // 4
        - (gy2 + 99) // 100
        + (gy2 + 399) // 400
        - 80
        + gd
        + _G_DAYS_IN_MONTH[gm - 1]
    )

    jy += 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461

    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365

    if days < 186:
        jm = 1 + days // 31
        jd = 1 + days % 31
    else:
        jm = 7 + (days - 186) // 30
        jd = 1 + (days - 186) % 30
    return jy, jm, jd


def _to_gregorian_search(jy: int, jm: int, jd: int) -> _dt.date:
    """تاریخ شمسی ← میلادی با جستجوی روزانه (دقیق و ساده).

    از حدود ۲۱ مارسِ سال میلادیِ معادل شروع و حداکثر ~۴۰۰ روز جستجو
    می‌کند؛ برای اعتبارسنجی کافی و قابل اتکاست.
    """
    approx_gy = jy + 621
    # Farvardin 1 حدود 21 مارس است
    d = _dt.date(approx_gy, 3, 20)
    for _ in range(400):
        d += _dt.timedelta(days=1)
        j = to_jalali(d.year, d.month, d.day)
        if j == (jy, jm, jd):
            return d
    d = _dt.date(approx_gy, 3, 20)
    for _ in range(400):
        d -= _dt.timedelta(days=1)
        j = to_jalali(d.year, d.month, d.day)
        if j == (jy, jm, jd):
            return d
    raise JalaliError(f"تاریخ شمسی نامعتبر: {jy:04d}-{jm:02d}-{jd:02d}")


def from_jalali(jy: int, jm: int, jd: int) -> _dt.date:
    """تاریخ شمسی ← میلادی (برای ورودی‌های UI و اعتبارسنجی)."""
    if not _is_valid(jy, jm, jd):
        raise JalaliError(f"تاریخ شمسی نامعتبر: {jy:04d}-{jm:02d}-{jd:02d}")
    return _to_gregorian_search(jy, jm, jd)


def _is_valid(jy: int, jm: int, jd: int) -> bool:
    if not (1 <= jm <= 12 and 1 <= jd <= 31 and 1000 <= jy <= 4000):
        return False
    # بازگشت: شمسی → میلادی → شمسی باید یکسان باشد
    try:
        g = _to_gregorian_search(jy, jm, jd)
    except JalaliError:
        return False
    return to_jalali(g.year, g.month, g.day) == (jy, jm, jd)


def today_jalali() -> tuple[int, int, int]:
    """تاریخ امروز به شمسی."""
    t = _dt.date.today()
    return to_jalali(t.year, t.month, t.day)


def format_jalali(jy: int, jm: int, jd: int) -> str:
    """فرمت استاندارد ``YYYY-MM-DD`` با ارقام لاتین."""
    if not _is_valid(jy, jm, jd):
        raise JalaliError(f"تاریخ شمسی نامعتبر: {jy:04d}-{jm:02d}-{jd:02d}")
    return f"{jy:04d}-{jm:02d}-{jd:02d}"


def today_str() -> str:
    """تاریخ امروز به فرمت استاندارد، مثلاً ``1405-09-18``."""
    return format_jalali(*today_jalali())


def parse_jalali(text: str) -> tuple[int, int, int]:
    """خواندن رشتهٔ ``YYYY-MM-DD`` شمسی. در صورت نامعتبر بودن JalaliError."""
    if not text:
        raise JalaliError("تاریخ خالی است")
    m = _JALALI_RE.match(text.strip())
    if not m:
        raise JalaliError(f"قالب تاریخ باید YYYY-MM-DD باشد: {text!r}")
    jy, jm, jd = (int(x) for x in m.groups())
    if not _is_valid(jy, jm, jd):
        raise JalaliError(f"تاریخ شمسی نامعتبر: {text!r}")
    return jy, jm, jd


def jalali_today_folder_prefix() -> str:
    """پیشوند پوشهٔ پروژه: تاریخ امروز شمسی با ارقام لاتین."""
    return today_str()
