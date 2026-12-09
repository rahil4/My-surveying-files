"""سرویس سطح بالا: کارفرما، پروژه، متادیتا، جستجو — بدون وابستگی به GUI.

ریشهٔ ذخیره‌سازی در فایل تنظیمات کاربر نگهداری می‌شود:
``~/.survey-manager/config.json``
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import filesystem as fs
from . import metadata as md
from .jalali import JalaliError, parse_jalali, today_str
from .search import matches
from .transliteration import make_unique_slug, slugify

CONFIG_DIR = Path.home() / ".survey-manager"
CONFIG_PATH = CONFIG_DIR / "config.json"


class RepositoryError(Exception):
    """خطای منطقی سطح بالا (تکراری، نامعتبر و...)."""


@dataclass
class Client:
    slug: str
    name: str
    path: Path
    phone: str = ""
    address: str = ""
    created: str = ""

    @property
    def project_count(self) -> int:
        return len(fs.find_project_dirs(self.path))


@dataclass
class Project:
    slug: str
    name: str
    client: str
    path: Path
    folder_name: str
    created: str = ""
    crs: str = ""
    contract: str = ""
    status: str = "in-progress"
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def status_fa(self) -> str:
        return md.STATUS_LABELS_FA.get(self.status, self.status)


# --------------------------------------------------------------------------
# تنظیمات (ریشهٔ ذخیره‌سازی)
# --------------------------------------------------------------------------

def load_config() -> dict[str, Any]:
    if CONFIG_PATH.exists():
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except (json.JSONDecodeError, OSError):
            pass
    return {}


def save_config(data: dict[str, Any]) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )


# --------------------------------------------------------------------------
# Repository
# --------------------------------------------------------------------------

class Repository:
    def __init__(self, root: Path | str | None = None):
        if root is None:
            root = load_config().get("root", "")
        self.root = Path(root) if root else None

    # ---------- ریشه ----------

    @property
    def is_ready(self) -> bool:
        return self.root is not None

    def set_root(self, root: Path | str) -> None:
        root = Path(root)
        if not root.is_dir():
            raise RepositoryError(f"پوشهٔ ریشه وجود ندارد: {root}")
        self.root = root
        cfg = load_config()
        cfg["root"] = str(root)
        save_config(cfg)

    def _require_root(self) -> Path:
        if self.root is None:
            raise RepositoryError("ریشهٔ ذخیره‌سازی هنوز تنظیم نشده است")
        return self.root

    # ---------- پیش‌نمایش slug ----------

    def preview_client_slug(self, name: str) -> str:
        return slugify(name)

    def preview_project_folder(self, date_str: str, title: str) -> str:
        return fs.project_folder_name(date_str, slugify(title))

    # ---------- کارفرما ----------

    def _existing_client_slugs(self, exclude: str | None = None) -> set[str]:
        root = self._require_root()
        return {
            p.name
            for p in fs.find_client_dirs(root)
            if p.name != exclude
        }

    def add_client(
        self,
        name: str,
        phone: str = "",
        address: str = "",
        slug: str | None = None,
    ) -> Client:
        root = self._require_root()
        name = (name or "").strip()
        if not name:
            raise RepositoryError("نام کارفرما خالی است")

        base = slugify(slug) if slug else slugify(name)
        if not base:
            raise RepositoryError(
                "برای این نام نمی‌توان نام لاتین ساخت؛ لطفاً slug را دستی وارد کنید"
            )
        existing = self._existing_client_slugs()
        final_slug = base if slug else make_unique_slug(base, existing)
        if final_slug in existing:
            raise RepositoryError(f"کارفرمایی با شناسه «{final_slug}» از قبل وجود دارد")

        client_dir = fs.create_client_dir(root, final_slug)
        data = {
            "slug": final_slug,
            "name": name,
            "phone": phone.strip(),
            "address": address.strip(),
            "created": today_str(),
        }
        errors = md.validate_client(data)
        if errors:
            raise RepositoryError("؛ ".join(errors))
        md.write_json(client_dir / md.CLIENT_META_NAME, data)
        return self.get_client(final_slug)

    def get_client(self, slug: str) -> Client:
        root = self._require_root()
        path = root / slug
        if not path.is_dir():
            raise RepositoryError(f"کارفرما پیدا نشد: {slug}")
        data: dict[str, Any] = {}
        meta = path / md.CLIENT_META_NAME
        if meta.exists():
            data = md.read_json(meta)
        return Client(
            slug=slug,
            name=str(data.get("name", slug)),
            path=path,
            phone=str(data.get("phone", "")),
            address=str(data.get("address", "")),
            created=str(data.get("created", "")),
        )

    def list_clients(self) -> list[Client]:
        root = self._require_root()
        out: list[Client] = []
        for d in fs.find_client_dirs(root):
            try:
                out.append(self.get_client(d.name))
            except md.MetadataError:
                # متادیتای خراب — با slug نمایش بده تا کاربر بتواند تعمیر کند
                out.append(
                    Client(slug=d.name, name=f"{d.name} (متادیتا خراب)", path=d)
                )
        return out

    def update_client(self, slug: str, **fields: str) -> Client:
        path = self._require_root() / slug
        if not path.is_dir():
            raise RepositoryError(f"کارفرما پیدا نشد: {slug}")
        meta = path / md.CLIENT_META_NAME
        data: dict[str, Any] = {}
        if meta.exists():
            data = md.read_json(meta)
        data["slug"] = slug
        data.setdefault("created", today_str())
        for key in ("name", "phone", "address"):
            if key in fields:
                data[key] = fields[key].strip()
        errors = md.validate_client(data)
        if errors:
            raise RepositoryError("؛ ".join(errors))
        md.write_json(meta, data)
        return self.get_client(slug)

    # ---------- پروژه ----------

    def _existing_project_folders(self, client_slug: str) -> set[str]:
        client_dir = self._require_root() / client_slug
        return {p.name for p in fs.find_project_dirs(client_dir)}

    def add_project(
        self,
        client_slug: str,
        title: str,
        created: str,
        crs: str = "",
        contract: str = "",
        slug: str | None = None,
    ) -> Project:
        root = self._require_root()
        client_dir = root / client_slug
        if not client_dir.is_dir():
            raise RepositoryError(f"کارفرما پیدا نشد: {client_slug}")
        title = (title or "").strip()
        if not title:
            raise RepositoryError("عنوان پروژه خالی است")
        try:
            created = parse_jalali(created)
        except JalaliError as e:
            raise RepositoryError(str(e)) from e
        created_str = f"{created[0]:04d}-{created[1]:02d}-{created[2]:02d}"

        base = slugify(slug) if slug else slugify(title)
        if not base:
            raise RepositoryError(
                "برای این عنوان نمی‌توان نام لاتین ساخت؛ لطفاً slug را دستی وارد کنید"
            )
        existing = self._existing_project_folders(client_slug)

        # slug یکتا در سطح کارفرما + نام پوشه یکتا (تاریخ + slug)
        if not slug:
            unique = make_unique_slug(base, existing)
            # اگر slug تکراری نبود ولی نام پوشه با پروژهٔ دیگری در تاریخ دیگر یکی شد
            folder = fs.project_folder_name(created_str, unique)
            i = 2
            while folder in existing:
                unique = f"{base}-{i}"
                folder = fs.project_folder_name(created_str, unique)
                i += 1
            final_slug = unique
        else:
            final_slug = base
            folder = fs.project_folder_name(created_str, final_slug)
            if folder in existing:
                raise RepositoryError(
                    f"پروژه‌ای با نام پوشه «{folder}» از قبل وجود دارد"
                )

        project_dir = fs.create_project_dir(client_dir, created_str, final_slug)
        data: dict[str, Any] = {
            "slug": final_slug,
            "name": title,
            "client": client_slug,
            "created": created_str,
            "crs": crs.strip(),
            "contract": contract.strip(),
            "status": "in-progress",
        }
        errors = md.validate_project(data)
        if errors:
            raise RepositoryError("؛ ".join(errors))
        md.write_json(project_dir / md.PROJECT_META_NAME, data)
        return self.get_project(client_slug, project_dir.name)

    def list_projects(self, client_slug: str) -> list[Project]:
        client_dir = self._require_root() / client_slug
        out: list[Project] = []
        for d in fs.find_project_dirs(client_dir):
            try:
                out.append(self.get_project(client_slug, d.name))
            except md.MetadataError:
                out.append(
                    Project(
                        slug=d.name,
                        name=f"{d.name} (متادیتا خراب)",
                        client=client_slug,
                        path=d,
                        folder_name=d.name,
                    )
                )
        return out

    def get_project(self, client_slug: str, folder_name: str) -> Project:
        path = self._require_root() / client_slug / folder_name
        if not path.is_dir():
            raise RepositoryError(f"پروژه پیدا نشد: {client_slug}/{folder_name}")
        meta = path / md.PROJECT_META_NAME
        if not meta.exists():
            raise md.MetadataError(f"فایل متادیتا پیدا نشد: {meta}")
        data = md.read_json(meta)
        errors = md.validate_project(data)
        if errors:
            raise md.MetadataError(
                f"متادیتای نامعتبر در {meta}: " + "؛ ".join(errors)
            )
        return Project(
            slug=str(data["slug"]),
            name=str(data["name"]),
            client=str(data["client"]),
            path=path,
            folder_name=folder_name,
            created=str(data.get("created", "")),
            crs=str(data.get("crs", "")),
            contract=str(data.get("contract", "")),
            status=str(data.get("status", "in-progress")),
        )

    def update_project(self, client_slug: str, folder_name: str, **fields: str) -> Project:
        path = self._require_root() / client_slug / folder_name
        meta = path / md.PROJECT_META_NAME
        if not meta.exists():
            raise md.MetadataError(f"فایل متادیتا پیدا نشد: {meta}")
        data = md.read_json(meta)
        for key in ("name", "crs", "contract", "status", "created"):
            if key in fields:
                data[key] = fields[key].strip()
        if "status" in data and data["status"] not in md.STATUSES:
            raise RepositoryError(f"وضعیت نامعتبر: {data['status']!r}")
        if "created" in data:
            try:
                parse_jalali(data["created"])
            except JalaliError as e:
                raise RepositoryError(str(e)) from e
        errors = md.validate_project(data)
        if errors:
            raise RepositoryError("؛ ".join(errors))
        md.write_json(meta, data)
        return self.get_project(client_slug, folder_name)

    def set_status(self, client_slug: str, folder_name: str, status: str) -> Project:
        if status not in md.STATUSES:
            raise RepositoryError(f"وضعیت نامعتبر: {status!r}")
        return self.update_project(client_slug, folder_name, status=status)

    # ---------- جستجو ----------

    def search(
        self, query: str, status: str | None = None
    ) -> tuple[list[Client], list[tuple[str, Project]]]:
        """جستجو بین کارفرمایان و پروژه‌ها.

        خروجی: (کارفرمایان منطبق، [(client_slug, پروژه)])
        """
        clients_out: list[Client] = []
        projects_out: list[tuple[str, Project]] = []
        if not self.is_ready:
            return clients_out, projects_out

        for client in self.list_clients():
            plist = self.list_projects(client.slug)
            if status:
                plist = [p for p in plist if p.status == status]

            if not query:
                # جستجوی خالی: فقط کارفرمایانی که پروژهٔ منطبق فیلتر دارند
                if status and not plist:
                    continue
                clients_out.append(client)
                projects_out.extend((client.slug, p) for p in plist)
                continue

            client_ok = matches(
                query, name=client.name, slug=client.slug,
                extra=(client.phone, client.created),
            )
            matching = [
                p
                for p in plist
                if matches(
                    query, name=p.name, slug=p.slug,
                    extra=(p.crs, p.contract, p.status, p.created, p.status_fa),
                )
            ]
            if client_ok:
                # کارفرما منطبق است → همهٔ پروژه‌های (با فیلتر وضعیت) نمایش داده شود
                clients_out.append(client)
                projects_out.extend((client.slug, p) for p in plist)
            elif matching:
                # فقط پروژه‌ها منطبق‌اند → نمایش کارفرما به‌عنوان زمینه
                clients_out.append(client)
                projects_out.extend((client.slug, p) for p in matching)
        return clients_out, projects_out

    # ---------- تعمیر ----------

    def repair_client_metadata(self, slug: str) -> Client:
        """ساخت متادیتا برای پوشه‌ای که ``_client.json`` ندارد."""
        path = self._require_root() / slug
        if not path.is_dir():
            raise RepositoryError(f"پوشه پیدا نشد: {slug}")
        meta = path / md.CLIENT_META_NAME
        if meta.exists():
            return self.get_client(slug)
        data = {"slug": slug, "name": slug, "phone": "", "address": "",
                "created": today_str()}
        md.write_json(meta, data)
        return self.get_client(slug)

    def repair_project_metadata(self, client_slug: str, folder_name: str) -> Project:
        """ساخت متادیتا برای پوشهٔ پروژهٔ فاقد ``_project.json``."""
        path = self._require_root() / client_slug / folder_name
        if not path.is_dir():
            raise RepositoryError(f"پوشه پیدا نشد: {folder_name}")
        meta = path / md.PROJECT_META_NAME
        if meta.exists():
            return self.get_project(client_slug, folder_name)
        # تلاش برای بازیابی از نام پوشه: 1405-09-18-slug
        created = today_str()
        slug = folder_name
        if fs._looks_like_project(folder_name):
            candidate = folder_name[:10]
            try:
                parse_jalali(candidate)
                created = candidate
            except JalaliError:
                pass
            if len(folder_name) > 11:
                slug = folder_name[11:]
        data = {
            "slug": slug,
            "name": slug,
            "client": client_slug,
            "created": created,
            "crs": "",
            "contract": "",
            "status": "in-progress",
        }
        md.write_json(meta, data)
        return self.get_project(client_slug, folder_name)
