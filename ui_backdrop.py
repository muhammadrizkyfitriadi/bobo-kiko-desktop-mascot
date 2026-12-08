"""Latar & hiasan tiap tema (pola titik/hati, kaca berpendar, garis pindai pixel, bintang gelap).
Bagian `shapes()` murni dan deterministik (bisa dites); bagian Qt menggambarnya ke pixmap yang disimpan agar jendela tidak berat."""
import random

import theme_color_utils as cu


def shapes(style, w, h, accent, paper="#fff6e6"):
    """-> daftar bentuk: (jenis, ...). Jenis: 'dot' x y r hex alpha | 'glyph' x y size teks hex alpha | 'blob' cx cy r hex alpha |
    'scan' spasi alpha | 'pixgrid' langkah ukuran hex alpha | 'glow' cx cy r hex alpha."""
    w, h = max(1, int(w)), max(1, int(h))
    rnd = random.Random(f"{style}-{w // 40}-{h // 40}")
    out = []
    if style == "kawaii":
        soft = cu.mix(accent, "#ffffff", 0.35)
        step = 38
        for r_i, y in enumerate(range(step // 2, h, step)):
            for x in range(step // 2 + (step // 2 if r_i % 2 else 0), w, step):
                out.append(("dot", x, y, 3, soft, 70))
        for _ in range(max(8, (w * h) // 30000)):
            out.append(("glyph", rnd.randint(10, max(11, w - 30)), rnd.randint(18, max(19, h - 10)), rnd.randint(16, 30),
                        rnd.choice(["♥", "✿", "★", "♪", "✦"]), cu.mix(accent, "#ff7aa8", 0.35), 85))
    elif style == "kaca":
        comp = cu.mix(accent, "#8fa8ff", 0.6)
        m = max(w, h)
        out.append(("blob", int(w * 0.15), int(h * 0.18), int(m * 0.42), accent, 120))
        out.append(("blob", int(w * 0.88), int(h * 0.30), int(m * 0.38), comp, 110))
        out.append(("blob", int(w * 0.55), int(h * 0.95), int(m * 0.46), cu.mix(accent, "#ffd6f2", 0.55), 105))
        out.append(("blob", int(w * 0.05), int(h * 0.88), int(m * 0.28), "#ffffff", 150))
    elif style == "pixel":
        ink = cu.darken(paper, 0.45)
        out.append(("pixgrid", 32, 4, ink, 40))
        out.append(("scan", 4, 16))
    elif style == "neon":
        hy = int(h * 0.62)                                   # cakrawala: matahari setengah terbenam + jaring perspektif
        out.append(("sun", int(w * 0.5), hy, int(min(w, h) * 0.30), "#ff2bd6", 150))
        out.append(("glow", int(w * 0.5), hy, int(max(w, h) * 0.55), accent, 40))
        out.append(("line", 0, hy, w, hy, accent, 190, 2))
        for i in range(1, 9):                                # garis mendatar makin rapat ke cakrawala
            y = hy + int((h - hy) * (i / 8.0) ** 2)
            out.append(("line", 0, y, w, y, accent, 70, 1))
        for i in range(-10, 11):                             # garis menyebar dari titik hilang
            out.append(("line", int(w * 0.5 + i * w * 0.02), hy, int(w * 0.5 + i * w * 0.14), h, accent, 55, 1))
        for _ in range(max(12, (w * h) // 9000)):
            out.append(("dot", rnd.randint(0, w), rnd.randint(0, max(1, hy - 4)), rnd.choice([1, 1, 2]), "#ffffff", rnd.randint(40, 140)))
    elif style == "kertas":
        for y in range(70, h, 28):                           # garis buku tulis
            out.append(("line", 0, y, w, y, "#7fb2e0", 130, 1))
        out.append(("line", 64, 0, 64, h, "#e0605a", 150, 2))   # garis margin merah
        for y in range(40, h - 20, max(90, h // 4)):         # lubang binder
            out.append(("hole", 24, y, 8, "#8a8472", 150))
        out.append(("glyph", max(20, w - 60), 36, 22, "✎", "#26385c", 70))
    elif style == "aqua":
        for i, (amp, per, a) in enumerate(((14, 190, 70), (10, 140, 60), (7, 100, 55))):
            out.append(("wave", int(h * (0.80 + i * 0.07)), amp, per, accent if i != 1 else cu.mix(accent, "#00c8c8", 0.5), a))
        for _ in range(max(6, (w * h) // 40000)):
            out.append(("dot", rnd.randint(10, max(11, w - 10)), rnd.randint(int(h * 0.1), max(int(h * 0.1) + 1, int(h * 0.75))), rnd.choice([4, 6, 8]), "#ffffff", 110))
    elif style == "retro":
        for i, c in enumerate(("#d9822b", "#e3b86a", "#8a9a3c", "#b5481a")):   # garis pelangi 70-an di pojok kanan bawah
            off = 22 * i
            out.append(("line", w - 260 + off, h, w + 20, h - 280 + off, c, 170, 12))
        for _ in range(max(4, (w * h) // 90000)):
            out.append(("dot", rnd.randint(20, max(21, w - 20)), rnd.randint(20, max(21, h - 20)), rnd.choice([5, 8]), "#d9822b", 60))
    elif style == "terminal":
        out.append(("scan", 3, 22))
        for _ in range(max(5, (w * h) // 60000)):
            out.append(("glyph", rnd.randint(8, max(9, w - 40)), rnd.randint(20, max(21, h - 8)), rnd.choice([14, 16, 20]),
                        rnd.choice([">_", "01", "$", "#", "{ }"]), "#3dff7a", 38))
    elif style == "hutan":
        for _ in range(max(10, (w * h) // 26000)):
            out.append(("glyph", rnd.randint(10, max(11, w - 30)), rnd.randint(18, max(19, h - 10)), rnd.randint(16, 30),
                        rnd.choice(["❦", "☘", "✿", "❧"]), cu.mix("#5c7a34", "#8a9a64", rnd.random()), 80))
        out.append(("glow", int(w * 0.1), int(h * 1.05), int(max(w, h) * 0.5), "#5c7a34", 55))
    else:  # gelap
        out.append(("glow", int(w * 0.12), -int(h * 0.05), int(max(w, h) * 0.55), accent, 46))
        out.append(("glow", int(w * 0.95), int(h * 1.05), int(max(w, h) * 0.45), cu.mix(accent, "#6a5cff", 0.5), 30))
        for _ in range(max(10, (w * h) // 7000)):
            out.append(("dot", rnd.randint(0, w), rnd.randint(0, h), rnd.choice([1, 1, 1, 2]), "#ffffff", rnd.randint(25, 95)))
    return out


# ----------------------------------------------------------------------------- Qt
def paint(p, w, h, style, accent, tokens):
    """Menggambar latar penuh ke QPainter p. Kegagalan bentuk mana pun tidak boleh merusak latar dasar."""
    from PySide6.QtCore import QPointF, QRectF, Qt
    from PySide6.QtGui import QBrush, QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient

    def col(hexs, a=255):
        c = QColor(hexs)
        c.setAlpha(a)
        return c

    base = tokens["base"]
    if style == "kaca":
        g = QLinearGradient(0, 0, w, h)
        g.setColorAt(0.0, col(cu.lighten(accent, 0.72)))
        g.setColorAt(0.55, col(base))
        g.setColorAt(1.0, col(cu.mix(accent, "#c9d6ff", 0.5)))
        p.fillRect(QRectF(0, 0, w, h), QBrush(g))
    elif style == "aqua":
        g = QLinearGradient(0, 0, 0, h)
        g.setColorAt(0.0, col("#f4fcff")); g.setColorAt(1.0, col("#bfe6f3"))
        p.fillRect(QRectF(0, 0, w, h), QBrush(g))
    elif style == "neon":
        g = QLinearGradient(0, 0, 0, h)
        g.setColorAt(0.0, col("#05020c")); g.setColorAt(0.62, col("#2a0f4d")); g.setColorAt(1.0, col(base))
        p.fillRect(QRectF(0, 0, w, h), QBrush(g))
    else:
        p.fillRect(QRectF(0, 0, w, h), col(base))
    p.setRenderHint(QPainter.Antialiasing, style != "pixel")
    for sh in shapes(style, w, h, accent, base):
        try:
            k = sh[0]
            if k == "dot":
                _, x, y, r, hx, a = sh
                p.setPen(Qt.NoPen); p.setBrush(col(hx, a))
                p.drawEllipse(QPointF(x, y), r, r)
            elif k == "glyph":
                _, x, y, size, ch, hx, a = sh
                f = QFont("Segoe UI Symbol"); f.setPixelSize(size)
                p.setFont(f); p.setPen(col(hx, a))
                p.drawText(QPointF(x, y), ch)
            elif k in ("blob", "glow"):
                _, cx, cy, r, hx, a = sh
                g = QRadialGradient(QPointF(cx, cy), r)
                g.setColorAt(0.0, col(hx, a)); g.setColorAt(1.0, col(hx, 0))
                p.setPen(Qt.NoPen); p.setBrush(QBrush(g))
                p.drawEllipse(QPointF(cx, cy), r, r)
            elif k == "line":
                _, x1, y1, x2, y2, hx, a, lw = sh
                p.setPen(QPen(col(hx, a), lw))
                p.drawLine(x1, y1, x2, y2)
            elif k == "wave":
                import math
                _, y0, amp, per, hx, a = sh
                path = QPainterPath()
                path.moveTo(0, h)
                for x in range(0, w + 6, 6):
                    path.lineTo(x, y0 + amp * math.sin(x * 2 * math.pi / per))
                path.lineTo(w, h)
                path.closeSubpath()
                p.setPen(Qt.NoPen); p.setBrush(col(hx, a))
                p.drawPath(path)
            elif k == "sun":
                _, cx, cy, r, hx, a = sh
                g = QLinearGradient(0, cy - r, 0, cy)
                g.setColorAt(0.0, col("#ffd24a", a)); g.setColorAt(1.0, col(hx, a))
                p.setPen(Qt.NoPen); p.setBrush(QBrush(g))
                p.drawPie(QRectF(cx - r, cy - r, 2 * r, 2 * r), 0, 180 * 16)
            elif k == "hole":
                _, x, y, r, hx, a = sh
                p.setPen(QPen(col(hx, a), 2)); p.setBrush(col("#d9d2bc", 255))
                p.drawEllipse(QPointF(x, y), r, r)
            elif k == "scan":
                _, step, a = sh
                p.setPen(QPen(col("#10300f", a), 1))
                for y in range(0, h, step):
                    p.drawLine(0, y, w, y)
            elif k == "pixgrid":
                _, step, size, hx, a = sh
                p.setPen(Qt.NoPen); p.setBrush(col(hx, a))
                for y in range(step // 2, h, step):
                    for x in range(step // 2 + (step // 2 if (y // step) % 2 else 0), w, step):
                        p.drawRect(x, y, size, size)
        except Exception:
            continue


class BackdropCache:
    """Menyimpan pixmap latar per (ukuran, tema, warna) supaya paintEvent murah."""

    def __init__(self):
        self.key, self.pm = None, None

    def draw(self, widget, painter, accent_hint=None):
        import theme
        from PySide6.QtGui import QPixmap
        w, h = widget.width(), widget.height()
        try:
            tk = theme.tokens(accent_hint)
            key = (w, h, tk["style"], tk["accent"], tk["base"])
            if key != self.key or self.pm is None:
                pm = QPixmap(max(1, w), max(1, h))
                from PySide6.QtGui import QPainter
                q = QPainter(pm)
                paint(q, w, h, tk["style"], tk["accent"], tk)
                q.end()
                self.key, self.pm = key, pm
            painter.drawPixmap(0, 0, self.pm)
        except Exception:
            try:
                from PySide6.QtGui import QColor
                painter.fillRect(widget.rect(), QColor("#fff6e6"))
            except Exception:
                pass
