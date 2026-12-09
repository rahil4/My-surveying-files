"""پنجرهٔ اصلی: جستجو، درخت کارفرما/پروژه، جزئیات و عملیات."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core import filesystem as fs
from core import metadata as md
from core.metadata import MetadataError
from core.project import Repository, RepositoryError
from ui.client_dialog import ClientDialog
from ui.project_dialog import ProjectDialog

ROLE_KIND = Qt.ItemDataRole.UserRole
ROLE_CLIENT = Qt.ItemDataRole.UserRole + 1
ROLE_FOLDER = Qt.ItemDataRole.UserRole + 2


class MainWindow(QMainWindow):
    def __init__(self, repo: Repository | None = None, parent=None):
        super().__init__(parent)
        self.repo = repo if repo is not None else Repository()
        self.setWindowTitle("مدیریت پروژه‌های نقشه‌برداری")
        self.resize(1080, 680)
        self.setMinimumSize(820, 520)

        self._build_ui()
        if self.repo.is_ready:
            self.refresh()
        else:
            QTimer.singleShot(0, self._ask_root)

    # ------------------------------------------------------------------ UI

    def _build_ui(self) -> None:
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(14, 12, 14, 10)
        root.setSpacing(10)

        # ---- نوار بالا: جستجو و فیلتر و عملیات
        top = QHBoxLayout()
        top.setSpacing(8)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText(
            "جستجو... (مثلاً «اکبری» یا akbari یا UTM)"
        )
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self.refresh)
        top.addWidget(self.search_edit, 1)

        self.status_combo = QComboBox()
        self.status_combo.addItem("همه وضعیت‌ها", None)
        for value, label in md.STATUS_LABELS_FA.items():
            self.status_combo.addItem(label, value)
        self.status_combo.currentIndexChanged.connect(self.refresh)
        top.addWidget(self.status_combo)

        btn_new_client = QPushButton("کارفرمای جدید")
        btn_new_client.clicked.connect(self.new_client)
        top.addWidget(btn_new_client)

        btn_new_project = QPushButton("پروژهٔ جدید")
        btn_new_project.setObjectName("primary")
        btn_new_project.clicked.connect(self.new_project)
        top.addWidget(btn_new_project)

        btn_edit = QPushButton("ویرایش")
        btn_edit.clicked.connect(self.edit_selected)
        top.addWidget(btn_edit)

        btn_refresh = QPushButton("بازآوری")
        btn_refresh.clicked.connect(self.refresh)
        top.addWidget(btn_refresh)

        root.addLayout(top)

        # ---- بدنه: درخت | جزئیات
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(22)
        self.tree.setRootIsDecorated(True)
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tree.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tree.itemSelectionChanged.connect(self._show_details)
        self.tree.itemDoubleClicked.connect(self._on_double_click)
        splitter.addWidget(self.tree)

        details_host = QWidget()
        details_layout = QVBoxLayout(details_host)
        details_layout.setContentsMargins(0, 0, 0, 0)
        details_layout.setSpacing(8)

        panel = QFrame()
        panel.setObjectName("panel")
        self.details_layout = QVBoxLayout(panel)
        self.details_layout.setContentsMargins(14, 12, 14, 12)
        self.details_layout.setSpacing(7)
        details_layout.addWidget(panel, 1)
        splitter.addWidget(details_host)

        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([620, 380])
        root.addWidget(splitter, 1)

        self.setCentralWidget(central)

        self.statusBar().showMessage("آماده")

    # ----------------------------------------------------------- ریشه

    def _ask_root(self) -> None:
        while not self.repo.is_ready:
            path = QFileDialog.getExistingDirectory(
                self,
                "پوشهٔ ریشهٔ ذخیره‌سازی پروژه‌ها را انتخاب کنید",
                str(Path.home()),
            )
            if not path:
                self.close()
                return
            try:
                self.repo.set_root(path)
            except RepositoryError as e:
                QMessageBox.warning(self, "خطا", str(e))
        self.refresh()

    # ---------------------------------------------------------- بازآوری

    def refresh(self, *_args) -> None:
        if not self.repo.is_ready:
            return
        selected = self._selected_ref()
        query = self.search_edit.text()
        status = self.status_combo.currentData()

        try:
            clients, projects = self.repo.search(query, status)
        except MetadataError as e:
            QMessageBox.warning(self, "خطای متادیتا", str(e))
            return

        by_client: dict[str, list] = {}
        for client_slug, p in projects:
            by_client.setdefault(client_slug, []).append(p)

        self.tree.clear()
        for client in clients:
            plist = by_client.get(client.slug, [])
            item = QTreeWidgetItem([f"{client.name}   ({len(plist)} پروژه)"])
            item.setData(0, ROLE_KIND, "client")
            item.setData(0, ROLE_CLIENT, client.slug)
            if "خراب" in client.name:
                item.setToolTip(0, "فایل متادیتا خوانا نیست")
            self.tree.addTopLevelItem(item)
            for p in plist:
                child = QTreeWidgetItem([f"{p.created} — {p.name}"])
                child.setData(0, ROLE_KIND, "project")
                child.setData(0, ROLE_CLIENT, client.slug)
                child.setData(0, ROLE_FOLDER, p.folder_name)
                child.setToolTip(
                    0, f"وضعیت: {p.status_fa}" + (f"\nCRS: {p.crs}" if p.crs else "")
                )
                item.addChild(child)
            if query or status:
                item.setExpanded(True)

        if selected:
            self._select_item(*selected)
        self.statusBar().showMessage(
            f"ریشه: {self.repo.root}   |   {len(clients)} کارفرما", 8000
        )
        self._show_details()

    # --------------------------------------------------------- انتخاب

    def _selected_ref(self) -> tuple[str, str, str] | None:
        item = self.tree.currentItem()
        if item is None:
            return None
        return (
            item.data(0, ROLE_KIND),
            item.data(0, ROLE_CLIENT) or "",
            item.data(0, ROLE_FOLDER) or "",
        )

    def _select_item(self, kind: str, client: str, folder: str = "") -> None:
        def walk(item: QTreeWidgetItem) -> bool:
            if (
                item.data(0, ROLE_KIND) == kind
                and item.data(0, ROLE_CLIENT) == client
                and (kind != "project" or item.data(0, ROLE_FOLDER) == folder)
            ):
                self.tree.setCurrentItem(item)
                return True
            for i in range(item.childCount()):
                if walk(item.child(i)):
                    return True
            return False

        for i in range(self.tree.topLevelItemCount()):
            if walk(self.tree.topLevelItem(i)):
                return

    # ---------------------------------------------------------- جزئیات

    def _clear_details(self) -> None:
        while self.details_layout.count():
            item = self.details_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

    def _detail_row(self, layout: QVBoxLayout, label: str, value: str) -> None:
        row = QHBoxLayout()
        lbl = QLabel(label)
        lbl.setObjectName("muted")
        lbl.setFixedWidth(86)
        val = QLabel(value if value else "—")
        val.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        val.setWordWrap(True)
        row.addWidget(lbl)
        row.addWidget(val, 1)
        layout.addLayout(row)

    def _show_details(self) -> None:
        self._clear_details()
        ref = self._selected_ref()
        if ref is None or not self.repo.is_ready:
            hint = QLabel("یک کارفرما یا پروژه را انتخاب کنید")
            hint.setObjectName("muted")
            hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.details_layout.addWidget(hint)
            self.details_layout.addStretch(1)
            return

        kind, client_slug, folder = ref
        if kind == "client":
            self._show_client_details(client_slug)
        else:
            self._show_project_details(client_slug, folder)

    def _show_client_details(self, client_slug: str) -> None:
        try:
            client = self.repo.get_client(client_slug)
        except (RepositoryError, MetadataError) as e:
            self._error_row(str(e))
            return

        title = QLabel(client.name)
        title.setObjectName("h1")
        self.details_layout.addWidget(title)
        self._detail_row(self.details_layout, "شناسه:", client.slug)
        self._detail_row(self.details_layout, "تلفن:", client.phone)
        self._detail_row(self.details_layout, "آدرس:", client.address)
        self._detail_row(self.details_layout, "تاریخ ایجاد:", client.created)
        self._detail_row(
            self.details_layout, "پروژه‌ها:", str(client.project_count)
        )

        meta_ok = (client.path / md.CLIENT_META_NAME).exists()
        if not meta_ok:
            warn = QLabel("⚠ فایل متادیتا (_client.json) وجود ندارد")
            warn.setObjectName("muted")
            self.details_layout.addWidget(warn)
            btn_repair = QPushButton("ساخت متادیتا")
            btn_repair.setObjectName("primary")
            btn_repair.clicked.connect(
                lambda: self._repair(kind="client", client=client_slug)
            )
            self.details_layout.addWidget(btn_repair)

        btn_open = QPushButton("باز کردن پوشهٔ کارفرما")
        btn_open.clicked.connect(
            lambda: self._open(client.path)
        )
        self.details_layout.addWidget(btn_open)
        self.details_layout.addStretch(1)

    def _show_project_details(self, client_slug: str, folder: str) -> None:
        try:
            p = self.repo.get_project(client_slug, folder)
        except (RepositoryError, MetadataError) as e:
            self._error_row(str(e))
            btn_repair = QPushButton("ساخت متادیتا از نام پوشه")
            btn_repair.setObjectName("primary")
            btn_repair.clicked.connect(
                lambda: self._repair(kind="project", client=client_slug, folder=folder)
            )
            self.details_layout.addWidget(btn_repair)
            self.details_layout.addStretch(1)
            return

        title = QLabel(p.name)
        title.setObjectName("h1")
        self.details_layout.addWidget(title)
        self._detail_row(self.details_layout, "کارفرما:", p.client)
        self._detail_row(self.details_layout, "پوشه:", p.folder_name)
        self._detail_row(self.details_layout, "تاریخ ایجاد:", p.created)
        self._detail_row(self.details_layout, "سیستم مختصات:", p.crs)
        self._detail_row(self.details_layout, "قرارداد:", p.contract)

        # وضعیت
        status_row = QHBoxLayout()
        status_row.setSpacing(6)
        lbl = QLabel("وضعیت:")
        lbl.setObjectName("muted")
        lbl.setFixedWidth(86)
        self.status_edit = QComboBox()
        for value, label in md.STATUS_LABELS_FA.items():
            self.status_edit.addItem(label, value)
        idx = self.status_edit.findData(p.status)
        if idx >= 0:
            self.status_edit.setCurrentIndex(idx)
        btn_status = QPushButton("ثبت وضعیت")
        btn_status.clicked.connect(
            lambda: self._set_status(client_slug, folder)
        )
        status_row.addWidget(lbl)
        status_row.addWidget(self.status_edit, 1)
        status_row.addWidget(btn_status)
        self.details_layout.addLayout(status_row)

        # دکمه‌های باز کردن پوشه
        open_lbl = QLabel("باز کردن:")
        open_lbl.setObjectName("sectionTitle")
        self.details_layout.addWidget(open_lbl)

        grid = QVBoxLayout()
        grid.setSpacing(6)

        def add_row(buttons: list[tuple[str, Path]]) -> None:
            row = QHBoxLayout()
            row.setSpacing(6)
            for text, path in buttons:
                btn = QPushButton(text)
                btn.clicked.connect(lambda _c=False, pp=path: self._open(pp))
                row.addWidget(btn)
            grid.addLayout(row)

        base = p.path
        add_row([
            ("کار من", base / fs.MY_WORK_DIR),
            ("مدارک کارفرما", base / fs.CLIENT_DOCS_DIR),
        ])
        add_row([
            ("اتوکد", base / fs.MY_WORK_DIR / "cad"),
            ("تصاویر", base / fs.MY_WORK_DIR / "images"),
            ("گزارش‌ها", base / fs.MY_WORK_DIR / "reports"),
        ])
        self.details_layout.addLayout(grid)

        meta_ok = (p.path / md.PROJECT_META_NAME).exists()
        if not meta_ok:
            warn = QLabel("⚠ فایل متادیتا (_project.json) وجود ندارد")
            warn.setObjectName("muted")
            self.details_layout.addWidget(warn)

        self.details_layout.addStretch(1)

    def _error_row(self, message: str) -> None:
        lbl = QLabel(f"⚠ {message}")
        lbl.setObjectName("muted")
        lbl.setWordWrap(True)
        self.details_layout.addWidget(lbl)

    # --------------------------------------------------------- عملیات

    def _open(self, path: Path) -> None:
        try:
            fs.open_in_explorer(path)
        except fs.FilesystemError as e:
            QMessageBox.warning(self, "خطا", str(e))

    def new_client(self) -> None:
        if not self.repo.is_ready:
            self._ask_root()
            return
        dlg = ClientDialog(self.repo, parent=self)
        if dlg.exec():
            self.search_edit.clear()
            self.refresh()
            if dlg.result_slug:
                self._select_item("client", dlg.result_slug)

    def new_project(self) -> None:
        if not self.repo.is_ready:
            self._ask_root()
            return
        if not self.repo.list_clients():
            QMessageBox.information(
                self, "ابتدا کارفرما",
                "هنوز کارفرمایی ثبت نشده است؛ اول یک کارفرما بسازید.",
            )
            return
        preselect = None
        ref = self._selected_ref()
        if ref and ref[0] in ("client", "project"):
            preselect = ref[1]
        dlg = ProjectDialog(self.repo, client_slug=preselect, parent=self)
        if dlg.exec():
            self.search_edit.clear()
            self.status_combo.setCurrentIndex(0)
            self.refresh()
            if dlg.result_folder:
                self._select_item("project", dlg.result_client, dlg.result_folder)

    def edit_selected(self) -> None:
        ref = self._selected_ref()
        if ref is None:
            QMessageBox.information(self, "انتخاب", "اول یک مورد را انتخاب کنید")
            return
        kind, client_slug, folder = ref
        try:
            if kind == "client":
                client = self.repo.get_client(client_slug)
                dlg = ClientDialog(self.repo, client=client, parent=self)
                if dlg.exec():
                    self.refresh()
            else:
                p = self.repo.get_project(client_slug, folder)
                dlg = ProjectDialog(self.repo, project=p, parent=self)
                if dlg.exec():
                    self.refresh()
        except (RepositoryError, MetadataError) as e:
            QMessageBox.warning(self, "خطا", str(e))

    def _set_status(self, client_slug: str, folder: str) -> None:
        status = self.status_edit.currentData()
        try:
            self.repo.set_status(client_slug, folder, status)
        except (RepositoryError, MetadataError) as e:
            QMessageBox.warning(self, "خطا", str(e))
            return
        self.statusBar().showMessage("وضعیت به‌روزرسانی شد", 3000)
        self.refresh()

    def _repair(self, kind: str, client: str, folder: str = "") -> None:
        try:
            if kind == "client":
                self.repo.repair_client_metadata(client)
            else:
                self.repo.repair_project_metadata(client, folder)
        except (RepositoryError, MetadataError) as e:
            QMessageBox.warning(self, "خطا", str(e))
            return
        self.statusBar().showMessage("متادیتا ساخته شد", 3000)
        self.refresh()

    def _on_double_click(self, item: QTreeWidgetItem, _column: int) -> None:
        kind = item.data(0, ROLE_KIND)
        client = item.data(0, ROLE_CLIENT)
        folder = item.data(0, ROLE_FOLDER)
        try:
            if kind == "client":
                self._open(self.repo.root / client)
            elif kind == "project":
                self._open(self.repo.root / client / folder / fs.MY_WORK_DIR)
        except (RepositoryError, AttributeError) as e:
            QMessageBox.warning(self, "خطا", str(e))
