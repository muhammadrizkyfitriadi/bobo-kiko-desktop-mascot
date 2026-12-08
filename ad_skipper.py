"""Lewati iklan YouTube dengan menekan tombol "Lewati iklan" / "Skip ads" di jendela browser.

Hanya menekan tombol yang memang disediakan YouTube (sama seperti kamu mengkliknya sendiri).
Iklan yang belum bisa dilewati (tombol belum muncul) tidak bisa dilewati. Spotify tidak didukung.
Butuh paket opsional:  pip install uiautomation   (hanya Windows).
Murni Python; modul uiautomation bisa disuntikkan lewat parameter `auto` agar bisa diuji.
"""
import re
import sys
import threading
import time

IS_WIN = sys.platform.startswith("win")
BUTTON_RX = r"^\s*(?:skip(?:\s*ads?)?|lewati(?:\s*iklan)?|lewatkan(?:\s*iklan)?)\s*$"
_rx = re.compile(BUTTON_RX, re.IGNORECASE)
_lock = threading.Lock()

CLICKED, NOT_FOUND, NO_UIA, ERROR = "clicked", "not_found", "no_uia", "error"


def is_skip_name(name):
    """Apakah nama tombol ini tombol lewati-iklan? (juga menangkap 'Skip 5' ... tidak: hanya nama pasti)"""
    return bool(_rx.match(name or ""))


LAST_ERROR = ""


def _load():
    global LAST_ERROR
    try:
        import uiautomation as auto
        return auto
    except Exception as e:
        LAST_ERROR = f"{type(e).__name__}: {e}"
        return None


def available():
    return IS_WIN and _load() is not None


def _press(btn):
    try:
        btn.GetInvokePattern().Invoke()
        return True
    except Exception:
        pass
    try:
        btn.Click(simulateMove=False)
        return True
    except Exception:
        return False


def _find_button(auto, title_hint):
    """Tombol lewati iklan di jendela mana pun yang judulnya memuat title_hint, atau None. Jenis kontrol tidak dibatasi."""
    for win in auto.GetRootControl().GetChildren():
        if title_hint.lower() not in (win.Name or "").lower():
            continue
        btn = win.Control(RegexName=BUTTON_RX, searchDepth=40)
        if btn.Exists(0, 0):
            return btn
    return None


def skip_ad(auto=None, title_hint="YouTube", retry_delay=1.5):
    """Cari tombol lewati iklan lalu tekan. Mengembalikan status.
    Pencarian diulang sekali: saat pertama dibaca, Chrome baru menyalakan aksesibilitas halaman."""
    auto = auto or _load()
    if auto is None:
        return NO_UIA
    with _lock:
        try:
            with auto.UIAutomationInitializerInThread():
                btn = _find_button(auto, title_hint)
                if btn is None and retry_delay:
                    time.sleep(retry_delay)
                    btn = _find_button(auto, title_hint)
                if btn is None:
                    return NOT_FOUND
                return CLICKED if _press(btn) else ERROR
        except Exception:
            return ERROR


MESSAGES = {
    CLICKED: "Iklan dilewati ⏭",
    NOT_FOUND: "Tidak ada tombol 'Lewati iklan' saat ini (iklan belum bisa dilewati, atau tidak ada iklan).",
    NO_UIA: "Butuh paket tambahan di Windows: pip install uiautomation",
    ERROR: "Gagal menekan tombol lewati iklan. Pastikan tab YouTube terlihat (tidak diminimalkan).",
}


def message(status):
    text = MESSAGES.get(status, MESSAGES[ERROR])
    if status == NO_UIA:
        text += " (dipasang ke Python yang menjalankan maskot, yaitu folder .venv bila memakai run.bat)"
        if LAST_ERROR:
            text += f" [{LAST_ERROR[:120]}]"
    return text
