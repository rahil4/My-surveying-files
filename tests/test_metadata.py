import pytest

from core.metadata import (
    MetadataError,
    read_json,
    validate_client,
    validate_project,
    write_json,
)


class TestReadWrite:
    def test_roundtrip_unicode(self, tmp_path):
        path = tmp_path / "_client.json"
        data = {"slug": "akbari", "name": "اکبری"}
        write_json(path, data)
        assert read_json(path) == data
        # فارسی باید بدون escape ذخیره شود
        assert "اکبری" in path.read_text(encoding="utf-8")

    def test_missing_file(self, tmp_path):
        with pytest.raises(MetadataError):
            read_json(tmp_path / "nope.json")

    def test_corrupt_json(self, tmp_path):
        path = tmp_path / "_client.json"
        path.write_text("{ broken json", encoding="utf-8")
        with pytest.raises(MetadataError):
            read_json(path)

    def test_non_object(self, tmp_path):
        path = tmp_path / "_client.json"
        path.write_text("[1,2,3]", encoding="utf-8")
        with pytest.raises(MetadataError):
            read_json(path)

    def test_atomic_overwrite(self, tmp_path):
        path = tmp_path / "_project.json"
        write_json(path, {"a": 1})
        write_json(path, {"a": 2})
        assert read_json(path)["a"] == 2
        # فایل موقت باقی نمانده باشد
        leftovers = [p for p in tmp_path.iterdir() if p.suffix == ".tmp"]
        assert leftovers == []


class TestValidate:
    def test_valid_client(self):
        assert validate_client({"slug": "akbari", "name": "اکبری"}) == []

    def test_client_missing_name(self):
        errs = validate_client({"slug": "akbari", "name": "  "})
        assert errs and "نام" in errs[0]

    def test_valid_project(self):
        data = {
            "slug": "keshavarzi-node",
            "name": "کشاورزی نوده",
            "client": "akbari",
            "created": "1405-09-18",
            "status": "in-progress",
        }
        assert validate_project(data) == []

    def test_project_bad_status(self):
        data = {
            "slug": "p", "name": "n", "client": "c",
            "created": "1405-09-18", "status": "???",
        }
        errs = validate_project(data)
        assert any("وضعیت" in e for e in errs)

    def test_project_bad_date(self):
        data = {
            "slug": "p", "name": "n", "client": "c",
            "created": "1405-99-99",
        }
        errs = validate_project(data)
        assert any("تاریخ" in e for e in errs)
