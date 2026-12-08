"""Tangkap layar untuk fitur "lihat layar" (PySide6).

Gambar hanya dibuat di memori (tidak disimpan ke disk), diperkecil, lalu dikirim sebagai data-URI JPEG
ke API chat HANYA saat pengguna memintanya.
"""
import base64

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QTimer, Qt
from PySide6.QtGui import QImage

MAX_WIDTH = 1280      # cukup untuk membaca teks layar, tetap ringan dikirim
JPEG_QUALITY = 72


def capture_b64(screen, max_width=MAX_WIDTH, quality=JPEG_QUALITY):
    """Screenshot satu layar -> string base64 JPEG."""
    img = screen.grabWindow(0).toImage()
    if img.width() > max_width:
        img = img.scaledToWidth(max_width, Qt.SmoothTransformation)
    img = img.convertToFormat(QImage.Format_RGB32)
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.WriteOnly)
    img.save(buf, "JPG", quality)
    buf.close()
    return base64.b64encode(bytes(ba.data())).decode("ascii")


def grab_async(screen, hide_widgets, callback, delay_ms=180):
    """Sembunyikan (opacity 0) mascot/gelembung/jendela chat sebentar agar tidak ikut terfoto,
    ambil screenshot, kembalikan tampilan, lalu callback(base64 | None)."""
    saved = []
    for w in hide_widgets:
        try:
            saved.append((w, w.windowOpacity()))
            w.setWindowOpacity(0.0)
        except Exception:
            pass

    def work():
        data = None
        try:
            data = capture_b64(screen)
        except Exception:
            data = None
        finally:
            for w, op in saved:
                try:
                    w.setWindowOpacity(op)
                except Exception:
                    pass
        callback(data)

    QTimer.singleShot(delay_ms, work)
