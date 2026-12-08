"""Widget Pomodoro: fokus/istirahat, dengan pemberitahuan dari mascot."""
import time

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSpinBox

from deskwidgets import DeskWidget
from timer_logic import PomodoroTimer


class PomodoroWidget(DeskWidget):
    KEY = "pomodoro"
    TITLE = "Pomodoro"
    ICON = "🍅"
    ACCENT = "#e87b6b"
    WIDTH = 250

    def build(self, lay):
        st = self.state
        self.t = PomodoroTimer(int(st.get("work", 25)), int(st.get("rest", 5)))
        self._last = None
        self.mode_lbl = QLabel("")
        self.mode_lbl.setAlignment(Qt.AlignCenter)
        self.mode_lbl.setObjectName("wTitle")
        self.time_lbl = QLabel("25:00")
        self.time_lbl.setObjectName("huge")
        self.time_lbl.setAlignment(Qt.AlignCenter)
        self.count_lbl = QLabel("")
        self.count_lbl.setObjectName("muted")
        self.count_lbl.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.mode_lbl)
        lay.addWidget(self.time_lbl)
        lay.addWidget(self.count_lbl)

        btns = QHBoxLayout()
        self.go_btn = QPushButton("▶ Mulai")
        self.go_btn.setObjectName("act")
        self.go_btn.clicked.connect(self.toggle)
        reset_b, skip_b = QPushButton("↺"), QPushButton("⏭")
        reset_b.setToolTip("Ulang dari awal")
        skip_b.setToolTip("Lewati fase ini")
        for b in (reset_b, skip_b):
            b.setObjectName("soft")
        reset_b.clicked.connect(self.reset)
        skip_b.clicked.connect(self.skip)
        btns.addWidget(self.go_btn, 1)
        btns.addWidget(reset_b)
        btns.addWidget(skip_b)
        lay.addLayout(btns)

        cfg = QHBoxLayout()
        self.work_spin, self.rest_spin = QSpinBox(), QSpinBox()
        self.work_spin.setRange(1, 180)
        self.rest_spin.setRange(1, 60)
        self.work_spin.setValue(self.t.work)
        self.rest_spin.setValue(self.t.rest)
        self.work_spin.valueChanged.connect(self.on_cfg)
        self.rest_spin.valueChanged.connect(self.on_cfg)
        for text, spin in (("Fokus", self.work_spin), ("Istirahat", self.rest_spin)):
            l = QLabel(text)
            l.setObjectName("muted")
            cfg.addWidget(l)
            cfg.addWidget(spin)
        lay.addLayout(cfg)

        self.timer = QTimer(self)               # tetap berjalan walau widget disembunyikan
        self.timer.timeout.connect(self.on_tick)
        self.timer.start(250)
        self.update_view()

    # ----- kontrol
    def toggle(self):
        if self.t.running:
            self.t.pause()
        else:
            self.t.start()
            self._last = time.monotonic()
        self.update_view()

    def reset(self):
        self.t.reset()
        self.update_view()

    def skip(self):
        self.t.skip()
        self._last = time.monotonic()
        self.update_view()

    def on_cfg(self):
        self.t.set_durations(self.work_spin.value(), self.rest_spin.value())
        self.mgr.store.update(self.KEY, work=self.t.work, rest=self.t.rest)
        self.update_view()

    def remote(self, action):
        """Dipanggil lewat chat: 'start' / 'pause'."""
        if action == "start":
            if not self.t.running:
                self.toggle()
            return f"Pomodoro dimulai: fokus {self.t.work} menit 🍅"
        if action == "pause":
            if self.t.running:
                self.toggle()
            return "Pomodoro dijeda."
        return ""

    # ----- jalan
    def on_tick(self):
        now = time.monotonic()
        dt = 0.0 if self._last is None else min(2.0, now - self._last)
        self._last = now
        ev = self.t.tick(dt)
        self.update_view()
        if ev == "work_done":
            self.mgr.alert_all("🍅 Fokus selesai! Waktunya istirahat ☕")
        elif ev == "rest_done":
            self.mgr.alert_all("☕ Istirahat selesai! Siap fokus lagi? 🍅")

    def orb_text(self):
        return self.t.mmss()

    def orb_active(self):
        return bool(self.t.running)

    def update_view(self):
        self.mode_lbl.setText(self.t.label())
        self.time_lbl.setText(self.t.mmss())
        self.count_lbl.setText(f"Selesai hari ini: {self.t.completed} 🍅")
        self.go_btn.setText("⏸ Jeda" if self.t.running else "▶ Mulai")
