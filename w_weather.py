"""Widget Cuaca (Open-Meteo, tanpa API key)."""
import datetime
import threading

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QHBoxLayout, QInputDialog, QLabel, QLineEdit, QPushButton

import weather
from deskwidgets import DeskWidget

DEFAULT_CITY = "Makassar"


class WeatherWidget(DeskWidget):
    KEY = "weather"
    TITLE = "Cuaca"
    ICON = "🌤"
    ACCENT = "#7fb8e6"
    WIDTH = 260
    loaded = Signal(object)          # dict hasil | str pesan galat

    def build(self, lay):
        self.geo_cache = {}
        self.busy = False
        self.city_btn = QPushButton()
        self.city_btn.setObjectName("soft")
        self.city_btn.setToolTip("Klik untuk mengganti kota")
        self.city_btn.clicked.connect(self.change_city)
        lay.addWidget(self.city_btn)

        row = QHBoxLayout()
        self.emoji_lbl = QLabel("🌡️")
        self.emoji_lbl.setStyleSheet("font-size: 34pt;")
        self.temp_lbl = QLabel("--°C")
        self.temp_lbl.setObjectName("big")
        row.addWidget(self.emoji_lbl)
        row.addWidget(self.temp_lbl, 1)
        lay.addLayout(row)
        self.desc_lbl = QLabel("")
        self.desc_lbl.setObjectName("wTitle")
        self.info_lbl = QLabel("")
        self.info_lbl.setObjectName("muted")
        self.status = QLabel("")
        self.status.setObjectName("muted")
        self.status.setWordWrap(True)
        refresh = QPushButton("🔄 Segarkan")
        refresh.setObjectName("soft")
        refresh.clicked.connect(self.refresh)
        for w in (self.desc_lbl, self.info_lbl, self.status, refresh):
            lay.addWidget(w)
        self.loaded.connect(self.on_loaded)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.show_city()

    def city(self):
        return self.state.get("city") or DEFAULT_CITY

    def show_city(self):
        self.city_btn.setText(f"📍 {self.city()}  ✎")

    def on_visible(self, visible):
        if visible:
            if not getattr(self, "_got", False):
                self.refresh()
            self.timer.start(15 * 60 * 1000)
        else:
            self.timer.stop()

    def refresh(self):
        if self.busy:
            return
        self.busy = True
        self.status.setText("Memuat cuaca...")
        threading.Thread(target=self._work, args=(self.city(),), daemon=True).start()

    def _work(self, city):
        try:
            self.loaded.emit(weather.get_weather(city, self.geo_cache))
        except weather.WeatherError as e:
            self.loaded.emit(str(e))
        except Exception:
            self.loaded.emit("Gagal memuat cuaca.")

    def on_loaded(self, r):
        self.busy = False
        if isinstance(r, str):
            self.status.setText(r)
            return
        self._got = True
        self.emoji_lbl.setText(r["emoji"])
        self.temp_lbl.setText(f"{r['temp']}°C")
        self.desc_lbl.setText(r["label"])
        bits = []
        if r.get("feels") is not None:
            bits.append(f"Terasa {r['feels']}°C")
        if r.get("humidity") is not None:
            bits.append(f"Lembap {r['humidity']}%")
        if r.get("wind") is not None:
            bits.append(f"Angin {round(r['wind'])} km/j")
        self.info_lbl.setText("  ·  ".join(bits))
        self.status.setText("Diperbarui " + datetime.datetime.now().strftime("%H:%M"))
        if r.get("city"):
            self.state["city"] = self.state.get("city") or r["city"]

    def orb_text(self):
        return self.temp_lbl.text() if getattr(self, "_got", False) else ""

    def change_city(self):
        text, ok = QInputDialog.getText(self, "Ganti kota", "Nama kota:", QLineEdit.Normal, self.city())
        text = (text or "").strip()
        if ok and text:
            self.mgr.store.update(self.KEY, city=text)
            self._got = False
            self.show_city()
            self.refresh()
