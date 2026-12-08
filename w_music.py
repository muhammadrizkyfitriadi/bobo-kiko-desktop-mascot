"""Widget Pemutar Musik: memutar file musik dari satu folder (QtMultimedia). Mascot ikut menari saat musik jalan."""
import os

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QLabel, QPushButton, QSlider

from deskwidgets import DeskWidget
from playlist import Playlist, scan_folder, title_of

try:
    from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
    HAVE_MM = True
except Exception:          # QtMultimedia tidak terpasang
    HAVE_MM = False


def fmt(ms):
    s = max(0, int(ms // 1000))
    return f"{s // 60}:{s % 60:02d}"


class MusicWidget(DeskWidget):
    KEY = "music"
    TITLE = "Pemutar Musik"
    ICON = "🎵"
    ACCENT = "#f28ab2"
    WIDTH = 290

    def build(self, lay):
        self.pl = Playlist()
        self.player = None
        self.errors = 0
        self.song = QLabel("Belum ada lagu")
        self.song.setObjectName("song")
        self.song.setWordWrap(True)
        self.song.setFixedHeight(40)
        self.sub = QLabel("Pilih folder musikmu 👇")
        self.sub.setObjectName("muted")
        lay.addWidget(self.song)
        lay.addWidget(self.sub)

        self.seek = QSlider(Qt.Horizontal)
        self.seek.setRange(0, 0)
        lay.addWidget(self.seek)
        times = QHBoxLayout()
        self.pos_lbl, self.dur_lbl = QLabel("0:00"), QLabel("0:00")
        for l in (self.pos_lbl, self.dur_lbl):
            l.setObjectName("muted")
        times.addWidget(self.pos_lbl)
        times.addStretch(1)
        times.addWidget(self.dur_lbl)
        lay.addLayout(times)

        ctl = QHBoxLayout()
        self.shuffle_b, self.loop_b = QPushButton("🔀"), QPushButton("🔁")
        for b, tip in ((self.shuffle_b, "Acak"), (self.loop_b, "Ulangi daftar putar")):
            b.setObjectName("soft")
            b.setCheckable(True)
            b.setToolTip(tip)
        self.loop_b.setChecked(True)
        prev_b, next_b = QPushButton("⏮"), QPushButton("⏭")
        for b in (prev_b, next_b):
            b.setObjectName("soft")
        self.play_b = QPushButton("▶")
        self.play_b.setObjectName("act")
        self.play_b.setFixedWidth(54)
        prev_b.clicked.connect(self.prev_track)
        next_b.clicked.connect(self.next_track)
        self.play_b.clicked.connect(self.toggle_play)
        self.shuffle_b.toggled.connect(lambda on: self.pl.set_shuffle(on))
        self.loop_b.toggled.connect(lambda on: setattr(self.pl, "loop", on))
        for w in (self.shuffle_b, prev_b, self.play_b, next_b, self.loop_b):
            ctl.addWidget(w)
        lay.addLayout(ctl)

        vol = QHBoxLayout()
        vol.addWidget(QLabel("🔊"))
        self.vol = QSlider(Qt.Horizontal)
        self.vol.setRange(0, 100)
        self.vol.setValue(int(self.state.get("volume", 60)))
        vol.addWidget(self.vol, 1)
        folder_b = QPushButton("📂 Folder")
        folder_b.setObjectName("soft")
        folder_b.clicked.connect(self.choose_folder)
        vol.addWidget(folder_b)
        lay.addLayout(vol)

        if not HAVE_MM:
            self.song.setText("QtMultimedia tidak tersedia")
            self.sub.setText("Pasang paket lengkap: pip install PySide6")
            for w in (self.play_b, prev_b, next_b, folder_b, self.seek, self.vol):
                w.setEnabled(False)
            return
        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.player.setAudioOutput(self.audio)
        self.audio.setVolume(self.vol.value() / 100.0)
        self.vol.valueChanged.connect(self.on_volume)
        self.seek.sliderMoved.connect(self.player.setPosition)
        self.player.positionChanged.connect(self.on_pos)
        self.player.durationChanged.connect(self.on_dur)
        self.player.playbackStateChanged.connect(self.on_state)
        self.player.mediaStatusChanged.connect(self.on_status)
        self.player.errorOccurred.connect(self.on_error)
        folder = self.state.get("folder")
        if folder and os.path.isdir(folder):
            self.load_folder(folder)

    # ----- folder & lagu
    def choose_folder(self):
        start = self.state.get("folder") or os.path.expanduser("~")
        folder = QFileDialog.getExistingDirectory(self, "Pilih folder musik", start)
        if folder:
            self.mgr.store.update(self.KEY, folder=folder)
            self.load_folder(folder)
            return True
        return False

    def load_folder(self, folder):
        files = scan_folder(folder)
        self.pl = Playlist(files)
        self.pl.loop = self.loop_b.isChecked()
        self.pl.set_shuffle(self.shuffle_b.isChecked())
        if files:
            self.sub.setText(f"{len(files)} lagu · {os.path.basename(folder) or folder}")
            self.set_track(self.pl.current(), play=False)
        else:
            self.song.setText("Tidak ada file musik")
            self.sub.setText("Folder ini tidak berisi mp3/wav/ogg/flac/m4a")

    def set_track(self, path, play):
        if not path or self.player is None:
            return
        self.player.setSource(QUrl.fromLocalFile(path))
        self.song.setText(title_of(path))
        if play:
            self.player.play()

    # ----- kontrol
    def orb_active(self):
        return self.is_playing()

    def orb_text(self):
        return "♪" if self.is_playing() else ""

    def is_playing(self):
        return self.player is not None and self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState

    def toggle_play(self):
        if self.player is None:
            return
        if len(self.pl) == 0:
            self.choose_folder()
            if len(self.pl) == 0:
                return
        if self.is_playing():
            self.player.pause()
        else:
            if self.player.source().isEmpty():
                self.set_track(self.pl.current(), play=False)
            self.player.play()

    def next_track(self):
        self.set_track(self.pl.next(), play=True)

    def prev_track(self):
        self.set_track(self.pl.prev(), play=True)

    def remote(self, action):
        """Dipanggil lewat chat: play / pause / next / prev. Mengembalikan teks balasan."""
        if self.player is None:
            return "Pemutar musik tidak tersedia (QtMultimedia belum terpasang)."
        if action == "play":
            if len(self.pl) == 0 and not self.choose_folder():
                return "Pilih folder musiknya dulu ya."
            if not self.is_playing():
                self.toggle_play()
            return "Memutar: " + (title_of(self.pl.current()) if self.pl.current() else "musik") + " 🎵"
        if action == "pause":
            if self.is_playing():
                self.player.pause()
            return "Musik dijeda."
        if action == "next":
            self.next_track()
            return "Lagu berikutnya 🎵"
        if action == "prev":
            self.prev_track()
            return "Lagu sebelumnya 🎵"
        return ""

    # ----- sinyal pemutar
    def on_volume(self, v):
        self.audio.setVolume(v / 100.0)
        self.mgr.store.update(self.KEY, volume=v)

    def on_pos(self, ms):
        if ms > 0:
            self.errors = 0
        if not self.seek.isSliderDown():
            self.seek.setValue(ms)
        self.pos_lbl.setText(fmt(ms))

    def on_dur(self, ms):
        self.seek.setRange(0, ms)
        self.dur_lbl.setText(fmt(ms))

    def on_state(self, state):
        playing = state == QMediaPlayer.PlaybackState.PlayingState
        self.play_b.setText("⏸" if playing else "▶")
        self.mgr.set_music(playing)

    def on_status(self, status):
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            nxt = self.pl.next()
            if nxt and (self.pl.loop or self.pl.index != 0):
                self.set_track(nxt, play=True)

    def on_error(self, _err, message=""):
        self.errors += 1
        self.sub.setText("Gagal memutar: " + (message or "format tidak didukung"))
        if self.errors < max(2, len(self.pl)) and len(self.pl) > 1:
            QTimer.singleShot(800, self.next_track)     # lewati file rusak, tapi jangan berputar tanpa henti
