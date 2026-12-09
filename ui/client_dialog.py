"""دیالوگ ثبت/ویرایش کارفرما با پیش‌نمایش زندهٔ نام لاتین."""
from __future__ import annotations

from PySide6.QtCore import QRegularExpression, Qt
from PySide6.QtGui import QRegularExpressionValidator
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
)

from core.metadata import MetadataError
from core.project import Client, Repository, RepositoryError
from core.transliteration import slugify

_SLUG_RE = QRegularExpression(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class ClientDialog(QDialog):
    def __init__(
        self,
        repo: Repository,
        client: Client | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self.repo = repo
        self.client = client
        self.edit_mode = client is not None
        self._slug_touched = False
        self.result_slug = ""  # slug پس از ثبت موفق

        self.setWindowTitle("ویرایش کارفرما" if self.edit_mode else "کارفرمای جدید")
        self.setLayoutDirection(Qt.RightToLeft)
        self.setMinimumWidth(430)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignRight)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("مثلاً: اکبری")
        self.name_edit.textChanged.connect(self._on_name_changed)
        form.addRow("نام فارسی:", self.name_edit)

        self.slug_edit = QLineEdit()
        self.slug_edit.setPlaceholderText("مثلاً: akbari")
        self.slug_edit.setValidator(
            QRegularExpressionValidator(_SLUG_RE, self.slug_edit)
        )
        self.slug_edit.textEdited.connect(self._on_slug_edited)
        form.addRow("نام لاتین (پوشه):", self.slug_edit)

        self.preview = QLabel()
        self.preview.setObjectName("muted")
        form.addRow("", self.preview)

        self.phone_edit = QLineEdit()
        self.phone_edit.setPlaceholderText("اختیاری")
        form.addRow("تلفن:", self.phone_edit)

        self.address_edit = QLineEdit()
        self.address_edit.setPlaceholderText("اختیاری")
        form.addRow("آدرس:", self.address_edit)

        if self.edit_mode and client:
            created_lbl = QLabel(client.created or "—")
            created_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
            form.addRow("تاریخ ایجاد:", created_lbl)

        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("تأیید")
        buttons.button(QDialogButtonBox.Cancel).setText("انصراف")
        if self.edit_mode:
            buttons.button(QDialogButtonBox.Ok).setText("ذخیره")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        if self.edit_mode and client:
            self.name_edit.setText(client.name)
            self.slug_edit.setText(client.slug)
            self.slug_edit.setReadOnly(True)
            self.phone_edit.setText(client.phone)
            self.address_edit.setText(client.address)
            self._slug_touched = True
        self._update_preview()
        self.name_edit.setFocus()

    # ---------- پیش‌نمایش slug ----------

    def _on_name_changed(self, text: str) -> None:
        if not self._slug_touched:
            self.slug_edit.setText(slugify(text))
        self._update_preview()

    def _on_slug_edited(self, _text: str) -> None:
        self._slug_touched = True
        self._update_preview()

    def _update_preview(self) -> None:
        slug = self.slug_edit.text().strip()
        if self.edit_mode:
            self.preview.setText(f"پوشه در دیسک: {slug}")
        elif slug:
            self.preview.setText(f"پوشه در دیسک: {slug}/")
        else:
            self.preview.setText("نام لاتین را وارد کنید")

    # ---------- ثبت ----------

    def accept(self) -> None:
        name = self.name_edit.text().strip()
        slug = self.slug_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "خطا", "نام کارفرما خالی است")
            return
        if not slug:
            QMessageBox.warning(self, "خطا", "نام لاتین (slug) خالی است")
            return
        try:
            if self.edit_mode and self.client:
                self.repo.update_client(
                    self.client.slug,
                    name=name,
                    phone=self.phone_edit.text(),
                    address=self.address_edit.text(),
                )
                self.result_slug = self.client.slug
            else:
                created = self.repo.add_client(
                    name,
                    phone=self.phone_edit.text(),
                    address=self.address_edit.text(),
                    slug=slug,
                )
                self.result_slug = created.slug
        except (RepositoryError, MetadataError) as e:
            QMessageBox.warning(self, "خطا در ثبت", str(e))
            return
        super().accept()
