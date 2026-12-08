"""Benda-benda kecil di layar untuk interaksi: bambu (diseret & dijatuhkan), bola, garis finis, papan skor."""
import math

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontMetrics, QGuiApplication, QPainter, QPen
from PySide6.QtWidgets import QWidget

import theme

INK = QColor(theme.INK)


def _area(widget):
    scr = QGuiApplication.screenAt(widget.frameGeometry().center()) or QGuiApplication.primaryScreen()
    return scr.availableGeometry()


class Prop(QWidget):
    """Dasar: jendela transparan selalu di atas, tidak mencuri fokus."""

    def __init__(self, w, h):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(w, h)
        self.px = 0.0
        self.py = 0.0

    def put(self, x, y):
        self.px, self.py = float(x), float(y)
        self.move(int(self.px), int(self.py))

    def center_x(self):
        return self.px + self.width() / 2.0


class Bamboo(Prop):
    """Batang bambu: jatuh karena gravitasi, bisa diseret dengan mouse. Callback: on_drop(self) saat dilepas, on_land(self) saat mendarat."""

    def __init__(self):
        super().__init__(28, 56)
        self.vy = 0.0
        self.held = False
        self.eaten = False
        self.settled = False
        self.on_drop = None
        self.on_land = None
        self.setCursor(Qt.OpenHandCursor)
        self.setToolTip("Seret aku ke maskot!")
        self._grab = (0, 0)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.step)

    def drop_at(self, cx, top):
        a = _area(self)
        x = max(a.left(), min(cx - self.width() / 2, a.right() - self.width()))
        self.put(x, max(a.top(), top))
        self.vy = 0.0
        self.settled = False
        self.show()
        self.timer.start(16)

    def floor(self):
        return _area(self).bottom() - self.height() + 1

    def step(self):
        if self.held or self.eaten:
            return
        dt = 0.016
        if self.py < self.floor() - 0.5 or self.vy < 0:
            self.settled = False
            self.vy += 1800 * dt
            self.py = min(self.floor(), self.py + self.vy * dt)
            if self.py >= self.floor():
                self.vy = 0.0
            self.move(int(self.px), int(self.py))
        elif not self.settled:
            self.settled = True
            self.vy = 0.0
            if self.on_land:
                self.on_land(self)

    def finish(self):
        self.eaten = True
        self.timer.stop()
        self.hide()
        self.deleteLater()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and not self.eaten:
            self.held = True
            self.settled = False
            g = e.globalPosition().toPoint()
            self._grab = (g.x() - self.px, g.y() - self.py)
            self.setCursor(Qt.ClosedHandCursor)

    def mouseMoveEvent(self, e):
        if self.held:
            g = e.globalPosition().toPoint()
            self.put(g.x() - self._grab[0], g.y() - self._grab[1])

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.held:
            self.held = False
            self.setCursor(Qt.OpenHandCursor)
            self.vy = 0.0
            if self.on_drop:
                self.on_drop(self)

    def paintEvent(self, _):
        p = QPainter(self)
        green, dark, light = QColor(112, 196, 92), QColor(62, 134, 64), QColor(176, 232, 150)
        w, h = self.width(), self.height()
        x = (w - 12) // 2
        for k in range(3):                         # tiga ruas
            y = 10 + k * 15
            p.fillRect(x - 1, y - 1, 14, 15, INK)
            p.fillRect(x, y, 12, 13, green)
            p.fillRect(x + 2, y + 1, 3, 11, light)
            p.fillRect(x + 9, y, 3, 13, dark)
        for yy in (23, 38):                        # buku-buku
            p.fillRect(x - 2, yy, 16, 3, INK)
            p.fillRect(x - 1, yy + 1, 14, 1, dark)
        p.fillRect(x + 12, 12, 9, 4, INK)          # daun
        p.fillRect(x + 12, 13, 8, 2, light)
        p.fillRect(x - 8, 26, 9, 4, INK)
        p.fillRect(x - 7, 27, 8, 2, light)


