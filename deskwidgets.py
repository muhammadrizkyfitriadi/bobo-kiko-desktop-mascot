"""Kelas dasar widget desktop (PySide6): kartu tanpa bingkai yang bisa diseret, disematkan (selalu di atas), dan ditutup."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

import theme
import widget_core
from orb import Orb


class DragHeader(QFrame):
    """Bilah judul: seret untuk memindahkan widget."""

    def __init__(self, win):
        super().__init__()
        self.win = win
        self._off = None
        self.setObjectName("wHeader")
        self.setCursor(Qt.SizeAllCursor)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._off = e.globalPosition().toPoint() - self.win.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self._off is not None:
            self.win.move(e.globalPosition().toPoint() - self._off)

    def mouseReleaseEvent(self, e):
        if self._off is not None:
            self._off = None
            self.win.settle()


class ThemedCard(QFrame):
    """Kartu widget: QSS menggambar latar/garis, lalu hiasan ringan sesuai tema (kilau kaca, garis pindai, titik manis)."""

    def paintEvent(self, e):
        super().paintEvent(e)
        try:
            from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen
            tk = theme.tokens(getattr(self.window(), "ACCENT", None))
            st, w, h = tk["style"], self.width(), self.height()
            p = QPainter(self)
            clip = QPainterPath()
            clip.addRoundedRect(1, 1, w - 2, h - 2, max(0, tk["r_l"] - 1), max(0, tk["r_l"] - 1))
            p.setClipPath(clip)
            if st == "kaca":
                g = QLinearGradient(0, 0, 0, 46)
                g.setColorAt(0.0, QColor(255, 255, 255, 120)); g.setColorAt(1.0, QColor(255, 255, 255, 0))
                p.fillRect(0, 0, w, 46, g)
            elif st == "pixel":
                p.setPen(QPen(QColor(16, 48, 15, 16), 1))
                for y in range(0, h, 4):
                    p.drawLine(0, y, w, y)
            elif st == "neon":
                p.setPen(QPen(QColor(tk["accent"]), 1))
                p.drawLine(6, h - 5, w - 6, h - 5)
            elif st == "kertas":
                p.setPen(QPen(QColor(127, 178, 224, 110), 1))
                for y in range(48, h, 22):
                    p.drawLine(0, y, w, y)
            elif st == "kawaii":
                p.setPen(Qt.NoPen)
                c = QColor(tk["accent"]); c.setAlpha(60)
                p.setBrush(c)
                for x in range(w - 14, w - 60, -12):
                    p.drawEllipse(x, h - 12, 4, 4)
            p.end()
        except Exception:
            pass


class DeskWidget(QWidget):
    KEY = "base"
    TITLE = "Widget"
    ICON = "🧩"
    ACCENT = "#8dbf7a"
    WIDTH = 260

    def reapply_theme(self):
        """Dipanggil ui_manager saat tema berganti."""
        self.setStyleSheet(theme.widget_qss(self.ACCENT))
        self.update()

    def __init__(self, mgr):
        st = mgr.store.get(self.KEY)
        pinned = bool(st.get("pinned", True))
        flags = Qt.FramelessWindowHint | Qt.Tool
        if pinned:
            flags |= Qt.WindowStaysOnTopHint
        super().__init__(None, flags)
        self.mgr = mgr
        self.state = st
        self.pinned = pinned
        self.collapsed = False          # True: sedang berbentuk ikon bulat (self.orb)
        self.orb = None
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setObjectName("deskWidget")
        self.setWindowTitle(self.TITLE)
        self.setStyleSheet(theme.widget_qss(self.ACCENT))
        self.setFixedWidth(self.WIDTH)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        card = ThemedCard()
        card.setObjectName("card")
        outer.addWidget(card)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(0)

        self.header = DragHeader(self)
        hl = QHBoxLayout(self.header)
        hl.setContentsMargins(12, 7, 6, 7)
        hl.setSpacing(4)
        icon_btn = QPushButton(self.ICON)
        icon_btn.setObjectName("wBtn")
        icon_btn.setStyleSheet("font-size: 15pt;")
        icon_btn.setToolTip("Klik untuk mengecilkan jadi ikon bulat")
        icon_btn.setCursor(Qt.PointingHandCursor)
        icon_btn.clicked.connect(self.collapse)
        title = QLabel(self.TITLE)
        title.setObjectName("wTitle")
        self.pin_btn = QPushButton()
        self.pin_btn.setObjectName("wBtn")
        self.pin_btn.clicked.connect(self.toggle_pin)
        close_btn = QPushButton("✕")
        close_btn.setObjectName("wBtn")
        close_btn.setToolTip("Tutup widget")
        close_btn.clicked.connect(self.close_widget)
        hl.addWidget(icon_btn)
        hl.addWidget(title, 1)
        hl.addWidget(self.pin_btn)
        hl.addWidget(close_btn)
        self._refresh_pin()

        body = QWidget()
        self.body_layout = QVBoxLayout(body)
        self.body_layout.setContentsMargins(14, 12, 14, 14)
        self.body_layout.setSpacing(8)
        cl.addWidget(self.header)
        cl.addWidget(body, 1)
        self.build(self.body_layout)

    # ----- untuk subclass
    def build(self, layout):
        pass

    def on_visible(self, visible):
        pass

    def orb_text(self):
        """Teks kecil di bawah ikon saat berbentuk bulat (mis. sisa waktu). Ditimpa subclass."""
        return ""

    def orb_active(self):
        """True bila ikon bulat perlu bergerak lebih ceria (mis. musik sedang main)."""
        return False

    # ----- tampilan & posisi
    def _refresh_pin(self):
        self.pin_btn.setText("📌" if self.pinned else "📍")
        self.pin_btn.setToolTip("Selalu di atas (aktif). Klik untuk melepas." if self.pinned
                                else "Tidak selalu di atas. Klik untuk menyematkan.")

    def area_tuple(self):
        scr = QGuiApplication.screenAt(self.frameGeometry().center()) or QGuiApplication.primaryScreen()
        g = scr.availableGeometry()
        return (g.left(), g.top(), g.width(), g.height())

    ORB_SIZE = Orb.SIZE

    def layout_rect(self):
        """Persegi yang sedang ditempati (widget penuh atau ikon bulat), untuk penempatan otomatis."""
        if self.collapsed and self.orb is not None:
            return (self.orb.x(), self.orb.y(), self.ORB_SIZE, self.ORB_SIZE)
        return (self.x(), self.y(), self.width(), self.height())

    def _orb_pos(self, x, y):
        return widget_core.clamp_pos(x, y, (self.ORB_SIZE, self.ORB_SIZE), self.area_tuple(), keep=self.ORB_SIZE)

    def present(self, restore=False):
        """Tampilkan widget (di posisi tersimpan, atau di slot kosong untuk pertama kali).
        restore=True: pulihkan keadaan terakhir, termasuk bila saat itu berbentuk ikon bulat."""
        self.adjustSize()
        if restore and self.state.get("collapsed"):
            x, y = self._orb_pos(self.state.get("ox", self.state.get("x", 40)), self.state.get("oy", self.state.get("y", 40)))
            if self.orb is None:
                self.orb = Orb(self)
            self.collapsed = True
            self.on_visible(True)                 # tetap berjalan (jam, pengatur waktu, dll.) walau tak terlihat
            self.orb.move(x, y)
            self.orb.show()
            self.mgr.store.update(self.KEY, visible=True, ox=x, oy=y)
            return
        if self.collapsed and self.orb is not None:      # dibuka dari bentuk ikon: muncul di tempat ikon
            self.state["x"], self.state["y"] = self.orb.x(), self.orb.y()
            self.orb.hide()
            self.collapsed = False
        if "x" in self.state and "y" in self.state:
            x, y = widget_core.clamp_pos(self.state["x"], self.state["y"], (self.width(), self.height()), self.area_tuple())
        else:
            x, y = widget_core.find_slot((self.width(), self.height()), self.mgr.visible_rects(self), self.area_tuple())
        self.move(x, y)
        self.show()
        self.raise_()
        self.mgr.store.update(self.KEY, visible=True, collapsed=False, x=x, y=y)

    # ----- bentuk ikon bulat
    def collapse(self):
        """Kecilkan jadi ikon bulat beranimasi di tempat widget berada."""
        if self.collapsed:
            return
        if self.orb is None:
            self.orb = Orb(self)
        x, y = self._orb_pos(self.x(), self.y())
        self.collapsed = True
        self.hide()                               # hideEvent: saat collapsed, pembaruan tidak dihentikan
        self.orb.move(x, y)
        self.orb.show()
        self.mgr.store.update(self.KEY, collapsed=True, visible=True, ox=x, oy=y)

    def expand(self):
        """Bentangkan kembali dari ikon bulat."""
        if not self.collapsed or self.orb is None:
            return
        self.adjustSize()
        x, y = widget_core.clamp_pos(self.orb.x(), self.orb.y(), (self.width(), self.height()), self.area_tuple())
        self.orb.hide()
        self.collapsed = False
        self.move(x, y)
        self.show()
        self.raise_()
        self.mgr.store.update(self.KEY, collapsed=False, visible=True, x=x, y=y)

    def orb_settled(self):
        x, y = self._orb_pos(self.orb.x(), self.orb.y())
        self.orb.move(x, y)
        self.mgr.store.update(self.KEY, ox=x, oy=y)

    def settle(self):
        """Dipanggil setelah diseret: jaga tetap di layar dan simpan posisi."""
        x, y = widget_core.clamp_pos(self.x(), self.y(), (self.width(), self.height()), self.area_tuple())
        self.move(x, y)
        self.mgr.store.update(self.KEY, x=x, y=y)

    def toggle_pin(self):
        self.pinned = not self.pinned
        pos = self.pos()
        self.setWindowFlag(Qt.WindowStaysOnTopHint, self.pinned)
        self.show()                      # mengubah flag menyembunyikan jendela; tampilkan lagi
        self.move(pos)
        self._refresh_pin()
        self.mgr.store.update(self.KEY, pinned=self.pinned)

    def close_widget(self):
        was_collapsed = self.collapsed
        self.collapsed = False
        if self.orb is not None:
            self.orb.hide()
        self.hide()
        if was_collapsed:
            self.on_visible(False)                # jendela sudah tersembunyi, jadi hideEvent tidak terpanggil
        self.mgr.store.update(self.KEY, visible=False, collapsed=False)

    def showEvent(self, e):
        super().showEvent(e)
        self.on_visible(True)

    def hideEvent(self, e):
        super().hideEvent(e)
        if not self.collapsed:
            self.on_visible(False)
