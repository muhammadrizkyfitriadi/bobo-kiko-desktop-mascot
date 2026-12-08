"""Pengelola semua widget desktop: membuka/menutup, status tersimpan, pengingat, dan reaksi mascot."""
import random
import time

from PySide6.QtCore import QObject, QTimer
from PySide6.QtWidgets import QApplication

import media_control
import reminders
import widget_core
from w_clock import ClockWidget
from w_currency import CurrencyWidget
from w_media import MediaWidget
from w_music import MusicWidget
from w_notes import NotesWidget
from w_pomodoro import PomodoroWidget
from w_system import SystemWidget
from w_water import WaterWidget
from w_weather import WeatherWidget

CLASSES = [ClockWidget, WeatherWidget, CurrencyWidget, MusicWidget, MediaWidget, PomodoroWidget, WaterWidget, SystemWidget, NotesWidget]
BY_KEY = {c.KEY: c for c in CLASSES}


class WidgetManager(QObject):
    def __init__(self, mascots, state_path):
        super().__init__()
        self.mascots = mascots
        self.store = widget_core.StateStore(state_path)
        self.widgets = {}
        self.reminders = reminders.ReminderList()
        self._warned = {}
        self._music_src = {}
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(1000)

    # ----- daftar & akses
    @staticmethod
    def entries():
        """[(key, 'ikon  Judul')] untuk menu."""
        return [(c.KEY, f"{c.ICON}  {c.TITLE}") for c in CLASSES]

    def get(self, key):
        if key not in self.widgets:
            self.widgets[key] = BY_KEY[key](self)
        return self.widgets[key]

    def is_open(self, key):
        w = self.widgets.get(key)
        return bool(w and (w.isVisible() or w.collapsed))

    def visible_rects(self, exclude=None):
        out = []
        for w in self.widgets.values():
            if w is not exclude and (w.isVisible() or w.collapsed):
                out.append(w.layout_rect())
        return out

    def restore(self):
        """Buka lagi widget yang terakhir terbuka."""
        for c in CLASSES:
            if self.store.get(c.KEY).get("visible"):
                self.get(c.KEY).present(restore=True)

    def open(self, key):
        w = self.get(key)
        w.present()
        return w

    def close(self, key):
        if key in self.widgets:
            self.widgets[key].close_widget()

    def toggle(self, key):
        if self.is_open(key):
            self.close(key)
        else:
            self.open(key)

    def collapse_all(self):
        for w in self.widgets.values():
            if w.isVisible():
                w.collapse()

    def expand_all(self):
        for w in self.widgets.values():
            if w.collapsed:
                w.expand()

    def close_all(self):
        for key in list(self.widgets):
            self.close(key)

    # ----- perintah dari chat. Mengembalikan teks balasan.
    def act(self, key, action):
        cls = BY_KEY.get(key)
        if cls is None:
            return ""
        name = f"{cls.ICON} {cls.TITLE}"
        if action.startswith("add:") and key == "water":
            return self.get("water").remote_add(int(action[4:] or 1))
        if action.startswith("convert:") and key == "currency":
            _, amount, frm, to = action.split(":")
            w = self.get("currency")
            w.present()
            return w.request(float(amount), frm, to)
        if key == "media" and action in ("play", "pause", "next", "prev", "volup", "voldown", "mute", "skipad"):
            return self.media_command(action)
        if key == "music" and action in ("pause", "next", "prev") and not self.builtin_playing():
            return self.media_command(action)       # pemutar bawaan diam -> yang dimaksud pemutar lain (Spotify dll.)
        if action == "close":
            if not self.is_open(key):
                return f"{name} memang sedang tertutup."
            self.close(key)
            return f"{name} ditutup."
        w = self.open(key)
        if action in ("play", "pause", "next", "prev", "start") and hasattr(w, "remote"):
            return w.remote(action) or f"{name} dibuka."
        return f"{name} dibuka."

    def builtin_playing(self):
        w = self.widgets.get("music")
        return bool(w and w.is_playing())

    def media_command(self, action):
        """Kontrol pemutar media sistem lewat tombol media. Mengembalikan teks balasan."""
        if not media_control.IS_WIN:
            return "Pengendali media sistem hanya bekerja di Windows."
        if action == "skipad":
            import ad_skipper
            return ad_skipper.message(ad_skipper.skip_ad())
        info = media_control.now_playing() if action in ("play", "pause") else None
        if action == "pause":
            if info is None or info["playing"] is False:
                return "Tidak ada media yang sedang diputar."
            media_control.press("playpause")
            return f"Dijeda: {info['app']} ⏸"
        if action == "play":
            if info and info["playing"] is True:
                return f"{info['app']} sudah diputar 🎵"
            media_control.press("playpause")
            return "Melanjutkan media ▶" + (f" ({info['app']})" if info else "")
        if action == "next":
            media_control.press("next")
            return "Lagu berikutnya ⏭"
        if action == "prev":
            media_control.press("prev")
            return "Lagu sebelumnya ⏮"
        if action == "volup":
            media_control.press("volup", 5)
            return "Volume dinaikkan 🔊"
        if action == "voldown":
            media_control.press("voldown", 5)
            return "Volume diturunkan 🔉"
        media_control.press("mute")
        return "Volume dibisukan / dibuka 🔇"

    def add_reminder(self, seconds, label):
        self.reminders.add(seconds, label, time.monotonic())

    # ----- reaksi mascot
    def alert_all(self, text):
        QApplication.beep()
        for m in self.mascots:
            m.alert(text)

    def announce(self, text, ms=7000):
        """Salah satu mascot mengumumkan sesuatu (hasil kurs, target tercapai)."""
        if self.mascots:
            random.choice(self.mascots).say(text, ms)

    def cheer(self, text):
        if self.mascots:
            random.choice(self.mascots).say(text, 3200)

    def warn(self, key, text, cooldown=300):
        now = time.monotonic()
        if self.mascots and now - self._warned.get(key, -1e9) >= cooldown:
            self._warned[key] = now
            random.choice(self.mascots).say(text, 6000)

    def set_music(self, on, source="player"):
        """Mascot menari bila salah satu sumber musik (pemutar bawaan / media sistem) sedang main."""
        self._music_src[source] = bool(on)
        playing = any(self._music_src.values())
        for m in self.mascots:
            m.music = playing

    def _tick(self):
        for label in self.reminders.due(time.monotonic()):
            self.alert_all(f"⏰ {label}" if label else "⏰ Waktunya! Ini pengingatmu.")
