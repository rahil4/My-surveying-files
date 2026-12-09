"""نقطهٔ شروع برنامهٔ مدیریت پروژه‌های نقشه‌برداری.

اجرا:  python main.py
"""
from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from ui.main_window import MainWindow
from ui.styles import apply_style


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Survey Manager")
    app.setOrganizationName("SurveyManager")
    apply_style(app)

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
