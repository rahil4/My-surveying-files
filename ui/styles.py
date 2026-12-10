"""فونت وزیرمتن و استایل (QSS) برنامه."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication

FONT_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"
FONT_FAMILY = "Vazirmatn"

STYLESHEET = """
QMainWindow, QDialog {
    background: #f4f6f8;
    color: #1f2937;
    font-size: 14px;
}
/* Explicit foreground avoids near-white form labels under Windows dark palettes. */
QLabel {
    color: #1f2937;
    background: transparent;
}
QLabel#h1 {
    font-size: 18px;
    font-weight: bold;
    color: #1f2937;
}
QLabel#muted {
    color: #6b7280;
    font-size: 12px;
}
QLabel#sectionTitle {
    font-size: 15px;
    font-weight: bold;
    color: #111827;
}
QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox {
    padding: 6px 9px;
    border: 1px solid #cfd6dd;
    border-radius: 6px;
    background: #ffffff;
    min-height: 22px;
}
QLineEdit:focus, QComboBox:focus {
    border: 1px solid #2563eb;
}
QLineEdit:read-only {
    background: #eef1f4;
    color: #4b5563;
}
QPushButton {
    padding: 7px 15px;
    border-radius: 6px;
    background: #e9edf1;
    border: 1px solid #d3d9df;
    color: #1f2937;
}
QPushButton:hover {
    background: #dde4ea;
}
QPushButton:pressed {
    background: #ccd6de;
}
QPushButton:disabled {
    color: #9ca3af;
    background: #f1f3f5;
}
QPushButton#primary {
    background: #2563eb;
    color: #ffffff;
    border: 1px solid #1d4ed8;
    font-weight: bold;
}
QPushButton#primary:hover {
    background: #1d4ed8;
}
QPushButton#danger {
    background: #fff1f2;
    border: 1px solid #fecdd3;
    color: #be123c;
}
QTreeWidget {
    background: #ffffff;
    border: 1px solid #d3d9df;
    border-radius: 8px;
    outline: 0;
}
QTreeWidget::item {
    padding: 7px 6px;
    border-radius: 4px;
}
QTreeWidget::item:selected {
    background: #dbeafe;
    color: #111827;
}
QTreeWidget::item:hover {
    background: #f0f4f8;
}
QFrame#panel {
    background: #ffffff;
    border: 1px solid #d3d9df;
    border-radius: 8px;
}
QComboBox QAbstractItemView {
    background: #ffffff;
    border: 1px solid #cfd6dd;
    selection-background-color: #dbeafe;
}
QToolTip {
    background: #1f2937;
    color: #ffffff;
    border: none;
    padding: 4px 6px;
}
QStatusBar {
    background: #eef1f4;
    color: #4b5563;
}
QScrollBar:vertical {
    width: 10px;
    background: transparent;
}
QScrollBar::handle:vertical {
    background: #c7ced6;
    border-radius: 5px;
    min-height: 24px;
}
QScrollBar::add-line, QScrollBar::sub-line {
    height: 0;
}
"""


def apply_style(app: QApplication) -> None:
    """تنظیم فونت (وزیرمتن با پشتیبانی از Tahoma) و استایل سراسری."""
    app.setLayoutDirection(Qt.RightToLeft)

    for filename in ("Vazirmatn-Regular.ttf", "Vazirmatn-Bold.ttf"):
        path = FONT_DIR / filename
        if path.exists():
            QFontDatabase.addApplicationFont(str(path))

    families = QFontDatabase.families()
    if FONT_FAMILY in families:
        font = QFont(FONT_FAMILY, 10)
    elif "Tahoma" in families:
        font = QFont("Tahoma", 10)
    else:
        font = QFont()
        font.setPointSize(10)
    font.setStyleStrategy(QFont.PreferAntialias)
    app.setFont(font)
    app.setStyleSheet(STYLESHEET)