class Ball(Prop):
    SIZE = 34

    def __init__(self):
        super().__init__(self.SIZE, self.SIZE)
        self.vx = self.vy = 0.0
        self.on_click = None
        self.turn = 0.0
        self.setCursor(Qt.PointingHandCursor)

    def respawn(self, area, speed):
        import random
        self.put(random.uniform(area.left(), area.right() - self.SIZE),
                 random.uniform(area.top() + area.height() * 0.35, area.bottom() - self.SIZE))
        self.set_velocity(random.uniform(0, 2 * math.pi), speed)
        self.show()

    def set_velocity(self, ang, speed):
        self.vx, self.vy = math.cos(ang) * speed, math.sin(ang) * speed

    def step(self, dt, area, speed):
        import random
        self.turn -= dt
        if self.turn <= 0:                          # sesekali belok supaya tidak mudah ditebak
            self.turn = random.uniform(0.8, 1.8)
            self.set_velocity(random.uniform(0, 2 * math.pi), speed)
        self.px += self.vx * dt
        self.py += self.vy * dt
        left, right = area.left(), area.right() - self.SIZE
        top, bottom = area.top() + area.height() * 0.25, area.bottom() - self.SIZE
        if self.px < left or self.px > right:
            self.vx = -self.vx
            self.px = max(left, min(right, self.px))
        if self.py < top or self.py > bottom:
            self.vy = -self.vy
            self.py = max(top, min(bottom, self.py))
        self.move(int(self.px), int(self.py))
        self.update()

    def center(self):
        return self.px + self.SIZE / 2.0, self.py + self.SIZE / 2.0

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self.on_click:
            self.on_click()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, False)
        r = QRectF(2, 2, self.SIZE - 4, self.SIZE - 4)
        p.setPen(QPen(INK, 3))
        p.setBrush(QColor(236, 84, 96))
        p.drawEllipse(r)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 230))
        p.drawEllipse(QRectF(8, 7, 9, 7))
        p.setBrush(QColor(255, 255, 255, 120))
        p.drawRect(QRectF(5, self.SIZE / 2 - 1, self.SIZE - 10, 3))


class Flag(Prop):
    """Tiang finis berpola catur."""

    def __init__(self):
        super().__init__(26, 78)

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(2, 0, 4, self.height(), INK)
        for r in range(5):
            for c in range(4):
                col = INK if (r + c) % 2 == 0 else QColor(255, 255, 255)
                p.fillRect(6 + c * 5, 2 + r * 5, 5, 5, col)
        p.setPen(QPen(INK, 1))
        p.drawRect(6, 2, 19, 24)


class Hud(Prop):
    """Papan skor kecil di tengah atas layar."""

    def __init__(self):
        super().__init__(420, 40)
        self.text = ""
        self.font_ = QFont("Segoe UI", 11)
        self.font_.setBold(True)

    def set_text(self, text):
        self.text = text
        fm = QFontMetrics(self.font_)
        w = min(900, fm.horizontalAdvance(text) + 36)
        a = _area(self)
        if w != self.width():
            self.setFixedSize(w, 40)
        self.put(a.left() + (a.width() - w) / 2, a.top() + 18)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        r = QRectF(2, 2, self.width() - 4, self.height() - 4)
        p.setPen(QPen(INK, 2))
        p.setBrush(QColor(theme.CREAM))
        p.drawRoundedRect(r, 14, 14)
        p.setPen(INK)
        p.setFont(self.font_)
        p.drawText(r, Qt.AlignCenter, self.text)


class Overlay(QWidget):
    """Lapisan transparan di atas layar untuk coretan milik maskot. Tidak menerima mouse/keyboard sama sekali
    (klik menembus ke aplikasi di bawahnya), jadi tidak pernah menyentuh aplikasi lain."""

    def __init__(self, color="#ff8fb3"):
        flags = Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowTransparentForInput
        super().__init__(None, flags)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        scr = QGuiApplication.primaryScreen()
        self.setGeometry(scr.availableGeometry())
        self.color = QColor(color)
        self.strokes = []          # daftar goresan; tiap goresan = daftar (x, y) koordinat layar
        self.alpha = 1.0

    def new_stroke(self):
        self.strokes.append([])

    def add_point(self, x, y):
        if not self.strokes:
            self.strokes.append([])
        self.strokes[-1].append((x, y))
        self.update()

    def set_alpha(self, a):
        self.alpha = max(0.0, min(1.0, a))
        self.update()

    def paintEvent(self, _):
        from PySide6.QtCore import QPointF
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        ox, oy = self.x(), self.y()
        for halo, col, w in ((True, QColor(58, 40, 64), 9), (False, self.color, 5)):
            c = QColor(col)
            c.setAlphaF(self.alpha)
            pen = QPen(c, w)
            pen.setCapStyle(Qt.RoundCap)
            pen.setJoinStyle(Qt.RoundJoin)
            p.setPen(pen)
            for st in self.strokes:
                for (x0, y0), (x1, y1) in zip(st, st[1:]):
                    p.drawLine(QPointF(x0 - ox, y0 - oy), QPointF(x1 - ox, y1 - oy))
