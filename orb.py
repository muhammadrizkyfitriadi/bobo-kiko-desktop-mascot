"""Ikon bulat beranimasi: bentuk kecil sebuah widget saat 'dikecilkan'. Klik untuk membuka, seret untuk memindahkan."""
import math
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QMenu, QWidget

import orb_anim
import theme


class Orb(QWidget):
    SIZE = 88            # ukuran jendela
    DIAMETER = 68        # garis tengah lingkaran

    def __init__(self, owner):
        super().__init__(None, Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint)
        self.owner = owner
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(self.SIZE, self.SIZE)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(f"{owner.TITLE}\nKlik untuk membuka, seret untuk memindahkan")
        self.accent = QColor(theme.valid_accent(owner.ACCENT))
        self.light = QColor(theme.lighten(theme.valid_accent(owner.ACCENT), 0.65))
        self.params = orb_anim.params(getattr(owner, "ORB", None))
        self.phase = 0.0
        self.rt = 0.0
        self.last = time.monotonic()
        self.frames = 0
        self.text = ""
        self.active = False
        self.icon_font = QFont("Segoe UI Emoji", 20)
        self.text_font = QFont("Segoe UI", 8)
        self.text_font.setBold(True)
        self._press = None
        self._off = None
        self._moved = False
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.on_frame)

    # ----- animasi
    def showEvent(self, e):
        super().showEvent(e)
        self.last = time.monotonic()
        self.refresh_info()
        self.timer.start(40)             # ~25 fps

    def hideEvent(self, e):
        super().hideEvent(e)
        self.timer.stop()

    def refresh_info(self):
        try:
            self.text = self.owner.orb_text() or ""
            self.active = bool(self.owner.orb_active())
        except Exception:
            self.text, self.active = "", False

    def on_frame(self):
        now = time.monotonic()
        dt = min(0.2, now - self.last)
        self.last = now
        self.phase += 2 * math.pi * orb_anim.cycles_per_second(self.active, self.params) * dt
        self.rt += dt
        self.frames += 1
        if self.frames % 12 == 0:        # ~2x per detik
            self.refresh_info()
        self.update()

    def paintEvent(self, _):
        f = orb_anim.frame(self.phase, self.rt, self.active, self.params)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        cx, cy = self.SIZE / 2, self.SIZE / 2 - 1
        r = self.DIAMETER / 2 * f["scale"]
        if f["ripple_alpha"] > 0:                                   # cincin gelombang
            c = QColor(self.accent)
            c.setAlpha(f["ripple_alpha"])
            pen = QPen(c)
            pen.setWidth(3)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            rr = self.DIAMETER / 2 + f["ripple_r"]
            p.drawEllipse(QPointF(cx, cy), rr, rr)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(58, 40, 64, 70))                          # bayangan keras
        p.drawEllipse(QPointF(cx + 2, cy + 3), r, r)
        grad = QRadialGradient(QPointF(cx - 12, cy - 14), self.DIAMETER * 0.9)
        grad.setColorAt(0.0, self.light)
        grad.setColorAt(1.0, self.accent)
        p.setBrush(QBrush(grad))
        p.setPen(QPen(QColor(58, 40, 64), 3))
        p.drawEllipse(QPointF(cx, cy), r, r)
        p.save()                                                    # ikon: naik-turun + miring
        p.translate(cx, cy + f["bob"] - (7 if self.text else 0))
        p.rotate(f["sway"])
        p.setFont(self.icon_font)
        p.setPen(QColor(58, 40, 64))
        p.drawText(QRectF(-22, -22, 44, 44), Qt.AlignCenter, self.owner.ICON.strip())
        p.restore()
        if self.text:
            p.setFont(self.text_font)
            p.setPen(QColor(58, 40, 64))
            p.drawText(QRectF(cx - 30, cy + 9, 60, 18), Qt.AlignCenter, self.text)

    # ----- interaksi
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._press = e.globalPosition().toPoint()
            self._off = self._press - self.frameGeometry().topLeft()
            self._moved = False

    def mouseMoveEvent(self, e):
        if self._press is None:
            return
        g = e.globalPosition().toPoint()
        if not self._moved and (abs(g.x() - self._press.x()) > 4 or abs(g.y() - self._press.y()) > 4):
            self._moved = True
        if self._moved:
            self.move(g - self._off)

    def mouseReleaseEvent(self, e):
        if self._press is None:
            return
        moved, self._press = self._moved, None
        if moved:
            self.owner.orb_settled()
        else:
            self.owner.expand()

    def contextMenuEvent(self, e):
        m = QMenu(self)
        m.addAction("📖  Buka widget", self.owner.expand)
        m.addAction("✖  Tutup", self.owner.close_widget)
        m.popup(e.globalPos())
        self._menu = m
