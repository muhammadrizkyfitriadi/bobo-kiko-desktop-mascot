"""Widget Catatan / To-do."""
import random

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea, QVBoxLayout,
                               QWidget)

from deskwidgets import DeskWidget
from notes_logic import NotesModel

CHEERS = ["Mantap, satu tugas selesai! 🎉", "Yeay! Kamu hebat! ✨", "Satu lagi beres, keren!", "Terus semangat ya! 💪"]


class NotesWidget(DeskWidget):
    KEY = "notes"
    TITLE = "Catatan"
    ICON = "📝"
    ACCENT = "#f2d16b"
    WIDTH = 270

    def build(self, lay):
        self.model = NotesModel(self.state.get("items"))
        self._rows = []
        add = QHBoxLayout()
        self.entry = QLineEdit()
        self.entry.setPlaceholderText("Tulis tugas, tekan Enter")
        self.entry.setMaxLength(NotesModel.MAX_LEN)
        self.entry.returnPressed.connect(self.add_item)
        add_b = QPushButton("＋")
        add_b.setObjectName("act")
        add_b.setFixedWidth(38)
        add_b.clicked.connect(self.add_item)
        add.addWidget(self.entry, 1)
        add.addWidget(add_b)
        lay.addLayout(add)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFixedHeight(200)
        host = QWidget()
        self.list_lay = QVBoxLayout(host)
        self.list_lay.setContentsMargins(0, 0, 0, 0)
        self.list_lay.setSpacing(4)
        self.list_lay.addStretch(1)
        self.scroll.setWidget(host)
        lay.addWidget(self.scroll)

        foot = QHBoxLayout()
        self.count_lbl = QLabel("")
        self.count_lbl.setObjectName("muted")
        clear_b = QPushButton("Bersihkan selesai")
        clear_b.setObjectName("soft")
        clear_b.clicked.connect(self.clear_done)
        foot.addWidget(self.count_lbl, 1)
        foot.addWidget(clear_b)
        lay.addLayout(foot)
        self.render()

    def orb_text(self):
        done, total = self.model.counts()
        return f"{total - done} tersisa" if total else ""

    def save(self):
        self.mgr.store.update(self.KEY, items=self.model.to_list())

    def render(self):
        for r in self._rows:
            r.setParent(None)
            r.deleteLater()
        self._rows = []
        for i, it in enumerate(self.model.items):
            row = QWidget()
            h = QHBoxLayout(row)
            h.setContentsMargins(0, 0, 0, 0)
            text = it["t"] if len(it["t"]) <= 30 else it["t"][:29] + "…"
            cb = QCheckBox(text)
            cb.setChecked(it["d"])
            cb.setToolTip(it["t"])
            if it["d"]:
                cb.setStyleSheet("color: #9a8f80; text-decoration: line-through;")
            cb.clicked.connect(lambda _=False, k=i: self.toggle(k))
            rm = QPushButton("✕")
            rm.setObjectName("wBtn")
            rm.setFixedWidth(26)
            rm.clicked.connect(lambda _=False, k=i: self.remove(k))
            h.addWidget(cb, 1)
            h.addWidget(rm)
            self.list_lay.insertWidget(len(self._rows), row)
            self._rows.append(row)
        done, total = self.model.counts()
        self.count_lbl.setText(f"{done}/{total} selesai" if total else "Belum ada tugas")

    def add_item(self):
        if self.model.add(self.entry.text()):
            self.entry.clear()
            self.save()
            self.render()

    def add_text(self, text):
        """Dipakai mode asisten: tambah tugas dari chat. -> True bila tersimpan."""
        if self.model.add(text):
            self.save()
            self.render()
            return True
        return False

    def toggle(self, i):
        now_done = self.model.toggle(i)
        self.save()
        self.render()
        if now_done:
            self.mgr.cheer(random.choice(CHEERS))

    def remove(self, i):
        self.model.remove(i)
        self.save()
        self.render()

    def clear_done(self):
        if self.model.clear_done():
            self.save()
            self.render()
