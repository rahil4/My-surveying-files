from core.transliteration import (
    make_unique_slug,
    normalize_for_search,
    slugify,
    transliterate,
)


class TestSlugify:
    def test_akbari(self):
        assert slugify("اکبری") == "akbari"

    def test_keshavarzi_node(self):
        assert slugify("کشاورزی نوده") == "keshavarzi-node"

    def test_arabic_yeh_normalized(self):
        # ي عربی باید مثل ی فارسی ترنسلیت شود
        assert slugify("اكبری") == "akbari"

    def test_single_word(self):
        assert slugify("تهران") == "tehran"

    def test_empty(self):
        assert slugify("") == ""

    def test_digits_persian(self):
        s = slugify("پروژه ۱۲")
        assert s.endswith("-12")
        assert all(c.isalnum() or c == "-" for c in s)

    def test_rezayi(self):
        assert slugify("رضایی") == "rezayi"

    def test_no_leading_trailing_dash(self):
        s = slugify("  اکبری  ")
        assert s == "akbari"


class TestTransliterate:
    def test_basic(self):
        assert transliterate("اکبری") == "akbari"

    def test_empty(self):
        assert transliterate("") == ""


class TestNormalizeForSearch:
    def test_arabic_yeh(self):
        assert normalize_for_search("اكبری") == normalize_for_search("اکبری")

    def test_arabic_kaf(self):
        assert normalize_for_search("كتاب") == normalize_for_search("کتاب")

    def test_zwnj_removed(self):
        assert normalize_for_search("می\u200cروم") == normalize_for_search("میروم")

    def test_latin_lowercased(self):
        assert normalize_for_search("AKBari") == "akbari"

    def test_empty(self):
        assert normalize_for_search("") == ""


class TestUniqueSlug:
    def test_new(self):
        assert make_unique_slug("akbari", set()) == "akbari"

    def test_collision(self):
        assert make_unique_slug("akbari", {"akbari"}) == "akbari-2"

    def test_multiple_collisions(self):
        assert make_unique_slug("akbari", {"akbari", "akbari-2", "akbari-3"}) == "akbari-4"
