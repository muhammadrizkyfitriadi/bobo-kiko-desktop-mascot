"""Widget Monitor Sistem: CPU, RAM, baterai, disk."""
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QGridLayout, QLabel, QProgressBar

from deskwidgets import DeskWidget
from sysstats import SysStats

RED_CHUNK = "QProgressBar::chunk { background: #e06c5f; border-radius: 4px; }"


class SystemWidget(DeskWidget):
    KEY = "system"
    TITLE = "Monitor Sistem"
    ICON = "📊"
    ACCENT = "#6fc7b6"
    WIDTH = 270

    def build(self, lay):
        self.stats = SysStats()
        self.hot = 0
        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(8)
        self.bars = {}
        for r, (key, label) in enumerate((("cpu", "🧠 CPU"), ("ram", "💾 RAM"), ("bat", "🔋 Baterai"), ("disk", "📀 Disk"))):
            name = QLabel(label)
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setValue(0)
            bar.setFormat("-")
            grid.addWidget(name, r, 0)
            grid.addWidget(bar, r, 1)
            self.bars[key] = (name, bar)
        lay.addLayout(grid)
        self.note = QLabel("")
        self.note.setObjectName("muted")
        self.note.setWordWrap(True)
        lay.addWidget(self.note)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.sample)

    def on_visible(self, visible):
        if visible:
            self.sample()
            self.timer.start(1500)
        else:
            self.timer.stop()

    def set_bar(self, key, value, text, warn_at=85, invert=False):
        name, bar = self.bars[key]
        if value is None:
            bar.setValue(0)
            bar.setFormat("tidak tersedia")
            bar.setStyleSheet("")
            return False
        bar.setValue(int(round(value)))
        bar.setFormat(text)
        bad = (value <= warn_at) if invert else (value >= warn_at)
        bar.setStyleSheet(RED_CHUNK if bad else "")
        return bad

    def orb_text(self):
        c = getattr(self, "_cpu", None)
        return f"{c:.0f}%" if c is not None else ""

    def orb_active(self):
        return self.hot > 0

    def sample(self):
        cpu = self.stats.cpu_percent()
        self._cpu = cpu
        hot = self.set_bar("cpu", cpu, f"{cpu:.0f}%" if cpu is not None else "", 90)
        self.hot = self.hot + 1 if hot else 0
        if self.hot >= 4:
            self.mgr.warn("cpu", "CPU-mu lagi kerja keras banget, ngos-ngosan nih! 🥵", 300)
        mem = self.stats.memory()
        self.set_bar("ram", mem[0] if mem else None, f"{mem[0]:.0f}%  ({mem[1]:.1f}/{mem[2]:.0f} GB)" if mem else "", 90)
        bat = self.stats.battery()
        if bat is None:
            for w in self.bars["bat"]:
                w.setVisible(False)
        else:
            low = self.set_bar("bat", bat[0], f"{bat[0]}%" + (" ⚡" if bat[1] else ""), 15, invert=True) and not bat[1]
            if low:
                self.mgr.warn("bat", "Baterai tinggal sedikit, colok charger dong! 🔌", 600)
        disk = self.stats.disk()
        self.set_bar("disk", disk[0] if disk else None, f"{disk[0]:.0f}%  (bebas {disk[1]:.0f} GB)" if disk else "", 92)
