"""Lapisan lirik melayang (Qt): jendela transparan layar penuh yang tembus klik. Menggambar hasil lyrics_fx.state()."""
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QGuiApplication, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

import lyrics_fx as fx
import lyrics_look as lk
import theme

MAX_FLOATERS = 8


class LyricsOverlay(QWidget):
    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.floaters = []
        self.size_pt = 20
        self.look = {"font": "Segoe UI", "color": lk.AUTO, "outline": 5, "opacity": 100, "bold": True, "bg": False}
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._frame)
        self._screen_key = None

    # ----- layar tempat lirik tampil (layar yang berisi titik `near`, atau layar utama)
    def fit_screen(self, near=None):
        scr = None
        try:
            if near is not None:
                scr = QGuiApplication.screenAt(near)
            scr = scr or QGuiApplication.primaryScreen()
            g = scr.geometry()
        except Exception:
            return
        if not self.floaters and self.geometry() != g:
            self.setGeometry(g)
        elif not self.isVisible():
            self.setGeometry(g)

    def _font(self, style):
        f = QFont(lk.clean_font(self.look.get("font")))
        f.setPointSizeF(self.size_pt * (0.9 if style == "asap" else 1.0))
        f.setBold(bool(self.look.get("bold", True)))
        return f

    def add(self, text, style, dur, origin_global, color, idx=0, side=1, vdir=-1, align=0, margin=60):
        """origin_global: (x, y) koordinat layar global. Mengembalikan Floater."""
        g = self.geometry()
        origin = (origin_global[0] - g.x(), origin_global[1] - g.y())
        tw = QFontMetricsF(self._font(style)).horizontalAdvance(text)
        f = fx.Floater(text, style, time.monotonic(), dur, origin, color, seed=(idx * 1.7) % 6.28, tw=tw, lane=idx, side=side, vdir=vdir, align=align, margin=margin)
        f.life = fx.life_of(style, dur, tw, self.width() or 1920)
        if style == "karaoke":                                   # baris lama naik ke atas & meredup
            for o in self.floaters:
                if o.style == "karaoke":
                    o.rank += 1
            self.floaters = [o for o in self.floaters if not (o.style == "karaoke" and o.rank > 1)]
        self.floaters.append(f)
        self.floaters = self.floaters[-MAX_FLOATERS:]
        if not self.isVisible():
            self.show()
        self.raise_()
        if not self.timer.isActive():
            self.timer.start(33)
        return f

    def clear(self):
        self.floaters = []
        self.timer.stop()
        self.hide()

    def _frame(self):
        now = time.monotonic()
        self.floaters = [f for f in self.floaters if f.alive(now)]
        if not self.floaters:
            self.timer.stop()
            self.hide()
            return
        self.update()

    def paintEvent(self, e):
        now = time.monotonic()
        W, H = self.width(), self.height()
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing, True)
            p.setRenderHint(QPainter.TextAntialiasing, True)
            for f in self.floaters:
                s = fx.state(f, now, W, H)
                if s["alpha"] > 0.01 and s["scale"] > 0.01:
                    self._draw(p, f, s)
        finally:
            p.end()

    def _draw(self, p, f, s):
        font = self._font(f.style)
        fm = QFontMetricsF(font)
        tw, th = fm.horizontalAdvance(f.text), fm.height()
        custom = lk.resolve_color(self.look.get("color"), None)
        accent = theme.valid_accent(custom or f.color)
        outline = lk.clean_outline(self.look.get("outline", 5))
        p.save()
        p.translate(s["x"], s["y"])
        p.rotate(s["rot"])
        p.scale(s["scale"], s["scale"])
        p.setOpacity(max(0.0, min(1.0, s["alpha"] * lk.clean_opacity(self.look.get("opacity", 100)) / 100.0)))
        path = QPainterPath()
        path.addText(QPointF(-tw / 2.0, fm.ascent() - th / 2.0), font, f.text)
        try:
            pt = theme.paint()
        except Exception:
            pt = {"lyr_ink": theme.INK, "line": theme.INK, "fill": "#fffcf5", "fill_a": 235, "text": "#3a2840", "radius": 12, "hard": False, "bw": 2}
        ink = QColor(pt["lyr_ink"])
        if f.style == "karaoke":
            pill = QRectF(-tw / 2.0 - 20, -th / 2.0 - 9, tw + 40, th + 18)
            p.setPen(QPen(QColor(pt["line"]), max(1, min(3, pt["bw"]))))
            pf = QColor(pt["fill"]); pf.setAlpha(min(245, pt["fill_a"]))
            p.setBrush(pf)
            rr = 0 if pt.get("hard") else max(6, pt["radius"] + 4)
            p.drawRoundedRect(pill, rr, rr)
            p.setPen(Qt.NoPen)
            cut = -tw / 2.0 + tw * max(0.0, min(1.0, s["progress"]))
            p.save()
            p.setClipRect(QRectF(-tw / 2.0 - 4, -th, cut + tw / 2.0 + 4, th * 2))
            sung = theme.lighten(accent, 0.15) if pt.get("dark") else theme.darken(accent, 0.45 if (custom and lk.luminance(custom) > 0.7) else 0.3)
            p.fillPath(path, QColor(sung))
            p.restore()
            p.save()
            p.setClipRect(QRectF(cut, -th, tw, th * 2))
            tc = QColor(pt["text"]); tc.setAlpha(215)
            p.fillPath(path, tc)
            p.restore()
        else:
            if self.look.get("bg"):
                pill = QRectF(-tw / 2.0 - 16, -th / 2.0 - 6, tw + 32, th + 12)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(20, 16, 28, 150))
                p.drawRoundedRect(pill, 0 if pt.get("hard") else 14, 0 if pt.get("hard") else 14)
            if outline > 0:
                pen = QPen(ink, outline)
                pen.setJoinStyle(Qt.RoundJoin)
                p.strokePath(path, pen)
            p.fillPath(path, QColor(custom) if custom else QColor(theme.lighten(accent, 0.55)))
        p.restore()
