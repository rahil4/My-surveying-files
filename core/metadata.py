"""خواندن، نوشتن و اعتبارسنجی فایل‌های متادیتا (JSON).

هر کارفرما یک ``_client.json`` و هر پروژه یک ``_project.json`` دارد.
نوشتن به‌صورت اتمیک انجام می‌شود تا در اثر قطع برق فایل نیمه‌کاره نماند.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

CLIENT_META_NAME = "_client.json"
PROJECT_META_NAME = "_project.json"

STATUSES = ("in-progress", "delivered", "archived")
STATUS_LABELS_FA = {
    "in-progress": "در حال کار",
    "delivered": "تحویل شده",
    "archived": "بایگانی",
}


class MetadataError(Exception):
    """خطای خواندن/نوشتن/اعتبارسنجی متادیتا."""


def read_json(path: Path | str) -> dict[str, Any]:
    """خواندن JSON. در صورت نبودن یا خراب بودن فایل MetadataError می‌دهد."""
    path = Path(path)
    if not path.exists():
        raise MetadataError(f"فایل متادیتا پیدا نشد: {path}")
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as e:
        raise MetadataError(f"امکان خواندن {path} نیست: {e}") from e
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise MetadataError(f"فایل JSON خراب است: {path} ({e})") from e
    if not isinstance(data, dict):
        raise MetadataError(f"ساختار JSON نامعتبر است (انتظار شیء): {path}")
    return data


def write_json(path: Path | str, data: dict[str, Any]) -> None:
    """نوشتن اتمیک JSON با کدگذاری UTF-8 (بدون \\u)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=False)
    fd, tmp = tempfile.mkstemp(
        dir=str(path.parent), prefix=path.name + ".", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text + "\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def validate_client(data: dict[str, Any]) -> list[str]:
    """برگرداندن لیست خطاهای فارسی (لیست خالی = معتبر)."""
    errors: list[str] = []
    for key, label in (("slug", "شناسه (slug)"), ("name", "نام نمایشی")):
        val = data.get(key)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"فیلد «{label}» خالی یا نامعتبر است")
    if "created" in data and data["created"]:
        from .jalali import JalaliError, parse_jalali

        try:
            parse_jalali(str(data["created"]))
        except JalaliError as e:
            errors.append(f"تاریخ ایجاد نامعتبر است: {e}")
    return errors


def validate_project(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for key, label in (
        ("slug", "شناسه (slug)"),
        ("name", "نام نمایشی"),
        ("client", "کارفرما"),
        ("created", "تاریخ ایجاد"),
    ):
        val = data.get(key)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"فیلد «{label}» خالی یا نامعتبر است")
    status = data.get("status")
    if status is not None and status not in STATUSES:
        errors.append(f"وضعیت نامعتبر است: {status!r} (مجاز: {', '.join(STATUSES)})")
    from .jalali import JalaliError, parse_jalali

    created = data.get("created")
    if isinstance(created, str) and created:
        try:
            parse_jalali(created)
        except JalaliError as e:
            errors.append(f"تاریخ ایجاد نامعتبر است: {e}")
    return errors
