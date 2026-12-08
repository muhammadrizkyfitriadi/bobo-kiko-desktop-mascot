"""Widget Pencatat Minum Air: target harian, pengingat dari mascot, riwayat 7 hari."""
import datetime

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QProgressBar, QPushButton, QSpinBox

import water_logic
from deskwidgets import DeskWidget

REMINDERS = ["💧 Waktunya minum air!", "💧 Yuk minum dulu, jangan sampai dehidrasi!", "🥛 Segelas air dulu yuk~"]
CHEERS = ["Glek glek! Mantap 💧", "Satu gelas lagi, kamu hebat!", "Tetap terhidrasi ya 💦"]


class WaterWidget(DeskWidget):
    KEY = "water"
    TITLE = "Minum Air"
    ICON = "💧"
    ACCENT = "#6fb7e9"
    WIDTH = 260

    def build(self, lay):
        self.w = water_logic.WaterTracker(self.state)
        self._last_event = datetime.datetime.now()
        self.count_lbl = QLabel("")
        self.count_lbl.setObjectName("big")
        self.count_lbl.setAlignment(Qt.AlignCenter)
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.note = QLabel("")
        self.note.setObjectName("muted")
        self.note.setAlignment(Qt.AlignCenter)
        self.note.setWordWrap(True)
        lay.addWidget(self.count_lbl)
        lay.addWidget(self.bar)
        lay.addWidget(self.note)

        row = QHBoxLayout()
        add_b = QPushButton("＋ 1 gelas")
        add_b.setObjectName("act")
        add_b.clicked.connect(lambda: self.add(1))
        undo_b = QPushButton("−1")
        undo_b.setObjectName("soft")
        undo_b.setToolTip("Kurangi satu gelas (salah catat)")
        undo_b.clicked.connect(lambda: self.add(-1, cheer=False))
        row.addWidget(add_b, 1)
        row.addWidget(undo_b)
        lay.addLayout(row)

        cfg = QHBoxLayout()
        self.goal_spin = QSpinBox()
        self.goal_spin.setRange(1, 30)
        self.goal_spin.setValue(self.w.goal)
        self.goal_spin.valueChanged.connect(self.on_cfg)
        goal_l = QLabel("Target gelas")
        goal_l.setObjectName("muted")
        cfg.addWidget(goal_l)
        cfg.addWidget(self.goal_spin)
        lay.addLayout(cfg)
        rem = QHBoxLayout()
        self.remind_cb = QCheckBox("Ingatkan tiap")
        self.remind_cb.setChecked(bool(self.w.s["remind"]))
        self.remind_cb.toggled.connect(self.on_cfg)
        self.int_spin = QSpinBox()
        self.int_spin.setRange(15, 240)
        self.int_spin.setSingleStep(15)
        self.int_spin.setValue(int(self.w.s["interval"]))
        self.int_spin.setSuffix(" mnt")
        self.int_spin.valueChanged.connect(self.on_cfg)
        rem.addWidget(self.remind_cb)
        rem.addWidget(self.int_spin)
        lay.addLayout(rem)

        self.timer = QTimer(self)               # tetap berjalan walau widget disembunyikan
        self.timer.timeout.connect(self.on_tick)
        self.timer.start(30000)
        self.w.rollover(datetime.date.today())
        self.update_view()

    def save(self):
        self.mgr.store.save()

    def on_cfg(self, *_):
        self.w.s["goal"] = self.goal_spin.value()
        self.w.s["remind"] = self.remind_cb.isChecked()
        self.w.s["interval"] = self.int_spin.value()
        self.save()
        self.update_view()

    def add(self, n, cheer=True):
        today = datetime.date.today()
        before = self.w.reached()
        self.w.add(n, today)
        self._last_event = datetime.datetime.now()
        self.save()
        self.update_view()
        if cheer and n > 0:
            if self.w.reached() and not before:
                self.mgr.announce("🎉 Target minum air hari ini tercapai! Kamu keren! 💧")
            else:
                import random
                self.mgr.cheer(random.choice(CHEERS))
        return self.w.count

    def remote_add(self, n):
        c = self.add(n)
        return f"Tercatat +{n} gelas 💧 ({c}/{self.w.goal} hari ini)"

    def on_tick(self):
        now = datetime.datetime.now()
        self.w.rollover(now.date())
        if water_logic.reminder_due(now, self._last_event, int(self.w.s["interval"]), bool(self.w.s["remind"]), self.w.reached()):
            import random
            self._last_event = now
            self.mgr.alert_all(random.choice(REMINDERS))
        self.update_view()

    def orb_text(self):
        return f"{self.w.count}/{self.w.goal}"

    def orb_active(self):
        return bool(self.w.reached())

    def update_view(self):
        c, g = self.w.count, self.w.goal
        self.count_lbl.setText(f"{c} / {g} 🥛")
        self.bar.setValue(min(100, int(c * 100 / g)))
        self.bar.setFormat(f"{min(100, int(c * 100 / g))}%  ({c * 250} ml)")
        today = datetime.date.today()
        hist = self.w.history(today, 7)
        yday = hist[-1][1]
        self.note.setText("🎉 Target tercapai!" if self.w.reached() else f"Sisa {g - c} gelas lagi")
        self.note.setText(self.note.text() + f"\nKemarin {yday}/{g}  ·  rata-rata 7 hari {self.w.average(today):.1f}")
