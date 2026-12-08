"""Komponen UI kecil untuk jendela pengaturan: sakelar geser beranimasi (Switch) dan maskot penyapa (MascotBadge)."""
import os
import random

from PySide6.QtCore import QAbstractAnimation, QEasingCurve, QRect, QRectF, QSize, Qt, QTimer, QVariantAnimation
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap, QTextOption
from PySide6.QtWidgets import QCheckBox, QLabel, QSizePolicy

import theme

INK = "#3a2840"
_OFF = (217, 205, 184)


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


class Switch(QCheckBox):
    """Pengganti QCheckBox: tampil sebagai sakelar geser, bulatannya meluncur halus saat diklik. API sama dengan QCheckBox."""
    ACCENT = "#8dbf7a"
    TW, TH = 40, 22                     # ukuran 'rel'

    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self._t = 1.0 if self.isChecked() else 0.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(170)
        try:
            self._anim.setEasingCurve(QEasingCurve.OutCubic)
        except Exception:
            pass
        self._anim.valueChanged.connect(self._tick)
        self.toggled.connect(self._on_toggled)
        try:
            self.setCursor(Qt.PointingHandCursor)
            self.setAttribute(Qt.WA_Hover, True)
            self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
        except Exception:
            pass

    def _tick(self, v):
        self._t = float(v)
        self.update()

    def _on_toggled(self, on):
        self._anim.stop()
        self._anim.setStartValue(self._t)
        self._anim.setEndValue(1.0 if on else 0.0)
        self._anim.start()

    # ----- ukuran (teks boleh membungkus baris)
    def _text_w(self, w):
        return max(40, w - self.TW - 12)

    def hasHeightForWidth(self):
        return bool(self.text())

    def heightForWidth(self, w):
        r = self.fontMetrics().boundingRect(QRect(0, 0, self._text_w(w), 10000), Qt.TextWordWrap, self.text())
        return max(self.TH + 6, r.height() + 6)

    def sizeHint(self):
        fm = self.fontMetrics()
        return QSize(self.TW + 12 + fm.horizontalAdvance(self.text()), max(self.TH + 6, fm.height() + 6))

    def minimumSizeHint(self):
        return QSize(self.TW + 12 + 80, self.TH + 6)

    # ----- gambar
    def paintEvent(self, e):
        if not getattr(self, "_broken", False):
            try:
                self._paint()
                return
            except Exception:                           # jaring pengaman: bila gambar kustom gagal, pakai kotak centang bawaan Qt
                self._broken = True
                try:
                    import crashlog
                    crashlog.log_current("Switch.paint")
                except Exception:
                    pass
        super().paintEvent(e)

    def _paint(self):
        target = 1.0 if self.isChecked() else 0.0
        if self._anim.state() != QAbstractAnimation.State.Running and self._t != target:
            self._t = target                      # perubahan program (tanpa sinyal): langsung loncat
        t = self._t
        p = QPainter(self)
        try:
            self._draw(p, t)
        finally:
            p.end()

    def _draw(self, p, t):
        p.setRenderHint(QPainter.Antialiasing, True)
        if not self.isEnabled():
            p.setOpacity(0.5)
        try:
            pt = theme.paint()
        except Exception:
            pt = {"line": INK, "text": INK, "off": _OFF, "knob": "#ffffff", "hard": False, "bw": 2}
        ink, off_c, knob = pt["line"], pt["off"], pt["knob"]
        on = _hex(self.ACCENT)
        col = QColor(*[round(off_c[i] + (on[i] - off_c[i]) * t) for i in range(3)])
        if self.underMouse():
            col = col.lighter(108)
        top = (self.height() - self.TH) / 2.0
        rr = 2.0 if pt.get("hard") else self.TH / 2.0
        p.setPen(QPen(QColor(ink), max(1, min(3, pt.get("bw", 2)))))
        p.setBrush(col)
        p.drawRoundedRect(QRectF(1, top, self.TW, self.TH), rr, rr)
        d = self.TH - 8
        x = 1 + 4 + (self.TW - 8 - d) * t
        p.setBrush(QColor(knob))
        p.setPen(QPen(QColor(ink), 1.5))
        if pt.get("hard"):
            p.drawRect(QRectF(x, top + 4, d, d))
        else:
            p.drawEllipse(QRectF(x, top + 4, d, d))
        p.setPen(QColor(pt["text"]))
        opt = QTextOption(Qt.AlignVCenter)
        opt.setWrapMode(QTextOption.WordWrap)
        p.drawText(QRectF(self.TW + 12, 0, self._text_w(self.width()), self.height()), self.text(), opt)


class MascotBadge(QLabel):
    """Bobo/Kiko kecil yang bergerak di pojok jendela; klik = melambai lalu giliran maskot lainnya."""

    def __init__(self, base, parent=None):
        super().__init__(parent)
        self.base, self.who, self.mode, self.i = base, "bobo", "idle", 0
        self.frames = {}
        self.setFixedSize(72, 72)
        try:
            self.setCursor(Qt.PointingHandCursor)
            self.setToolTip("Klik aku! 🐼")
        except Exception:
            pass
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._step)
        self.timer.start(300)
        self._wave_left = 0
        self._show()

    def _load(self, who, mode):
        key = (who, mode)
        if key not in self.frames:
            out, i = [], 0
            while True:
                f = os.path.join(self.base, "characters", who, "sprites", f"{mode}_{i}.png")
                if not os.path.exists(f):
                    break
                pm = QPixmap(f)
                if not pm.isNull():
                    out.append(pm.scaled(64, 64, Qt.KeepAspectRatio, Qt.FastTransformation))
                i += 1
            self.frames[key] = out
        return self.frames[key]

    def _show(self):
        fr = self._load(self.who, self.mode) or self._load(self.who, "idle")
        if fr:
            self.setPixmap(fr[self.i % len(fr)])
            self.setAlignment(Qt.AlignCenter)

    def _step(self):
        self.i += 1
        if self._wave_left > 0:
            self._wave_left -= 1
            if self._wave_left == 0:
                self.mode = "idle"
        self._show()

    def mousePressEvent(self, e):
        self.who = "kiko" if self.who == "bobo" else "bobo"
        self.mode, self.i, self._wave_left = "wave", 0, 8
        self._show()
        try:
            self.setToolTip(random.choice(["Halo! 👋", "Hehe, geli~", "Pengaturannya sudah rapi?", "Aku Bobo/Kiko!"]))
        except Exception:
            pass
