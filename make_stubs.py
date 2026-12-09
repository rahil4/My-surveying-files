#!/usr/bin/env python3
"""تحلیل نمادهای ناموجود Qt و ساخت کتابخانه‌های stub برای sandbox.

این اسکریپت فقط برای محیط توسعهٔ بدون GUI است؛ در ویندوز لازم نیست.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
QTDIR = ROOT / ".venv/lib/python3.11/site-packages/PySide6/Qt"

# کتابخانه‌ها/افزونه‌هایی که هنگام راه‌اندازی بارگذاری می‌شوند
LOADERS = [
    QTDIR / "lib/libQt6Core.so.6",
    QTDIR / "lib/libQt6Gui.so.6",
    QTDIR / "lib/libQt6Widgets.so.6",
    QTDIR / "lib/libQt6DBus.so.6",
    QTDIR / "lib/libQt6Network.so.6",
    QTDIR / "lib/libQt6OpenGL.so.6",
    QTDIR / "lib/libQt6XcbQpa.so.6",
    QTDIR / "plugins/platforms/libqoffscreen.so",
    QTDIR / "plugins/platforms/libqminimal.so",
]
SHIBOKEN = sorted((ROOT / ".venv/lib/python3.11/site-packages").glob("shiboken6/*.so*"))
PYSIDE = sorted((ROOT / ".venv/lib/python3.11/site-packages/PySide6").glob("*.so"))


def nm_undefined(path: Path) -> set[str]:
    try:
        out = subprocess.run(
            ["nm", "-D", "--undefined-only", str(path)],
            capture_output=True, text=True, check=False,
        ).stdout
    except FileNotFoundError:
        sys.exit("nm (binutils) پیدا نشد")
    syms = set()
    for line in out.splitlines():
        parts = line.split()
        if not parts:
            continue
        name = parts[-1]
        name = name.split("@")[0]
        if name.startswith("__") and name.endswith("_chk"):
            continue
        syms.add(name)
    return syms


def nm_defined(path: Path) -> set[str]:
    out = subprocess.run(
        ["nm", "-D", "--defined-only", str(path)],
        capture_output=True, text=True, check=False,
    ).stdout
    syms = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 3:
            syms.add(parts[-1].split("@")[0])
    return syms


def main() -> None:
    undef: set[str] = set()
    for f in LOADERS + SHIBOKEN + PYSIDE:
        if f.exists():
            undef |= nm_undefined(f)

    defined: set[str] = set()
    qt_libs = list((QTDIR / "lib").glob("*.so*"))
    plugins = list((QTDIR / "plugins").rglob("*.so*"))
    for f in qt_libs + plugins:
        defined |= nm_defined(f)

    # کتابخانه‌های سیستمی موجود
    system_dirs = [Path("/lib/x86_64-linux-gnu"), Path("/usr/lib/x86_64-linux-gnu"),
                   Path("/usr/lib/x86_64-linux-gnu/libfakeroot"), Path("/lib64"),
                   Path("/usr/lib64"), Path("/usr/lib"), Path("/lib")]
    sys_libs: list[Path] = []
    for d in system_dirs:
        if d.is_dir():
            sys_libs.extend(d.glob("*.so*"))
    for f in sys_libs:
        defined |= nm_defined(f)

    missing = sorted(undef - defined - {"__gmon_start__"})

    buckets: dict[str, list[str]] = {
        "libGL.so.1": [],
        "libEGL.so.1": [],
        "libxkbcommon.so.0": [],
        "libdbus-1.so.3": [],
    }
    other: list[str] = []
    for s in missing:
        if re.match(r"^gl[A-Z]|^glX|^GLX|^gl[A-Z0-9]", s) or s.startswith("gl"):
            buckets["libGL.so.1"].append(s)
        elif s.startswith("egl") or s.startswith("EGL"):
            buckets["libEGL.so.1"].append(s)
        elif s.startswith("xkb"):
            buckets["libxkbcommon.so.0"].append(s)
        elif s.startswith("dbus"):
            buckets["libdbus-1.so.3"].append(s)
        else:
            other.append(s)

    # اصلاح: نمادهای gl واقعی (glXGetProcAddress ...) — دستهٔ «gl» مبهم است؛
    # نمادهایی مثل glob/floor با gl شروع می‌شوند ولی باید در other بمانند
    real_gl = re.compile(r"^gl[A-Z_]|^glX[A-Z]|^glGetString|^glGet|^glEnable|^glDisable")
    fixed_gl, rest = [], []
    for s in buckets["libGL.so.1"]:
        (fixed_gl if real_gl.match(s) else rest).append(s)
    buckets["libGL.so.1"] = fixed_gl
    other.extend(rest)

    print(f"نمادهای ناموجود: {len(missing)}")
    for k, v in buckets.items():
        print(f"  {k}: {len(v)}")
    print(f"  سایر: {len(other)} → {other[:40]}")

    # تولید فایل‌های C
    out_dir = ROOT / ".stubs"
    out_dir.mkdir(exist_ok=True)
    for libname, syms in buckets.items():
        if not syms:
            continue
        c_path = out_dir / (libname + ".c")
        lines = [f"/* stub برای {libname} — فقط محیط توسعهٔ بدون GUI */"]
        for s in sorted(set(syms)):
            # همه به‌صورت تابعِ برمی‌گردانندهٔ صفر (pointer/int NULL)
            lines.append(f'void {s}(void) {{ }}')
        # تابع‌هایی که caller انتظار مقدار برمی‌گرداند باید صفر برگردانند؛
        # با مقدار برگشتیِ خالی (eax=0) هم صفر برمی‌گردد.
        c_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"نوشته شد: {c_path} ({len(set(syms))} نماد)")


if __name__ == "__main__":
    main()
