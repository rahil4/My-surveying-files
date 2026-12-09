"""دیالوگ ثبت/ویرایش پروژه با پیش‌نمایش نام پوشه."""
from __future__ import annotations

from PySide6.QtCore import QRegularExpression, Qt
from PySide6.QtGui import QRegularExpressionValidator
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
)

from core import filesystem as fs
from core.jalali import JalaliError, parse_jalali, today_str
from core.metadata import MetadataError
from core.project import Project, Repository, RepositoryError
from core.transliteration import slugify

_SLUG_RE = QRegularExpression(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_DATE_RE = QRegularExpression(r"^\d{4}-\d{2}-\d{2}$")


class ProjectDialog(QDialog):
    def __init__(
        self,
        repo: Repository,
        client_slug: str | None = None,
        project: Project | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self.repo = repo
        self.project = project
        self.edit_mode = project is not None
        self._slug_touched = False
        self.result_client = ""   # کارفرمای پروژهٔ ساخته‌شده
        self.result_folder = ""   # نام پوشهٔ ساخته‌شده

        self.setWindowTitle("ویرایش پروژه" if self.edit_mode else "پروژهٔ جدید")
        self.setLayoutDirection(Qt.RightToLeft)
        self.setMinimumWidth(470)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignRight)

        # کارفرما
        self.client_combo = QComboBox()
        if self.edit_mode and project:
            self.client_combo.addItem(project.client, project.client)
            self.client_combo.setEnabled(False)
        else:
            for c in repo.list_clients():
                self.client_combo.addItem(f"{c.name} ({c.slug})", c.slug)
            if client_slug:
                idx = self.client_combo.findData(client_slug)
                if idx >= 0:
                    self.client_combo.setCurrentIndex(idx)
        form.addRow("کارفرما:", self.client_combo)

        # عنوان
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("مثلاً: کشاورزی نوده")
        self.title_edit.textChanged.connect(self._on_title_changed)
        form.addRow("عنوان فارسی:", self.title_edit)

        # slug
        self.slug_edit = QLineEdit()
        self.slug_edit.setPlaceholderText("مثلاً: keshavarzi-node")
        self.slug_edit.setValidator(QRegularExpressionValidator(_SLUG_RE, self))
        self.slug_edit.textEdited.connect(self._on_slug_edited)
        form.addRow("نام لاتین:", self.slug_edit)

        # تاریخ شمسی
        self.date_edit = QLineEdit()
        self.date_edit.setPlaceholderText("1405-09-18")
        self.date_edit.setValidator(QRegularExpressionValidator(_DATE_RE, self))
        self.date_edit.textChanged.connect(self._update_preview)
        form.addRow("تاریخ ایجاد (شمسی):", self.date_edit)

        # پیش‌نمایش نام پوشه
        self.preview = QLabel()
        self.preview.setObjectName("muted")
        form.addRow("", self.preview)

        # CRS
        self.crs_edit = QLineEdit()
        self.crs_edit.setPlaceholderText("مثلاً: UTM zone 39N / WGS84")
        form.addRow("سیستم مختصات:", self.crs_edit)

        # قرارداد
        self.contract_edit = QLineEdit()
        self.contract_edit.setPlaceholderText("اختیاری")
        form.addRow("شمارهٔ قرارداد:", self.contract_edit)

        layout.addLayout(form)

        if self.edit_mode and project:
            hint = QLabel(f"پوشه: {project.folder_name}  (تغییر نام پوشه در نسخهٔ بعدی)")
            hint.setObjectName("muted")
            layout.addWidget(hint)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText(
            "ذخیره" if self.edit_mode else "ساخت پروژه"
        )
        buttons.button(QDialogButtonBox.Cancel).setText("انصراف")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        if self.edit_mode and project:
            self.title_edit.setText(project.name)
            self.slug_edit.setText(project.slug)
            self.slug_edit.setReadOnly(True)
            self.date_edit.setText(project.created)
            self.date_edit.setReadOnly(True)
            self.crs_edit.setText(project.crs)
            self.contract_edit.setText(project.contract)
            self._slug_touched = True
            form.removeRow(0)  # حذف ردیف کارفرما (در حالت ویرایش ثابت است)
        else:
            self.date_edit.setText(today_str())
            if not self.client_combo.count():
                QMessageBox.warning(
                    self, "خطا", "هنوز کارفرمایی ثبت نشده است؛ اول کارفرما اضافه کنید"
                )
                self.reject()
                return
        self._update_preview()
        self.title_edit.setFocus()

    # ---------- پیش‌نمایش ----------

    def _on_title_changed(self, text: str) -> None:
        if not self._slug_touched:
            self.slug_edit.setText(slugify(text))
        self._update_preview()

    def _on_slug_edited(self, _text: str) -> None:
        self._slug_touched = True
        self._update_preview()

    def _update_preview(self, *_args) -> None:
        date = self.date_edit.text().strip() or "YYYY-MM-DD"
        slug = self.slug_edit.text().strip() or "slug"
        self.preview.setText(f"نام پوشه: {date}-{slug}")

    # ---------- ثبت ----------

    def accept(self) -> None:
        title = self.title_edit.text().strip()
        slug = self.slug_edit.text().strip()
        date = self.date_edit.text().strip()
        if not title:
            QMessageBox.warning(self, "خطا", "عنوان پروژه خالی است")
            return
        if not self.edit_mode:
            if not slug:
                QMessageBox.warning(self, "خطا", "نام لاتین (slug) خالی است")
                return
            try:
                parse_jalali(date)
            except JalaliError as e:
                QMessageBox.warning(self, "تاریخ نامعتبر", str(e))
                return

        try:
            if self.edit_mode and self.project:
                self.repo.update_project(
                    self.project.client,
                    self.project.folder_name,
                    name=title,
                    crs=self.crs_edit.text(),
                    contract=self.contract_edit.text(),
                )
                self.result_client = self.project.client
                self.result_folder = self.project.folder_name
            else:
                client = self.client_combo.currentData()
                if not client:
                    QMessageBox.warning(self, "خطا", "کارفرما را انتخاب کنید")
                    return
                self.repo.add_project(
                    client,
                    title,
                    date,
                    crs=self.crs_edit.text(),
                    contract=self.contract_edit.text(),
                    slug=slug,
                )
                self.result_client = client
                self.result_folder = fs.project_folder_name(date, slug)
        except (RepositoryError, MetadataError, JalaliError) as e:
            QMessageBox.warning(self, "خطا در ثبت", str(e))
            return
        super().accept()
