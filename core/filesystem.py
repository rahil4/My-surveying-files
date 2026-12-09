"""عملیات فایل‌سیستمی: ساخت پوشه‌ها، باز کردن در اکسپلورر، پویش ساختار."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

# نام‌های ثابت پوشه‌ها (لاتین — ترجمهٔ فارسی در UI)
CLIENT_DIR_PREFIX = ""          # نام پوشهٔ کارفرما = slug آن
PROJECT_DIR_PREFIX_FMT = "{date}-{slug}"  # 1405-09-18-keshavarzi-node
META_CLIENT = "_client.json"
META_PROJECT = "_project.json"

MY_WORK_DIR = "01-my-work"
CLIENT_DOCS_DIR = "02-client-docs"
MY_WORK_SUBDIRS = ("cad", "images", "reports")

# ترجمهٔ فارسی نام‌های ثابت برای نمایش در UI
DIR_LABELS_FA = {
    MY_WORK_DIR: "کار من",
    CLIENT_DOCS_DIR: "مدارک کارفرما",
    "cad": "اتوکد",
    "images": "تصاویر",
    "reports": "گزارش و PDF",
}


class FilesystemError(Exception):
    """خطای فایل‌سیستمی مرتبط با ساخت پروژه."""


def create_client_dir(root: Path, slug: str) -> Path:
    """ساخت پوشهٔ کارفرما (در صورت وجود خطا نمی‌دهد — وجود از قبل OK است)."""
    path = Path(root) / slug
    path.mkdir(parents=True, exist_ok=True)
    return path


def create_project_dir(client_dir: Path, date_str: str, slug: str) -> Path:
    """ساخت کامل درخت پروژه:

    ``<client>/<date>-<slug>/01-my-work/{cad,images,reports}``
    ``<client>/<date>-<slug>/02-client-docs``
    """
    folder_name = f"{date_str}-{slug}"
    project_dir = Path(client_dir) / folder_name
    if project_dir.exists():
        raise FilesystemError(f"پوشهٔ پروژه از قبل وجود دارد: {project_dir}")
    try:
        (project_dir / MY_WORK_DIR).mkdir(parents=True)
        for sub in MY_WORK_SUBDIRS:
            (project_dir / MY_WORK_DIR / sub).mkdir()
        (project_dir / CLIENT_DOCS_DIR).mkdir()
    except OSError as e:
        # پاک‌سازی ناقص در صورت شکست
        import shutil

        shutil.rmtree(project_dir, ignore_errors=True)
        raise FilesystemError(f"خطا در ساخت پوشهٔ پروژه: {e}") from e
    return project_dir


def project_folder_name(date_str: str, slug: str) -> str:
    return f"{date_str}-{slug}"


def open_in_explorer(path: Path | str) -> None:
    """باز کردن پوشه در اکسپلورر سیستم‌عامل."""
    path = Path(path)
    if not path.exists():
        raise FilesystemError(f"پوشه وجود ندارد: {path}")
    if sys.platform == "win32":
        os.startfile(str(path))  # type: ignore[attr-defined]  # noqa: S606
    elif sys.platform == "darwin":
        subprocess.run(["open", str(path)], check=False)
    else:
        subprocess.run(["xdg-open", str(path)], check=False)


def find_client_dirs(root: Path) -> list[Path]:
    """پوشه‌های کارفرما (پوشه‌های عادی، بدون فایل‌های مخفی)."""
    root = Path(root)
    if not root.is_dir():
        return []
    return sorted(
        (p for p in root.iterdir() if p.is_dir() and not p.name.startswith(".")),
        key=lambda p: p.name.lower(),
    )


def find_project_dirs(client_dir: Path) -> list[Path]:
    """پوشه‌های پروژهٔ یک کارفرما — بر اساس پیشوند تاریخ مرتب (نزولی = جدیدتر)."""
    client_dir = Path(client_dir)
    if not client_dir.is_dir():
        return []
    projects = [
        p
        for p in client_dir.iterdir()
        if p.is_dir() and not p.name.startswith(".") and _looks_like_project(p.name)
    ]
    return sorted(projects, key=lambda p: p.name, reverse=True)


def _looks_like_project(name: str) -> bool:
    """نام پروژه: ``1405-09-18-slug`` (پیشوند تاریخ ۸+۲+۲ با خط تیره)."""
    parts = name.split("-", 2)
    if len(parts) < 2:
        return False
    date_part = name[:10]
    if len(date_part) != 10 or date_part[4] != "-" or date_part[7] != "-":
        return False
    return date_part[:4].isdigit() and date_part[5:7].isdigit() and date_part[8:].isdigit()


def missing_client_metadata(root: Path) -> list[Path]:
    """پوشه‌های کارفرما که ``_client.json`` ندارند."""
    return [d for d in find_client_dirs(root) if not (d / META_CLIENT).exists()]


def missing_project_metadata(client_dir: Path) -> list[Path]:
    """پوشه‌های پروژه که ``_project.json`` ندارند."""
    return [d for d in find_project_dirs(client_dir) if not (d / META_PROJECT).exists()]
