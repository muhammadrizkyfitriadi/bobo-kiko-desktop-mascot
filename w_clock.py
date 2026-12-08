"""Widget Jam & Kalender."""
import datetime

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QPushButton

import calendar_logic as cal
from deskwidgets import DeskWidget


class ClockWidget(DeskWidget):
    KEY = "clock"
    TITLE = "Jam & Kalender"
    ICON = "🗓"
    ACCENT = "#f6b26b"
    WIDTH = 280

    def build(self, lay):
        today = datetime.date.today()
        self._today = today
        self.view = (today.year, today.month)
        self.time_lbl = QLabel("--:--:--")
        self.time_lbl.setObjectName("big")
        self.time_lbl.setAlignment(Qt.AlignCenter)
        self.date_lbl = QLabel("")
        self.date_lbl.setObjectName("muted")
        self.date_lbl.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.time_lbl)
        lay.addWidget(self.date_lbl)

        nav = QHBoxLayout()
        prev_b, next_b = QPushButton("◀"), QPushButton("▶")
        for b in (prev_b, next_b):
            b.setObjectName("soft")
            b.setFixedWidth(34)
        prev_b.clicked.connect(lambda: self.shift(-1))
        next_b.clicked.connect(lambda: self.shift(1))
        self.month_lbl = QLabel("")
        self.month_lbl.setAlignment(Qt.AlignCenter)
        self.month_lbl.setObjectName("wTitle")
        nav.addWidget(prev_b)
        nav.addWidget(self.month_lbl, 1)
        nav.addWidget(next_b)
        lay.addLayout(nav)

        grid = QGridLayout()
        grid.setSpacing(2)
        for c, name in enumerate(cal.DAYS_SHORT):
            h = QLabel(name)
            h.setAlignment(Qt.AlignCenter)
            h.setObjectName("muted")
            grid.addWidget(h, 0, c)
        self.cells = []
        for r in range(6):
            row = []
            for c in range(7):
                lab = QLabel("")
                lab.setAlignment(Qt.AlignCenter)
                lab.setFixedHeight(26)
                grid.addWidget(lab, r + 1, c)
                row.append(lab)
            self.cells.append(row)
        lay.addLayout(grid)
        today_btn = QPushButton("Hari ini")
        today_btn.setObjectName("soft")
        today_btn.clicked.connect(self.go_today)
        lay.addWidget(today_btn)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.render_month()

    def on_visible(self, visible):
        if visible:
            self.refresh()
            self.timer.start(1000)
        else:
            self.timer.stop()

    def orb_text(self):
        return datetime.datetime.now().strftime("%H:%M")

    def refresh(self):
        now = datetime.datetime.now()
        self.time_lbl.setText(now.strftime("%H:%M:%S"))
        if now.date() != self._today:
            self._today = now.date()
            self.render_month()
        self.date_lbl.setText(cal.format_date(self._today))

    def shift(self, delta):
        self.view = cal.shift_month(self.view[0], self.view[1], delta)
        self.render_month()

    def go_today(self):
        self.view = (self._today.year, self._today.month)
        self.render_month()

    def render_month(self):
        y, m = self.view
        self.month_lbl.setText(cal.month_title(y, m))
        t = self._today
        for r, week in enumerate(cal.month_grid(y, m)):
            for c, day in enumerate(week):
                lab = self.cells[r][c]
                lab.setText(str(day) if day else "")
                if day and (y, m, day) == (t.year, t.month, t.day):
                    lab.setStyleSheet(f"background:{self.ACCENT};color:#3a2840;font-weight:bold;border-radius:9px;")
                elif day and c == 6:
                    lab.setStyleSheet("color:#c0504d;")
                else:
                    lab.setStyleSheet("")
