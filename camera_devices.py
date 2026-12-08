"""Daftar nama kamera (opsional, lewat paket pygrabber) dan uji buka kamera."""
import sys


def names():
    """Nama kamera DirectShow berurutan sama dengan nomor kamera OpenCV (CAP_DSHOW). Kosong bila tidak bisa dibaca."""
    if not sys.platform.startswith("win"):
        return []
    try:
        from pygrabber.dshow_graph import FilterGraph
        return [str(n) for n in FilterGraph().get_input_devices()]
    except Exception:
        return []


def probe(index):
    """Coba buka kamera `index` dan baca satu frame. -> (ok, lebar, tinggi, pesan)."""
    try:
        import cv2
    except Exception:
        return False, 0, 0, "Paket kamera belum terpasang."
    be = cv2.CAP_DSHOW if sys.platform.startswith("win") else cv2.CAP_ANY
    cap = None
    try:
        cap = cv2.VideoCapture(int(index), be)
        if not cap.isOpened():
            return False, 0, 0, f"Kamera {index}: tidak ada atau sedang dipakai aplikasi lain."
        ok, frame = cap.read()
        if not ok or frame is None:
            return False, 0, 0, f"Kamera {index}: terbuka tetapi tidak memberi gambar (mungkin kamera virtual/kosong)."
        h, w = frame.shape[:2]
        mean = float(frame.mean())
        note = " Gambar tampak gelap/kosong." if mean < 4 else ""
        return True, w, h, f"Kamera {index}: berfungsi ({w}x{h}).{note}"
    except Exception as e:
        return False, 0, 0, f"Kamera {index}: galat {e}"
    finally:
        try:
            if cap is not None:
                cap.release()
        except Exception:
            pass
