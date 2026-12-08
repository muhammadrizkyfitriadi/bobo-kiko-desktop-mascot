"""Menerapkan tema ke seluruh aplikasi yang sedang berjalan (Qt): QSS global + setiap jendela yang punya reapply_theme()."""
from PySide6.QtWidgets import QApplication

import theme


def apply_all():
    app = QApplication.instance()
    if app is None:
        return
    try:
        app.setStyleSheet(theme.global_qss())
    except Exception:
        pass
    for w in app.topLevelWidgets():
        fn = getattr(w, "reapply_theme", None)
        try:
            if callable(fn):
                fn()
            w.update()
        except Exception:
            pass            # satu jendela gagal tidak boleh menghentikan yang lain
