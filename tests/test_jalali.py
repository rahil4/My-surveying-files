import datetime as dt

import pytest

from core.jalali import (
    JalaliError,
    format_jalali,
    from_jalali,
    parse_jalali,
    to_jalali,
    today_str,
)


class TestToJalali:
    def test_known_date_1405_09_18(self):
        # 9 دسامبر 2026 = 18 آذر 1405
        assert to_jalali(2026, 12, 9) == (1405, 9, 18)

    def test_norooz_1405(self):
        # 21 مارس 2026 = 1 فروردین 1405
        assert to_jalali(2026, 3, 21) == (1405, 1, 1)

    def test_epochish(self):
        # 1970-01-01 → 1348/10/11
        assert to_jalali(1970, 1, 1) == (1348, 10, 11)


class TestRoundtrip:
    @pytest.mark.parametrize(
        "gy,gm,gd",
        [
            (2026, 12, 9),
            (2026, 3, 21),
            (2026, 3, 20),
            (2024, 2, 29),
            (1970, 1, 1),
            (2000, 6, 15),
        ],
    )
    def test_gregorian_to_jalali_to_gregorian(self, gy, gm, gd):
        jy, jm, jd = to_jalali(gy, gm, gd)
        assert from_jalali(jy, jm, jd) == dt.date(gy, gm, gd)


class TestParseAndFormat:
    def test_parse_valid(self):
        assert parse_jalali("1405-09-18") == (1405, 9, 18)

    def test_format(self):
        assert format_jalali(1405, 9, 18) == "1405-09-18"

    def test_parse_invalid_format(self):
        with pytest.raises(JalaliError):
            parse_jalali("1405/09/18")

    def test_parse_invalid_month(self):
        with pytest.raises(JalaliError):
            parse_jalali("1405-13-01")

    def test_parse_invalid_day(self):
        with pytest.raises(JalaliError):
            parse_jalali("1405-01-32")

    def test_parse_nonexistent_day(self):
        # مهر ۳۰ روزه است (ماه‌های ۷ تا ۱۱) — ۳۱ مهر نامعتبر
        with pytest.raises(JalaliError):
            parse_jalali("1405-07-31")

    def test_esfand_common_year(self):
        # ۱۴۰۵ سال غیرکبیسه است → اسفند ۲۹ روزه
        assert parse_jalali("1405-12-29") == (1405, 12, 29)
        with pytest.raises(JalaliError):
            parse_jalali("1405-12-30")

    def test_shahrivar_31_valid(self):
        # شهریور ۳۱ روزه است
        assert parse_jalali("1405-06-31") == (1405, 6, 31)

    def test_empty(self):
        with pytest.raises(JalaliError):
            parse_jalali("")


class TestToday:
    def test_today_format(self):
        s = today_str()
        assert len(s) == 10
        assert s[4] == "-" and s[7] == "-"
        assert s.replace("-", "").isdigit()
