"""Widget Pengendali Media: kontrol Spotify/YouTube/VLC/dll. yang sedang berjalan di komputermu."""
import threading
import time

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QPushButton

import ad_skipper
import media_control as media
from deskwidgets import DeskWidget


class MediaWidget(DeskWidget):
    KEY = "media"
    TITLE = "Pengendali Media"
    ICON = "🎛"
    ACCENT = "#9b8cf2"
    WIDTH = 290
    polled = Signal(object)
    ad_done = Signal(str, bool)       # status, otomatis?

    def build(self, lay):
        self.busy = False
        self._last_song = None
        self._last_announce = 0.0
        self._playing = False
        self._ad_busy = False
        self._ad_last = 0.0
        self._ad_announce = 0.0
        self._app = ""
        self.app_lbl = QLabel("Mencari media...")
        self.app_lbl.setObjectName("muted")
        self.song = QLabel("—")
        self.song.setObjectName("song")
        self.song.setWordWrap(True)
        self.song.setFixedHeight(40)
        self.artist = QLabel("")
        self.artist.setObjectName("muted")
        for w in (self.app_lbl, self.song, self.artist):
            lay.addWidget(w)

        row = QHBoxLayout()
        prev_b, next_b = QPushButton("⏮"), QPushButton("⏭")
        for b in (prev_b, next_b):
            b.setObjectName("soft")
        self.play_b = QPushButton("⏯")
        self.play_b.setObjectName("act")
        self.play_b.setFixedWidth(60)
        prev_b.clicked.connect(lambda: self.send("prev"))
        next_b.clicked.connect(lambda: self.send("next"))
        self.play_b.clicked.connect(lambda: self.send("playpause"))
        for w in (prev_b, self.play_b, next_b):
            row.addWidget(w)
        lay.addLayout(row)

        vol = QHBoxLayout()
        for text, key, tip in (("🔉", "voldown", "Volume turun"), ("🔊", "volup", "Volume naik"), ("🔇", "mute", "Bisukan / buka")):
            b = QPushButton(text)
            b.setObjectName("soft")
            b.setToolTip(tip)
            b.clicked.connect(lambda _=False, k=key: self.send(k, 5 if k in ("volup", "voldown") else 1))
            vol.addWidget(b)
        lay.addLayout(vol)

        ad_row = QHBoxLayout()
        self.ad_b = QPushButton("⏭ Lewati iklan")
        self.ad_b.setObjectName("act")
        self.ad_b.setToolTip("Menekan tombol 'Lewati iklan' YouTube di browser (hanya bila tombolnya sudah muncul)")
        self.ad_b.clicked.connect(lambda: self.skip_ad(False))
        self.auto_cb = QCheckBox("Otomatis")
        self.auto_cb.setToolTip("Saat YouTube sedang diputar, tombol lewati iklan ditekan sendiri begitu muncul")
        self.auto_cb.setChecked(bool(self.state.get("auto_skip", False)))
        self.auto_cb.toggled.connect(lambda v: self.mgr.store.update(self.KEY, auto_skip=bool(v)))
        ad_row.addWidget(self.ad_b, 1)
        ad_row.addWidget(self.auto_cb)
        lay.addLayout(ad_row)

        self.status = QLabel("")
        self.status.setObjectName("muted")
        self.status.setWordWrap(True)
        lay.addWidget(self.status)
        if not media.IS_WIN:
            self.status.setText("Fitur ini hanya bekerja di Windows.")
        elif not media.smtc_available():
            self.status.setText("Info lagu dibaca dari judul jendela (Spotify, YouTube di tab aktif, VLC). "
                                "Untuk semua pemutar: Pengaturan → Lirik → Pasang dukungan posisi lagu")
        self.polled.connect(self.on_polled)
        self.ad_done.connect(self.on_ad_done)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)

    def on_visible(self, visible):
        if visible:
            self.poll()
            self.timer.start(2500)
        else:
            self.timer.stop()
            self.mgr.set_music(False, "system")

    def orb_active(self):
        return self._playing

    def orb_text(self):
        return "▶" if self._playing else ""

    # ----- lewati iklan
    def skip_ad(self, auto=False):
        """Tekan tombol 'Lewati iklan' YouTube di browser (thread terpisah agar UI tidak macet)."""
        if self._ad_busy:
            return
        self._ad_busy = True
        if not auto:
            self.status.setText("Mencari tombol lewati iklan...")
        threading.Thread(target=self._ad_work, args=(auto,), daemon=True).start()

    def _ad_work(self, auto):
        try:
            st = ad_skipper.skip_ad() if ad_skipper.IS_WIN else ad_skipper.NO_UIA
        except Exception:
            st = ad_skipper.ERROR
        self.ad_done.emit(st, auto)

    def on_ad_done(self, st, auto):
        self._ad_busy = False
        if auto and st != ad_skipper.CLICKED:
            return                                    # mode otomatis: diam saja bila tak ada iklan
        self.status.setText(ad_skipper.message(st))
        if st == ad_skipper.CLICKED:
            QTimer.singleShot(800, self.poll)
            if time.monotonic() - self._ad_announce > 30:
                self._ad_announce = time.monotonic()
                self.mgr.cheer("Iklan dilewati! ⏭")

    def maybe_auto_skip(self):
        if not self.auto_cb.isChecked() or self._app != "YouTube" or not self._playing:
            return
        now = time.monotonic()
        if now - self._ad_last < 4.0:
            return
        self._ad_last = now
        self.skip_ad(True)

    def send(self, key, times=1):
        if not media.press(key, times):
            self.status.setText("Tidak bisa mengirim tombol media (hanya Windows).")
        else:
            QTimer.singleShot(600, self.poll)        # perbarui tampilan setelah tombol diproses

    def poll(self):
        if self.busy:
            return
        self.busy = True
        threading.Thread(target=self._work, daemon=True).start()

    def _work(self):
        try:
            self.polled.emit(media.now_playing())
        except Exception:
            self.polled.emit(None)

    def on_polled(self, info):
        self.busy = False
        if not info:
            self.app_lbl.setText("Tidak ada media terdeteksi")
            self.song.setText("—")
            self.artist.setText("Tombol di atas tetap bisa mengontrol pemutar apa pun.")
            self._playing = False
            self.mgr.set_music(False, "system")
            return
        icon = "▶" if info["playing"] else "⏸" if info["playing"] is False else "🎵"
        self.app_lbl.setText(f"{icon}  {info['app']}")
        self.song.setText(info["title"] or ("Dijeda" if info["playing"] is False else "—"))
        self.artist.setText(info["artist"])
        playing = info["playing"] is True
        self._playing, self._app = playing, info["app"]
        self.maybe_auto_skip()
        self.mgr.set_music(playing, "system")
        key = (info["app"], info["title"], info["artist"])
        if playing and info["title"] and key != self._last_song and time.monotonic() - self._last_announce > 60:
            self._last_announce = time.monotonic()
            who = f"{info['artist']} – {info['title']}" if info["artist"] else info["title"]
            self.mgr.cheer(f"♪ {who}")
        self._last_song = key if playing else self._last_song
