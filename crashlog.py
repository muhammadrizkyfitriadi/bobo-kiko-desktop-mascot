"""Pencatat galat: karena maskot dijalankan dengan pythonw (tanpa jendela konsol), galat biasanya tak terlihat.
Semua galat yang tidak tertangkap ditulis ke error.log di folder aplikasi."""
import datetime
import os
import sys
import traceback

_PATH = None


def install(base_dir):
    global _PATH
    _PATH = os.path.join(base_dir, "error.log")
    sys.excepthook = _hook


def _write(text):
    if not _PATH:
        return
    try:
        with open(_PATH, "a", encoding="utf-8") as f:
            f.write(f"\n=== {datetime.datetime.now():%Y-%m-%d %H:%M:%S} ===\n{text}\n")
    except Exception:
        pass


def _hook(etype, value, tb):
    _write("".join(traceback.format_exception(etype, value, tb)))
    if sys.stderr is not None:
        try:
            sys.__excepthook__(etype, value, tb)
        except Exception:
            pass


def log_current(where=""):
    """Catat galat yang sedang ditangani (di dalam blok except)."""
    _write(f"[{where}]\n" + traceback.format_exc())


def fatal_box(title, text):
    """Kotak pesan Windows agar galat fatal terlihat meski tanpa konsol."""
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, text, title, 0x10)
    except Exception:
        pass
