"""Menyiapkan gambar stiker (numpy RGBA): emoji digambar dengan Qt (di thread GUI), berkas gambar/GIF dibaca dengan Pillow."""
import numpy as np

MAX_SIDE = 256
MAX_FRAMES = 48


def _crop_alpha(arr):
    a = arr[..., 3]
    ys, xs = np.where(a > 10)
    if len(ys) == 0:
        return arr
    return arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()


def load_file(path):
    """Gambar / GIF animasi / WebP -> (frames[list RGBA uint8], delays[list detik]). Melempar galat bila gagal."""
    from PIL import Image, ImageSequence
    frames, delays = [], []
    with Image.open(path) as im:
        for fr in ImageSequence.Iterator(im):
            d = max(0.04, float(fr.info.get("duration", 100) or 100) / 1000.0)
            f = fr.convert("RGBA")
            f.thumbnail((MAX_SIDE, MAX_SIDE))
            frames.append(np.array(f, dtype=np.uint8))
            delays.append(d)
            if len(frames) >= MAX_FRAMES:
                break
    if not frames:
        raise ValueError("gambar kosong")
    return frames, delays


def render_emoji(text, px=MAX_SIDE):
    """Emoji -> RGBA numpy memakai font emoji sistem (Segoe UI Emoji di Windows). Bila fontnya tidak ada, dibuat lencana teks."""
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtGui import QColor, QFont, QImage, QPainter

    def paint(draw):
        img = QImage(px, px, QImage.Format_ARGB32_Premultiplied)
        img.fill(0)
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        draw(p)
        p.end()
        img = img.convertToFormat(QImage.Format_RGBA8888)
        raw = np.frombuffer(img.constBits(), dtype=np.uint8, count=img.sizeInBytes())
        return raw.reshape(px, img.bytesPerLine() // 4, 4)[:, :px].copy()

    def draw_emoji(p):
        f = QFont("Segoe UI Emoji")
        f.setPixelSize(int(px * 0.78))
        p.setFont(f)
        p.drawText(QRectF(0, 0, px, px), Qt.AlignCenter, text)

    arr = paint(draw_emoji)
    if arr[..., 3].max() < 40:                       # font emoji tidak tersedia: lencana bulat bertulisan
        def draw_badge(p):
            p.setBrush(QColor(255, 196, 0))
            p.setPen(QColor(120, 80, 0))
            p.drawEllipse(QRectF(px * 0.05, px * 0.05, px * 0.9, px * 0.9))
            f = QFont("Arial")
            f.setBold(True)
            f.setPixelSize(int(px * 0.4))
            p.setFont(f)
            p.drawText(QRectF(0, 0, px, px), Qt.AlignCenter, (text.strip() or "?")[:2])
        arr = paint(draw_badge)
    return _crop_alpha(arr)


_cache = {}


def load_spec(spec):
    """'emoji:💡' atau 'file:C:/x.png' -> (frames, delays). Gagal -> lencana '?'."""
    if spec in _cache:
        return _cache[spec]
    try:
        if spec.startswith("file:"):
            res = load_file(spec[5:])
        else:
            res = ([render_emoji(spec.split(":", 1)[1])], [0.1])
    except Exception:
        res = ([render_emoji("?")], [0.1])
    if len(_cache) > 64:
        _cache.clear()
    _cache[spec] = res
    return res


def build_all(cfg):
    """Stiker semua gestur yang aktif: {gestur: (frames, delays)}. Dipanggil di thread GUI."""
    out = {}
    for g, c in cfg["gestures"].items():
        if c.get("on"):
            out[g] = load_spec(c["sticker"])
    return out
