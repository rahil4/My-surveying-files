"""تست دودکشی رابط گرافیکی (بدون نمایش واقعی پنجره)."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication

from core.project import Repository
from ui.main_window import MainWindow
from ui.styles import apply_style


@pytest.fixture(scope="module")
def app():
    app = QApplication.instance() or QApplication([])
    apply_style(app)
    yield app


@pytest.fixture
def repo(tmp_path):
    r = Repository(root=tmp_path)
    r.add_client("اکبری")
    r.add_project("akbari", "کشاورزی نوده", "1405-09-18", crs="UTM 39N")
    return r


def test_main_window_renders(app, repo):
    win = MainWindow(repo=repo)
    win.show()
    app.processEvents()

    # درخت باید کارفرما و پروژه را نشان دهد
    assert win.tree.topLevelItemCount() == 1
    client_item = win.tree.topLevelItem(0)
    assert "اکبری" in client_item.text(0)
    assert client_item.childCount() == 1
    assert "کشاورزی نوده" in client_item.child(0).text(0)

    # انتخاب پروژه → جزئیات
    win.tree.setCurrentItem(client_item.child(0))
    app.processEvents()

    win.close()


def test_search_filter(app, repo):
    win = MainWindow(repo=repo)
    win.show()

    win.search_edit.setText("keshavarzi")
    app.processEvents()
    assert win.tree.topLevelItemCount() == 1
    assert win.tree.topLevelItem(0).childCount() == 1

    win.search_edit.setText("akbari")
    app.processEvents()
    assert win.tree.topLevelItemCount() == 1

    win.search_edit.setText("چیزی-که-وجود-ندارد")
    app.processEvents()
    assert win.tree.topLevelItemCount() == 0

    win.close()
