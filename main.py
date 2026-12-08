"""Desktop mascot (Windows) - PySide6.

Fitur:
- jendela transparan, tanpa border, selalu di atas, hanya piksel karakter yang bisa diklik
- berjalan di dasar layar (di atas taskbar), naik "melayang" ke tengah layar, lalu turun lagi
- bereaksi saat kursor dekat, mengikuti kursor beberapa detik
- bisa diseret dan dilempar (jatuh dengan gravitasi), bereaksi saat diklik
- klik kanan / ikon tray: menu (ikuti kursor, melayang, tidur, keluar)

Sprite dibaca dari folder sprites/ dengan nama <pose>_<nomor>.png, jadi mudah diganti.
"""
import json
import math
import os
import random
import sys
import time
from glob import glob

from PySide6.QtCore import QElapsedTimer, QPoint, QRect, Qt, QTimer
from PySide6.QtGui import (QAction, QColor, QCursor, QFont, QFontMetrics, QGuiApplication, QIcon, QImage,
                           QPainter, QPainterPath, QPen, QPixmap, QRegion, QTransform)
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QWidget

import crashlog
import accessories
import interactions
import mascot_commands as mc
import float_mode
import theme
import widget_manager
crashlog.install(os.path.dirname(os.path.abspath(__file__)))
try:                                    # fitur tambahan tidak boleh menggagalkan peluncuran maskot
    from chaos import Chaos
except Exception:
    crashlog.log_current("impor chaos")
    Chaos = None
try:
    from life import LifeSystem
except Exception:
    crashlog.log_current("impor life")
    LifeSystem = None
from app_settings import AppSettings
from chat_client import ChatClient
from chat_window import ChatWindow, ask_api_key

if getattr(sys, "frozen", False):
    BASE = os.path.dirname(sys.executable)
else:
    BASE = os.path.dirname(os.path.abspath(__file__))

POSES = ["idle", "walk", "float", "curious", "drag", "fall", "land", "click", "sleep",
         "sit", "wave", "dance", "jump", "yawn", "look", "eat", "pout", "run", "roll", "flip"]

ACTION_LABELS = {"sit": "🪑  Duduk", "wave": "👋  Melambai", "dance": "💃  Menari", "jump": "🦘  Lompat",
                 "eat": "🎋  Makan bambu", "yawn": "🥱  Menguap", "look": "👀  Celingak-celinguk",
                 "run": "🏃  Lari", "roll": "🔄  Berguling", "flip": "🤸  Salto"}

# Menu "Main dengan teman": (aksi perintah, label)
SOCIAL_LABELS = [("greet", "👋  Menyapa"), ("chase", "🏁  Kejar-kejaran"), ("dance_with", "💃  Menari bareng"),
                 ("sit_with", "🪑  Duduk bareng"), ("wake_friend", "⏰  Bangunkan (kalau tidur)")]
SOCIAL_KIND = {"greet": "greet", "chase": "chase", "dance_with": "dance", "sit_with": "sit", "wake_friend": "wake"}
DEFAULT_FRIEND_WEIGHTS = {"greet": 5, "dance": 4, "sit": 4, "chase": 3, "wake": 6, "join": 6}

DEFAULTS = {
    "name": None, "sprite_dir": "sprites", "scale": 1, "sprites_face_right": True,
    "walk_speed": 80, "run_speed": 220, "roll_speed": 150, "fly_speed": 70, "follow_speed": 170, "gravity": 1800,
    "jump_speed": 700, "pout_clicks": 5,
    "action_weights": {"walk": 26, "fly": 16, "run": 8, "sleep": 6, "sit": 10, "wave": 6,
                       "dance": 7, "jump": 7, "eat": 6, "yawn": 5, "look": 5, "idle": 4},
    "state_messages": {},
    "near_distance": 160, "follow_seconds": 6, "follow_chance": 0.6, "interaction_cooldown": 8,
    "idle_min": 2.0, "idle_max": 5.0, "hover_min": 4.0, "hover_max": 8.0,
    "sleep_min": 12.0, "sleep_max": 25.0,
    "pose_fps": {"idle": 2, "walk": 8, "float": 4, "curious": 4, "drag": 6,
                 "fall": 8, "land": 4, "click": 6, "sleep": 1.5, "sit": 1.2, "wave": 6,
                 "dance": 5, "jump": 4, "yawn": 1.5, "look": 1.3, "eat": 2.5, "pout": 8, "run": 12,
                 "roll": 3.5, "flip": 6},
    "click_messages": ["Hai!"], "curious_messages": ["Hmm?"], "wake_messages": ["Hoaam..."],
    "follow_messages": ["Tunggu aku!"], "friend_chance": 0.04, "friend_cooldown": 45,
    "friend_weights": DEFAULT_FRIEND_WEIGHTS, "social_lines": {}, "persona": "", "command_ack": ["Siap!"], "chat_greeting": "Hai! Mau ngobrol apa?",
}


def load_config(path, default_name):
    """DEFAULTS + isi config.json karakter (dict digabung satu tingkat)."""
    cfg = {k: (dict(v) if isinstance(v, dict) else v) for k, v in DEFAULTS.items()}
    try:
        with open(path, "r", encoding="utf-8") as f:
            user = json.load(f)
        for k, v in user.items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k] = {**cfg[k], **v}
            else:
                cfg[k] = v
    except FileNotFoundError:
        pass
    except Exception as e:  # config rusak -> pakai default
        print(f"{path} tidak bisa dibaca, pakai default: {e}")
    if not cfg.get("name"):
        cfg["name"] = default_name
    return cfg


def discover_characters():
    """Setiap sub-folder di characters/ yang punya sprites/ atau config.json = satu karakter."""
    root = os.path.join(BASE, "characters")
    found = []
    if os.path.isdir(root):
        for name in sorted(os.listdir(root)):
            d = os.path.join(root, name)
            if os.path.isdir(os.path.join(d, "sprites")) or os.path.isfile(os.path.join(d, "config.json")):
                found.append(d)
    return found


# --------------------------------------------------------------------------- sprite
class SpriteSet:
    """Memuat semua frame, memperbesar (nearest), membuat versi mirror dan mask klik."""

    def __init__(self, folder, scale):
        raw = {}
        for pose in POSES:
            files = sorted(glob(os.path.join(folder, f"{pose}_*.png")))
            frames = []
            for f in files:
                pm = QPixmap(f)
                if pm.isNull():
                    continue
                pm = pm.scaled(pm.width() * scale, pm.height() * scale,
                               Qt.IgnoreAspectRatio, Qt.FastTransformation)
                frames.append(pm)
            if frames:
                raw[pose] = frames
        if "idle" not in raw:
            raise RuntimeError(f"Sprite 'idle_0.png' tidak ditemukan di {folder}")
        for pose in POSES:  # pose yang belum ada -> pakai idle
            raw.setdefault(pose, raw["idle"])

        self.w = max(pm.width() for fr in raw.values() for pm in fr)
        self.h = max(pm.height() for fr in raw.values() for pm in fr)

        flip = QTransform().scale(-1, 1)
        self.frames = {}  # pose -> {False/True: [(pixmap, region)]}
        for pose, frames in raw.items():
            self.frames[pose] = {False: [], True: []}
            for pm in frames:
                for flipped in (False, True):
                    img = pm.transformed(flip) if flipped else pm
                    # rata bawah-tengah di dalam jendela
                    full = QPixmap(self.w, self.h)
                    full.fill(Qt.transparent)
                    p = QPainter(full)
                    p.drawPixmap((self.w - img.width()) // 2, self.h - img.height(), img)
                    p.end()
                    region = QRegion(full.mask())  # mask dari alpha: hanya piksel karakter yang bisa diklik
                    self.frames[pose][flipped].append((full, region))

    def count(self, pose):
        return len(self.frames[pose][False])


# --------------------------------------------------------------------------- bubble
class Bubble(QWidget):
    """Gelembung ucapan: teks dibungkus otomatis, bayangan keras ala pixel art, muncul/hilang dengan fade."""
    MAX_TEXT_W = 230
    MAX_LINES = 6
    PAD_X, PAD_Y, SHADOW = 13, 8, 3

    def __init__(self, accent=None):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.font_ = QFont("Segoe UI", 10)
        self.accent = QColor(theme.valid_accent(accent))
        self.lines = []
        self.tail = 9
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.start_fade_out)
        self.fade = QTimer(self)
        self.fade.timeout.connect(self.fade_step)
        self.fade_dir = 0

    def wrap(self, text, fm):
        words, lines, cur = text.split(), [], ""
        for w in words:
            trial = (cur + " " + w).strip()
            if cur and fm.horizontalAdvance(trial) > self.MAX_TEXT_W:
                lines.append(cur)
                cur = w
            else:
                cur = trial
        if cur:
            lines.append(cur)
        if len(lines) > self.MAX_LINES:
            lines = lines[:self.MAX_LINES]
            lines[-1] = lines[-1].rstrip(" .,") + "…"
        return lines or [""]

    def show_text(self, text, ms=2600):
        try:
            pt = theme.paint(self.accent.name())
            self.font_ = QFont(pt["font"], 9 if pt.get("hard") else 10)    # huruf ikut tema (ukuran dihitung ulang)
        except Exception:
            pass
        fm = QFontMetrics(self.font_)
        self.lines = self.wrap(text, fm)
        self.line_h = fm.lineSpacing()
        self.ascent = fm.ascent()
        tw = max(fm.horizontalAdvance(l) for l in self.lines)
        self.tw = tw
        w = tw + 2 * self.PAD_X + self.SHADOW + 2
        h = len(self.lines) * self.line_h + 2 * self.PAD_Y + self.tail + self.SHADOW + 2
        self.resize(w, h)
        self.fade_dir = 1
        if not self.isVisible():
            self.setWindowOpacity(0.0)
        self.show()
        self.fade.start(16)
        self.timer.start(ms)
        self.update()

    def start_fade_out(self):
        self.fade_dir = -1
        self.fade.start(16)

    def fade_step(self):
        op = self.windowOpacity() + 0.2 * self.fade_dir
        if self.fade_dir > 0 and op >= 1.0:
            self.setWindowOpacity(1.0)
            self.fade.stop()
        elif self.fade_dir < 0 and op <= 0.0:
            self.fade.stop()
            self.hide()
            self.setWindowOpacity(1.0)
        else:
            self.setWindowOpacity(max(0.0, min(1.0, op)))

    def place(self, mascot_rect: QRect, area: QRect):
        x = mascot_rect.center().x() - (self.width() - self.SHADOW) // 2
        y = mascot_rect.top() - self.height() + 4
        x = max(area.left(), min(x, area.right() - self.width()))
        y = max(area.top(), y)
        self.move(x, y)

    def paintEvent(self, _):
        if not self.lines:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        bw = self.tw + 2 * self.PAD_X
        bh = len(self.lines) * self.line_h + 2 * self.PAD_Y
        body = QRect(1, 1, bw, bh)
        pt = theme.paint(self.accent.name())
        cx = body.center().x()

        def shape(dx, dy):
            path = QPainterPath()
            r = pt["radius"]
            path.addRoundedRect(body.translated(dx, dy), r, r)
            path.moveTo(cx - 6 + dx, body.bottom() + dy)
            path.lineTo(cx + dx, body.bottom() + self.tail + dy)
            path.lineTo(cx + 6 + dx, body.bottom() + dy)
            return path.simplified()

        def rgba(s):
            try:
                v = [int(x) for x in s[s.index("(") + 1:s.index(")")].split(",")]
                return QColor(v[0], v[1], v[2], v[3] if len(v) > 3 else 255)
            except Exception:
                return QColor(58, 40, 64, 70)

        p.setPen(Qt.NoPen)
        if pt["glass"]:                                    # bayangan lembut berlapis
            for i, a in ((3, 18), (2, 26), (1, 34)):
                c = rgba(pt["shadow_rgba"]); c.setAlpha(a)
                p.setBrush(c)
                p.drawPath(shape(0, i))
        elif pt.get("glow"):                                # pendar neon berlapis
            for i, a in ((6, 16), (4, 28), (2, 46)):
                c = QColor(pt["accent"]); c.setAlpha(a)
                p.setPen(QPen(c, i * 2)); p.setBrush(Qt.NoBrush)
                p.drawPath(shape(0, 0))
            p.setPen(Qt.NoPen)
        elif pt["shadow_dx"]:
            p.setBrush(rgba(pt["shadow_rgba"]))            # bayangan keras
            p.drawPath(shape(pt["shadow_dx"], pt["shadow_dx"]))
        p.setPen(QPen(QColor(pt["line"]), pt["bw"]))
        fill = QColor(pt["fill"]); fill.setAlpha(pt["fill_a"])
        p.setBrush(fill)
        p.drawPath(shape(0, 0))
        p.setPen(Qt.NoPen)                               # garis aksen warna karakter di sisi atas
        p.setBrush(QColor(pt["accent"]))
        p.drawRoundedRect(QRect(body.left() + 9, body.top() + 3, bw - 18, 3), 1, 1)
        p.setPen(QColor(pt["text"]))
        fnt = QFont(self.font_)
        fnt.setFamily(pt["font"])
        p.setFont(fnt)
        y = body.top() + self.PAD_Y + self.ascent + 2
        for line in self.lines:
            lw = QFontMetrics(self.font_).horizontalAdvance(line)
            p.drawText(body.left() + (bw - lw) // 2, y, line)
            y += self.line_h


# --------------------------------------------------------------------------- mascot
class Mascot(QWidget):
    # state berdurasi tetap: (min, max) detik
    TIMED = {"sit": (5, 9), "wave": (2.6, 2.6), "dance": (4.5, 4.5), "eat": (4.8, 4.8),
             "yawn": (2.4, 2.4), "look": (3.2, 3.2), "pout": (2.6, 2.6)}
    INTERRUPTIBLE = ("sit", "yawn", "look")  # kursor dekat -> penasaran
    AFTER_FLY = ("idle", "hover", "sleep", "jump", "run", "sit", "wave", "dance", "eat", "yawn", "look", "roll", "flip", "walk", "follow")

    def __init__(self, cfg, sprites, start_frac=0.6):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        # Nilai kecepatan di config ditulis untuk scale 3; sesuaikan otomatis dengan scale sebenarnya
        # supaya gerakan tetap proporsional (kecepatan ~ akar scale, lompat/ayunan ~ scale).
        self.m = max(0.2, float(cfg["scale"]) / 3.0)
        cfg = dict(cfg)
        for k in ("walk_speed", "run_speed", "roll_speed", "fly_speed", "follow_speed", "jump_speed"):
            cfg[k] = cfg[k] * math.sqrt(self.m)
        self.cfg = cfg
        self.sprites = sprites
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(sprites.w, sprites.h)
        self.setWindowTitle(cfg["name"])
        self.bubble = Bubble(cfg.get("accent"))
        self.setCursor(Qt.OpenHandCursor)

        self.x = 0.0
        self.y = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.offset_y = 0.0      # lompat/bob visual (tidak mengubah posisi logika)
        self.facing = 1          # 1 = kanan, -1 = kiri
        self.state = "idle"
        self.state_t = 0.0
        self.anim_t = 0.0
        self.wait = 2.0
        self.target = (0.0, 0.0)
        self.after = "idle"      # state setelah FLY selesai
        self.moving = False
        self.cooldown = 0.0
        self.sleep_for = 0.0
        self._key = None
        self._pix = None
        self.fall_bounces = 0
        self.follow_fast = False
        self.jump_launched = False
        self.air_t = 0.0
        self.flip_total = 1.0
        self.click_times = []
        self.chat = None          # ChatWindow, diisi di main()
        self.chatting = False     # True selama jendela chat terbuka
        self.pending = []         # perintah dari chat yang menunggu giliran: [(aksi, sisi)]
        self.obey = False         # True selama menjalankan perintah (kursor dekat tidak mengganggu)
        self.friends = []         # maskot lain, diisi di main()
        self.widgets = None       # WidgetManager, diisi di main()
        self.music = False        # True saat pemutar musik menyala: mascot suka menari
        self.inter = None         # interactions.Interaction yang sedang diikuti
        self.social = {"pose": "idle", "target": None, "speed": 0.0, "face": None}
        self.friend_cd = random.uniform(10, 30)   # jeda sebelum boleh memulai interaksi lagi
        self.social_roll = 0.0
        self.mood = None          # mood_logic.Mood, diisi oleh LifeSystem
        self.life = None          # life.LifeSystem
        self.chaos = None         # chaos.Chaos (mode mengacau desktop)
        self.memory = None        # memory_logic.Memory (catatan aktivitas pengguna)
        self.watcher = None       # watcher.Watcher (pengamat layar)
        self.open_settings = None  # callable pembuka jendela pengaturan (diisi main)
        self.errand = None        # tugas jalan ke suatu tujuan (lihat go_to)
        self._anchors = {}        # cache kotak tubuh per frame untuk aksesori
        self._look = None

        # drag
        self._pressing = False
        self._dragging = False
        self._press_global = QPoint()
        self._press_pos = (0.0, 0.0)
        self._history = []

        self.place_start(start_frac)
        self.set_state("idle")
        self.clock = QElapsedTimer()
        self.clock.start()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(16)

    # ----- geometri
    def area(self) -> QRect:
        screen = QGuiApplication.screenAt(self.frameGeometry().center()) or QGuiApplication.primaryScreen()
        return screen.availableGeometry()

    def ground(self) -> float:
        a = self.area()
        return float(a.bottom() - self.height() + 1)

    def on_ground(self) -> bool:
        return self.y >= self.ground() - 1

    def clamp(self):
        a = self.area()
        self.x = max(a.left(), min(self.x, a.right() - self.width() + 1))
        self.y = max(a.top(), min(self.y, self.ground()))

    def center(self):
        return self.x + self.width() / 2, self.y + self.height() / 2

    def place_start(self, frac=0.6):
        a = self.area()
        self.x = a.left() + a.width() * frac - self.width() / 2
        self.y = self.ground()
        self.move(int(self.x), int(self.y))

    # ----- state
    def set_state(self, s, **kw):
        if self.state == "social" and s != "social" and self.inter is not None:
            self.inter.abort(self)          # keluar paksa (diseret, diklik, diberi perintah...)
        if self.state == "errand" and s != "errand" and self.errand is not None:
            e, self.errand = self.errand, None
            if e.get("abort"):
                e["abort"]()
        self.state = s
        self.state_t = 0.0
        self.anim_t = 0.0
        self.moving = False
        if s in ("idle", "hover"):
            self.wait = random.uniform(self.cfg["idle_min"], self.cfg["idle_max"]) if s == "idle" \
                else random.uniform(self.cfg["hover_min"], self.cfg["hover_max"])
        if s == "sleep":
            self.sleep_for = random.uniform(self.cfg["sleep_min"], self.cfg["sleep_max"])
        if s in self.TIMED:
            self.wait = random.uniform(*self.TIMED[s])
        if s in ("jump", "flip"):
            self.jump_launched = False
        for k, v in kw.items():
            setattr(self, k, v)
        msgs = self.cfg.get("state_messages", {}).get(s)
        if msgs and random.random() < 0.7:
            self.say(random.choice(msgs))

    def say(self, text, ms=2600):
        self.bubble.show_text(text, ms)

    def idle_state(self):
        return "idle" if self.on_ground() else "hover"

    def say_random(self, key, chance=1.0):
        msgs = self.cfg.get(key) or []
        if msgs and random.random() < chance:
            self.say(random.choice(msgs))

    # ----- keputusan acak
    def enter(self, name):
        """Masuk ke aksi `name` (menentukan target dulu untuk walk/run)."""
        if name in ("walk", "run", "roll"):
            a = self.area()
            self.target = (random.uniform(a.left(), a.right() - self.width()), self.ground())
        if name == "fly":
            self.fly_to_air()
        else:
            self.set_state(name)

    # ----- pilihan gerak: melayang atau hanya di bawah
    def can_float(self):
        ctx = getattr(self, "app_ctx", None)
        return float_mode.is_on(ctx.get("settings") if ctx else None)

    def apply_float_mode(self):
        """Dipanggil saat pilihan berubah: bila sekarang hanya boleh di bawah dan sedang di udara, turun dulu."""
        if self.can_float() or self.on_ground():
            return
        if self.state in ("drag", "fall", "land", "social", "errand", "follow"):
            return                                          # keputusan berikutnya / update_follow yang menurunkan
        self.target = (self.x, self.ground())
        self.set_state("fly", after="idle")

    def decide(self):
        if not self.can_float() and not self.on_ground() and self.state not in ("drag", "fall", "land"):
            self.target = (self.x, self.ground())
            self.set_state("fly", after="idle")
            return
        if self.on_ground():
            weights = self.cfg["action_weights"]
            if not self.can_float():
                weights = {k: v for k, v in weights.items() if k != "fly"}
            if self.mood is not None:
                weights = self.mood.adjust(weights, time.localtime().tm_hour)
            if self.music and weights.get("dance", 0) > 0 and random.random() < 0.5:
                self.enter("dance")                      # ada musik: sering menari
                return
            names = list(weights.keys())
            name = random.choices(names, [max(0, weights[n]) for n in names])[0]
            self.enter(name)
        else:
            r = random.random()
            if r < 0.35:
                self.fly_to_air()
            elif r < 0.9:
                self.target = (self.x, self.ground())
                self.set_state("fly", after="idle")
            else:
                self.set_state("wave")

    # ----- perintah dari chat
    def available_actions(self):
        return mc.available_actions(self.cfg["action_weights"], bool(self.friends))

    # ----- lihat layar
    def screen_obj(self):
        return QGuiApplication.screenAt(self.frameGeometry().center()) or QGuiApplication.primaryScreen()

    def look_widgets(self):
        """Semua jendela mascot (termasuk gelembung dan chat) yang disembunyikan sebentar saat screenshot."""
        ws = []
        for m in [self] + list(self.friends):
            ws += [m, m.bubble] + ([m.chat] if m.chat is not None else [])
        return ws

    def look_at_screen(self):
        if self.chat is None:
            self.say("Fitur ngobrol belum aktif.", 2500)
            return
        self.open_chat()
        self.chat.look_screen(self.chat.input.text().strip())

    def alert(self, text):
        """Pemberitahuan (pengingat, pomodoro selesai): bicara lalu melambai."""
        self.say(text, 9000)
        if self.state not in ("drag", "fall", "land", "social") and "wave" in self.available_actions():
            self.queue_commands([("wave", None)])

    def friend_names(self):
        return [f.cfg["name"] for f in self.friends]

    # ----- interaksi dengan maskot lain
    def begin_social(self, inter):
        """Dipanggil Interaction: masuk ke state 'social' dan menunggu perintah gerak darinya."""
        self.inter = inter
        self.social = {"pose": "idle", "target": None, "speed": 0.0, "face": None}
        self.set_state("social")

    def find_friend(self, name=None):
        if name:
            for f in self.friends:
                if f.cfg["name"].lower() == name.lower():
                    return f
        return self.friends[0] if self.friends else None

    def start_social(self, kind=None, forced=False, partner=None):
        """Mulai interaksi dengan teman. kind=None -> pilih acak berbobot. True bila berhasil mulai."""
        weights = self.cfg.get("friend_weights") or DEFAULT_FRIEND_WEIGHTS
        pool = [partner] if partner else random.sample(self.friends, len(self.friends))
        for f in pool:
            kinds = [kind] if kind else [k for k in weights if k in interactions.KINDS and weights[k] > 0]
            kinds = [k for k in kinds if interactions.feasible(k, self, f, forced)]
            if not kinds:
                continue
            k = kind or random.choices(kinds, [weights[x] for x in kinds])[0]
            self.obey = False
            interactions.Interaction(k, self, f)
            return True
        return False

    def social_command(self, name, side, tries):
        """Perintah chat/menu untuk aksi bersama teman. Menunggu teman siap (maks ~36 detik)."""
        friend = self.find_friend(side)
        kind = SOCIAL_KIND[name]
        if friend is None:
            self.obey = False
            self.say("Aku sendirian di sini...", 2500)
            return
        fname = friend.cfg["name"]
        if kind == "wake" and friend.state != "sleep" and friend.inter is None:
            self.obey = False
            self.say(f"{fname} nggak lagi tidur.", 2500)
            return
        if not self.on_ground():                       # turun dulu
            self.pending.insert(0, (name, side, tries))
            self.target = (self.x, self.ground())
            self.set_state("fly", after="idle")
            return
        if self.start_social(kind, forced=True, partner=friend):
            return
        if tries >= 90:
            self.obey = False
            self.say(f"{fname} lagi sibuk.", 2500)
            return
        if tries == 0:
            self.say(f"Tunggu {fname}...", 2000)
        if not friend.on_ground() and friend.state not in ("drag", "fall", "land") and friend.inter is None and tries == 0:
            friend.target = (friend.x, friend.ground())      # minta teman turun
            friend.set_state("fly", after="idle")
        self.pending.insert(0, (name, side, tries + 1))
        self.set_state(self.idle_state())                    # coba lagi ~0,4 detik lagi

    def social_step(self, dt):
        """Menjalankan perintah gerak dari Interaction (pose, target, kecepatan, arah hadap)."""
        sc = self.social
        if sc["target"] is not None and sc["speed"] > 0:
            self.move_toward(sc["target"], sc["speed"], dt)
        elif sc["face"] is not None:
            self.face(sc["face"].x - self.x)

    def queue_commands(self, cmds):
        """Jalankan perintah pertama sekarang, sisanya berurutan setelah aksi sebelumnya selesai."""
        if not cmds:
            return
        self.pending = list(cmds[1:])
        self.perform(*cmds[0])

    def perform(self, name, side=None, tries=0):
        if self.state in ("drag", "fall", "land"):      # tunggu sampai mendarat
            self.pending.insert(0, (name, side, tries))
            return
        self.obey = True
        a = self.area()
        if name in mc.SOCIAL:
            self.social_command(name, side, tries)
        elif name == "fly":
            self.fly_to_air()
        elif name == "sleep":
            self.obey = False
            self.start_sleep()
        elif name == "idle":
            self.set_state(self.idle_state())
            self.wait = 15.0                              # diam agak lama
        elif name == "follow":
            self.start_follow(announce=False)
        elif name == "down":
            if self.on_ground():
                self.set_state("idle")
            else:
                self.target = (self.x, self.ground())
                self.set_state("fly", after="idle")
        elif name in ("walk", "run", "roll"):
            if not self.on_ground():                      # turun dulu, lalu ulangi perintahnya
                self.pending.insert(0, (name, side))
                self.target = (self.x, self.ground())
                self.set_state("fly", after="idle")
            elif side:
                tx = a.left() + 10 if side == "kiri" else a.right() - self.width() - 10
                self.target = (tx, self.ground())
                self.set_state(name)
            else:
                self.enter(name)
        else:
            self.do_action(name)

    def do_action(self, name):
        """Dipanggil dari menu. Aksi darat: turun dulu kalau sedang melayang."""
        if name == "wave" or self.on_ground():
            self.enter(name)
        else:
            self.target = (self.x, self.ground())
            self.set_state("fly", after=name)

    def fly_to_air(self):
        if not self.can_float():
            self.say(float_mode.REFUSE)
            if self.on_ground():
                self.set_state("idle")
            else:
                self.target = (self.x, self.ground())
                self.set_state("fly", after="idle")
            return
        a = self.area()
        tx = random.uniform(a.left(), a.right() - self.width())
        ty = a.top() + a.height() * random.uniform(0.25, 0.6) - self.height() / 2
        self.target = (tx, ty)
        self.set_state("fly", after="hover")

    def start_follow(self, announce=True):
        self.set_state("follow")
        if announce:
            self.say_random("follow_messages")

    def start_sleep(self):
        if self.on_ground():
            self.set_state("sleep")
        else:
            self.target = (self.x, self.ground())
            self.set_state("fly", after="sleep")

    # ----- loop utama
    def tick(self):
        dt = min(self.clock.restart() / 1000.0, 0.1)
        self.state_t += dt
        self.anim_t += dt
        self.cooldown = max(0.0, self.cooldown - dt)
        self.friend_cd = max(0.0, self.friend_cd - dt)
        self.offset_y = 0.0
        self.moving = False

        cur = QCursor.pos()
        cx, cy = self.center()
        dist = math.hypot(cur.x() - cx, cur.y() - cy)
        s = self.state

        if s == "drag":
            pass
        elif s == "fall":
            self.update_fall(dt)
        elif s == "idle" or s == "hover":
            if s == "hover":
                self.offset_y = 4 * self.m * math.sin(self.state_t * 2.5)
            self.check_cursor(dist, cur)
            if self.state == s and self.pending and self.state_t > 0.4:
                self.perform(*self.pending.pop(0))          # perintah berikutnya dari chat
            elif self.state == s and not self.pending and self.state_t > 1.0:
                self.obey = False
            if (self.state == "idle" and self.friends and self.friend_cd <= 0 and not self.pending
                    and not self.obey and not self.chatting and self.state_t > 1.0):
                self.social_roll += dt
                if self.social_roll >= 1.0:                 # undian sekali per detik
                    self.social_roll = 0.0
                    if random.random() < self.cfg["friend_chance"]:
                        self.start_social()
            if self.state == s and not self.pending and self.state_t > self.wait and not self.chatting:
                self.decide()
        elif s in ("walk", "run", "roll"):
            self.move_toward(self.target, self.cfg[s + "_speed"], dt)
            if abs(self.target[0] - self.x) < 3:
                self.set_state("idle")
            else:
                self.check_cursor(dist, cur)
        elif s == "fly":
            self.offset_y = 3 * self.m * math.sin(self.state_t * 4)
            self.move_toward(self.target, self.cfg["fly_speed"], dt)
            if math.hypot(self.target[0] - self.x, self.target[1] - self.y) < 3:
                self.x, self.y = self.target          # tepat di tujuan (mis. tepat menyentuh tanah)
                after = self.after if self.after in self.AFTER_FLY else "idle"
                self.enter(after)
            else:
                self.check_cursor(dist, cur)
        elif s == "social":
            if self.inter is not None and self.inter.a is self:
                self.inter.update(dt)
            if self.state == "social":
                self.social_step(dt)
        elif s == "errand":
            self.update_errand(dt)
        elif s == "follow":
            self.update_follow(dt, cur)
        elif s == "curious":
            self.face(cur.x() - cx)
            if self.state_t > 1.4:
                self.cooldown = self.cfg["interaction_cooldown"]
                if dist < self.cfg["near_distance"] * 1.4 and random.random() < self.cfg["follow_chance"]:
                    self.start_follow()
                else:
                    self.set_state(self.idle_state())
        elif s == "sleep":
            if dist < self.cfg["near_distance"] * 0.8 and self.state_t > 2 and not self.chatting:
                self.say_random("wake_messages")
                self.set_state("curious")
            elif self.state_t > self.sleep_for:
                self.set_state("idle")
        elif s in self.TIMED:
            if s in self.INTERRUPTIBLE:
                self.check_cursor(dist, cur)
            if self.state == s and self.state_t > self.wait:
                if s == "yawn" and self.on_ground() and random.random() < 0.35:
                    self.set_state("sleep")
                else:
                    self.set_state(self.idle_state())
        elif s in ("jump", "flip"):
            self.update_jump(dt)
        elif s == "react":
            hop = abs(math.sin(self.state_t * math.pi * 3)) * 16 * self.m
            self.offset_y = -hop if self.on_ground() else -hop * 0.5
            if self.state_t > 1.0:
                self.set_state(self.idle_state())
        elif s == "land":
            if self.state_t > 0.35:
                self.set_state("idle")

        self.clamp()
        self.apply_frame()
        self.move(int(self.x), int(self.y + self.offset_y))
        if self.bubble.isVisible():
            self.bubble.place(self.frameGeometry(), self.area())

    # ----- tugas jalan ke tujuan (dipakai makan bambu & mini-game)
    def go_to(self, target, pose="walk", speed=None, done=None, abort=None, fail=None, timeout=20.0, air=False):
        """Pergi ke `target` (x di tanah, atau fungsi tanpa argumen yang mengembalikan (x, y) bila air=True).
        done(): dipanggil saat tiba. abort(): bila dibatalkan paksa. fail(): bila kehabisan waktu."""
        self.errand = None                       # buang tugas lama tanpa memanggil abort-nya
        self.set_state("errand")
        self.obey = True
        self.errand = {"target": target, "pose": pose, "speed": speed or self.cfg["walk_speed"], "done": done,
                       "abort": abort, "fail": fail, "t": 0.0, "timeout": timeout, "air": air}

    def update_errand(self, dt):
        e = self.errand
        if e is None:
            self.set_state(self.idle_state())
            return
        e["t"] += dt
        t = e["target"]
        if callable(t):
            tx, ty = t()
            tx -= self.width() / 2.0
            ty -= self.height() / 2.0
            a = self.area()
            tx = max(a.left(), min(tx, a.right() - self.width()))
            ty = max(a.top(), min(ty, self.ground()))
            self.move_toward((tx, ty), e["speed"], dt)
            return                               # tugas "kejar" tidak pernah selesai sendiri kecuali timeout
        a = self.area()
        tx = max(a.left(), min(float(t), a.right() - self.width() + 1))
        if self.on_ground():
            self.move_toward((tx, self.ground()), e["speed"], dt)
        else:
            self.move_toward((tx, self.ground()), max(e["speed"], 220.0), dt)
        if abs(self.x - tx) < 4 and self.on_ground():
            self.errand = None
            self.obey = False
            if e["done"]:
                e["done"]()
            elif self.state == "errand":
                self.set_state(self.idle_state())
        elif e["t"] > e["timeout"]:
            self.errand = None
            self.obey = False
            self.set_state(self.idle_state())
            if e["fail"]:
                e["fail"]()

    def mood_event(self, name):
        if self.mood is not None:
            self.mood.event(name)

    # ----- aksesori
    def refresh_look(self):
        self._key = None          # paksa gambar ulang di apply_frame berikutnya

    def worn(self):
        return tuple(self.mood.worn) if self.mood is not None else ()

    def accessory_rects(self, pose, idx, flipped):
        """[(x, y, w, h, rgba)] aksesori yang dipakai untuk frame ini."""
        worn = self.worn()
        if not worn:
            return []
        key = (pose, idx, flipped)
        if key not in self._anchors:
            img = self.sprites.frames[pose][flipped][idx][0].toImage().convertToFormat(QImage.Format_RGBA8888)
            self._anchors[key] = accessories.body_bbox(bytes(img.constBits()), img.width(), img.height())
        bb = self._anchors[key]
        acc = self.cfg.get("accent") or theme.DEFAULT_ACCENT
        rgb = tuple(int(acc.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) if isinstance(acc, str) and len(acc.lstrip("#")) == 6 else (141, 191, 122)
        out = []
        for item in worn:
            if accessories.visible(item, pose):
                out += accessories.shapes(item, bb, int(self.cfg["scale"]), rgb)
        return out

    # ----- perilaku
    def face(self, dx):
        if abs(dx) > 2:
            self.facing = 1 if dx > 0 else -1

    def move_toward(self, target, speed, dt):
        tx, ty = target
        dx, dy = tx - self.x, ty - self.y
        d = math.hypot(dx, dy)
        if d < 1e-3:
            return
        step = min(speed * dt, d)
        self.x += dx / d * step
        self.y += dy / d * step
        self.face(dx)
        self.moving = True

    def check_cursor(self, dist, cur):
        """Dipanggil saat idle/hover/walk/fly: kursor dekat -> penasaran."""
        if self.cooldown > 0 or self.obey:
            return
        if dist < self.cfg["near_distance"]:
            self.say_random("curious_messages", 0.7)
            self.set_state("curious")

    def update_follow(self, dt, cur):
        cx, cy = self.center()
        side = -1 if cx < cur.x() else 1          # tetap di samping kursor, tidak menutupinya
        tcx = cur.x() + side * (40 + 40 * self.m)
        tcy = cur.y()
        target = (tcx - self.width() / 2, tcy - self.height() / 2)
        a = self.area()
        target = (max(a.left(), min(target[0], a.right() - self.width())),
                  max(a.top(), min(target[1], self.ground())))
        if not self.can_float():
            target = (target[0], self.ground())               # mode darat: ikuti kursor hanya sepanjang bawah layar
        dx, dy = target[0] - self.x, target[1] - self.y
        d = math.hypot(dx, dy)
        self.follow_fast = d > 260
        if d > 6:
            speed = self.cfg["follow_speed"] * min(1.0, d / 120.0 + 0.25)
            step = min(speed * dt, d)
            self.x += dx / d * step
            self.y += dy / d * step
            self.moving = True
        self.face(cur.x() - cx)
        if self.state_t > self.cfg["follow_seconds"]:
            self.cooldown = self.cfg["interaction_cooldown"]
            if self.on_ground():
                self.set_state("idle")
            else:
                self.set_state("hover")
                self.wait = random.uniform(2, 4)

    def update_jump(self, dt):
        if self.state_t < 0.25:      # menunduk dulu
            return
        if not self.jump_launched:
            self.jump_launched = True
            flip = self.state == "flip"
            self.vy = -self.cfg["jump_speed"] * (1.2 if flip else 1.0)
            self.vx = random.choice([-1, 1]) * (random.uniform(70, 140) if flip else random.uniform(30, 90))
            self.flip_total = 2 * abs(self.vy) / self.cfg["gravity"]
            self.air_t = 0.0
            self.face(self.vx)
        self.air_t += dt
        self.vy += self.cfg["gravity"] * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.y >= self.ground():
            self.y = self.ground()
            self.vx = self.vy = 0
            self.set_state("land")

    def update_fall(self, dt):
        self.vy += self.cfg["gravity"] * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        a = self.area()
        left, right = a.left(), a.right() - self.width() + 1
        if self.x < left:
            self.x, self.vx = left, -self.vx * 0.5
        elif self.x > right:
            self.x, self.vx = right, -self.vx * 0.5
        if self.y < a.top():
            self.y, self.vy = a.top(), abs(self.vy) * 0.3
        g = self.ground()
        if self.y >= g:
            self.y = g
            if self.vy > 450 and self.fall_bounces < 2:
                self.vy = -self.vy * 0.35
                self.vx *= 0.7
                self.fall_bounces += 1
            else:
                self.vx = self.vy = 0
                self.fall_bounces = 0
                self.set_state("land")
        elif abs(self.vx) > 20:
            self.face(self.vx)

    # ----- tampilan
    def pose_name(self):
        s = self.state
        if s in ("idle",):
            return "idle"
        if s in ("walk", "run", "roll"):
            return s
        if s in ("fly", "hover"):
            return "float"
        if s == "follow":
            if not self.on_ground():
                return "float"
            if self.moving:
                return "run" if self.follow_fast else "walk"
            return "idle"
        if s in ("jump", "flip"):
            return "land" if self.state_t < 0.25 else s
        if s in self.TIMED:
            return s
        if s == "errand":
            if not self.on_ground():
                return "float"
            return (self.errand or {}).get("pose", "walk") if self.moving else "idle"
        if s == "react":
            return "click"
        if s in ("curious", "drag", "fall", "land", "sleep"):
            return s
        if s == "social":
            return self.social["pose"] if self.social["pose"] in POSES else "idle"
        return "idle"

    def apply_frame(self):
        pose = self.pose_name()
        fps = self.cfg["pose_fps"].get(pose, 4)
        n = self.sprites.count(pose)
        idx = int(self.anim_t * fps) % n
        if pose == "jump":
            idx = 0 if self.vy < 0 else min(1, n - 1)
        elif pose == "flip":  # satu putaran penuh selama di udara
            idx = min(n - 1, int(self.air_t / max(self.flip_total, 0.01) * n))
        flipped = (self.facing == -1) if self.cfg["sprites_face_right"] else (self.facing == 1)
        key = (pose, idx, flipped)
        if key != self._key:
            self._key = key
            pix, region = self.sprites.frames[pose][flipped][idx]
            self._pix = pix
            try:
                self._acc = self.accessory_rects(pose, idx, flipped)
            except Exception:
                self._acc = []
            for (x, y, w, h, _c) in self._acc:      # aksesori ikut bisa diklik & tidak terpotong mask
                region = region.united(QRegion(x, y, w, h))
            self.setMask(region)
            self.update()

    def paintEvent(self, _):
        if self._pix is not None:
            p = QPainter(self)
            p.drawPixmap(0, 0, self._pix)
            for (x, y, w, h, c) in getattr(self, "_acc", ()):
                p.fillRect(x, y, w, h, QColor(*c))

    # ----- mouse
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._pressing = True
            self._dragging = False
            self._press_global = e.globalPosition().toPoint()
            self._press_pos = (self.x, self.y)
            self._history = [(time.monotonic(), self._press_global)]
            self._was_state = self.state

    def mouseMoveEvent(self, e):
        if not self._pressing:
            return
        g = e.globalPosition().toPoint()
        delta = g - self._press_global
        if not self._dragging and (abs(delta.x()) + abs(delta.y())) > 6:
            self._dragging = True
            self.bubble.hide()
            self.setCursor(Qt.ClosedHandCursor)
            self.set_state("drag")
        if self._dragging:
            self.x = self._press_pos[0] + delta.x()
            self.y = self._press_pos[1] + delta.y()
            now = time.monotonic()
            self._history.append((now, g))
            self._history = [h for h in self._history if now - h[0] < 0.12]
            self.clamp()
            self.move(int(self.x), int(self.y))

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton or not self._pressing:
            return
        self._pressing = False
        if self._dragging:
            self._dragging = False
            self.setCursor(Qt.OpenHandCursor)
            vx = vy = 0.0
            if len(self._history) >= 2:
                t0, p0 = self._history[0]
                t1, p1 = self._history[-1]
                if t1 - t0 > 0.01:
                    vx = (p1.x() - p0.x()) / (t1 - t0)
                    vy = (p1.y() - p0.y()) / (t1 - t0)
            lim = 1600
            self.vx = max(-lim, min(lim, vx))
            self.vy = max(-lim, min(lim, vy))
            self.fall_bounces = 0
            self.set_state("fall")
        else:
            self.on_click()

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.on_double_click()

    def on_click(self):
        if self.state in ("fall", "land", "jump", "flip"):
            return
        if self.state == "social":                     # sedang main bersama teman: jangan diganggu
            self.say_random("click_messages")
            return
        now = time.monotonic()
        self.click_times = [t for t in self.click_times if now - t < 3.0] + [now]
        if len(self.click_times) >= self.cfg["pout_clicks"]:
            self.click_times = []
            self.say(self.cfg.get("pout_message", "Jangan diganggu terus!"), 2200)
            self.mood_event("poke")
            self.set_state("pout")
            return
        self.say_random("click_messages")
        self.mood_event("click")
        self.set_state("react")

    def on_double_click(self):
        self.open_chat()

    # ----- chat
    CALM_STATES = ("idle", "hover", "sit", "look", "sleep", "curious")

    def open_chat(self):
        if self.chat is None:
            self.say("Fitur ngobrol belum aktif.", 2500)
            return
        if self.state in ("sleep", "curious", "follow", "social"):
            self.set_state(self.idle_state())
        self.chat.open_near()

    def chat_thinking(self):
        if self.state in self.CALM_STATES:
            self.set_state("look")      # celingak-celinguk = sedang berpikir

    def chat_replied(self, text):
        if self.state in self.CALM_STATES:
            self.set_state("react")
        short = " ".join(text.split())
        short = short if len(short) <= 150 else short[:149].rstrip() + "…"
        self.say(short, min(9000, 2800 + 45 * len(short)))     # makin panjang, makin lama tampil

    def chat_failed(self):
        if self.state in self.CALM_STATES:
            self.set_state("idle" if self.on_ground() else "hover")
        self.say("Hmm, ada masalah...", 2500)

    # ----- menu
    def build_menu(self, parent=None, include_quit=True, include_widgets=True):
        m = QMenu(parent)
        m.setTitle(self.cfg["name"])
        a0 = QAction("💬  Ngobrol...", m)
        a0.triggered.connect(self.open_chat)
        m.addAction(a0)
        a_look = QAction("🖥  Lihat layarku", m)
        a_look.triggered.connect(self.look_at_screen)
        m.addAction(a_look)
        a1 = QAction("👆  Ikuti kursor", m)
        a1.triggered.connect(lambda: self.start_follow())
        a2 = QAction("🕊  Terbang ke tengah layar", m)
        a2.triggered.connect(self.fly_to_air)
        a3 = QAction("😴  Tidur", m)
        a3.triggered.connect(self.start_sleep)
        for a in (a1, a2, a3):
            m.addAction(a)
        # submenu Aksi: hanya aksi yang dimiliki karakter ini (bobot > 0)
        weights = self.cfg["action_weights"]
        sub = m.addMenu("🎬  Aksi")
        for name, label in ACTION_LABELS.items():
            if weights.get(name, 0) > 0:
                act = QAction(label, sub)
                act.triggered.connect(lambda _=False, n=name: self.do_action(n))
                sub.addAction(act)
        if self.friends:
            fsub = m.addMenu("🐼  Main dengan teman")
            for name, label in SOCIAL_LABELS:
                act = QAction(label, fsub)
                act.triggered.connect(lambda _=False, n=name: self.queue_commands([(n, None)]))
                fsub.addAction(act)
        if self.life is not None:
            self.build_life_menu(m)
        if self.chaos is not None:
            self.chaos.build_menu(m, self)
        if include_widgets and self.widgets is not None:
            m.addMenu(build_widget_menu(self.widgets, m))
        a_fl = QAction("☁  Boleh melayang di layar", m)
        a_fl.setCheckable(True)
        a_fl.setChecked(self.can_float())
        a_fl.toggled.connect(lambda on: self.say(float_mode.set_on(
            (getattr(self, "app_ctx", None) or {}).get("settings"), (getattr(self, "app_ctx", None) or {}).get("mascots") or [self], on), 4000))
        m.addAction(a_fl)
        if self.open_settings is not None:
            a_set = QAction("⚙  Pengaturan...", m)
            a_set.triggered.connect(lambda: self.open_settings())
            m.addAction(a_set)
        if include_quit:
            m.addSeparator()
            a4 = QAction("✖  Keluar (semua)", m)
            a4.triggered.connect(QApplication.instance().quit)
            m.addAction(a4)
        return m

    def life_do(self, cmd):
        if self.life is not None:
            self.say(self.life.execute(self, cmd), 5000)

    def build_life_menu(self, m):
        life = self.life
        sub = m.addMenu("💗  Hubungan & permainan")
        st = QAction("📊  Lihat suasana hati", sub)
        st.triggered.connect(lambda: self.say(life.status(self), 7000))
        sub.addAction(st)
        feed = QAction("🎋  Beri bambu", sub)
        feed.triggered.connect(lambda: self.life_do(("feed", None)))
        sub.addAction(feed)
        catch = QAction("⚽  Main tangkap bola", sub)
        catch.triggered.connect(lambda: self.life_do(("game", ("catch", None))))
        sub.addAction(catch)
        if self.friends:
            race = sub.addMenu("🏁  Balapan")
            for label, pick in [("Tanpa taruhan", None)] + [(f"Jagokan {n}", n.lower()) for n in [self.cfg["name"]] + self.friend_names()]:
                a = QAction(label, race)
                a.triggered.connect(lambda _=False, p=pick: self.life_do(("game", ("race", p))))
                race.addAction(a)
        stop = QAction("⏹  Hentikan permainan", sub)
        stop.triggered.connect(lambda: life.stop_game(False))
        sub.addAction(stop)
        asub = m.addMenu("👒  Aksesori")

        def fill():
            asub.clear()
            worn = self.worn()
            for item, label in accessories.ITEMS.items():
                a = QAction(("✔  " if item in worn else "     ") + label, asub)
                a.triggered.connect(lambda _=False, i=item, on=(item not in worn): self.life_do(("dress", (i, on))))
                asub.addAction(a)
            asub.addSeparator()
            off = QAction("Lepas semua", asub)
            off.triggered.connect(lambda: self.life_do(("dress", ("all", False))))
            asub.addAction(off)
        fill()
        asub.aboutToShow.connect(fill)

    def contextMenuEvent(self, e):
        self._menu = self.build_menu(self)
        self._menu.popup(e.globalPos())


def build_widget_menu(mgr, parent=None):
    """Submenu '🧩 Widget': klik untuk membuka/menutup tiap widget."""
    menu = QMenu("🧩  Widget", parent)
    for key, label in mgr.entries():
        act = QAction(label, menu)
        act.triggered.connect(lambda _=False, k=key: mgr.toggle(k))
        menu.addAction(act)
    menu.addSeparator()
    shrink = QAction("🔵  Kecilkan semua jadi ikon", menu)
    shrink.triggered.connect(mgr.collapse_all)
    menu.addAction(shrink)
    grow = QAction("📖  Bentangkan semua", menu)
    grow.triggered.connect(mgr.expand_all)
    menu.addAction(grow)
    close_all = QAction("Tutup semua widget", menu)
    close_all.triggered.connect(mgr.close_all)
    menu.addAction(close_all)
    return menu


UI_STATE = os.path.join(BASE, "ui_state.json")


def hint_seen():
    try:
        with open(UI_STATE, "r", encoding="utf-8") as f:
            return bool(json.load(f).get("hint_seen"))
    except Exception:
        return False


def UiControl_safe(settings, apply):
    """Kendali tema; kegagalan apa pun jatuh ke tampilan bawaan, bukan menutup aplikasi."""
    import ui_control
    try:
        return ui_control.UiControl(settings, apply)
    except Exception:
        return ui_control.UiControl(None, apply)


def mark_hint_seen():
    try:
        with open(UI_STATE, "w", encoding="utf-8") as f:
            json.dump({"hint_seen": True}, f)
    except Exception:
        pass


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    import ui_apply
    settings = AppSettings(os.path.join(BASE, "app_settings.json"))     # dibuat paling awal: tema harus siap sebelum jendela mana pun dibuat
    ui_ctl = UiControl_safe(settings, ui_apply.apply_all)
    app.setStyleSheet(theme.global_qss())
    dirs = discover_characters()
    if not dirs:
        print(f"Tidak ada karakter. Buat folder characters/<nama>/sprites di {BASE}")
        sys.exit(1)

    client = ChatClient(os.path.join(BASE, "chat_settings.json"))
    mascots = []
    for i, d in enumerate(dirs):
        cfg = load_config(os.path.join(d, "config.json"), os.path.basename(d).capitalize())
        try:
            sprites = SpriteSet(os.path.join(d, cfg["sprite_dir"]), int(cfg["scale"]))
        except Exception as e:
            print(f"Karakter '{os.path.basename(d)}' dilewati: {e}")
            continue
        m = Mascot(cfg, sprites, start_frac=(i + 1) / (len(dirs) + 1))
        m.chat = ChatWindow(m, client)
        m.show()
        QTimer.singleShot(400 * i + 200, lambda m=m: m.say(f"Halo, aku {m.cfg['name']}!", 2500))
        mascots.append(m)
    if not mascots:
        sys.exit(1)
    for m in mascots:
        m.friends = [o for o in mascots if o is not m]
    mgr = widget_manager.WidgetManager(mascots, os.path.join(BASE, "widgets_state.json"))
    for m in mascots:
        m.widgets = mgr
    mgr.restore()
    life = chaos = None
    if LifeSystem is not None:
        try:
            life = LifeSystem(mascots, BASE)
            app.aboutToQuit.connect(life.save)
        except Exception:
            crashlog.log_current("LifeSystem")
            life = None
            for m in mascots:
                m.mood = m.life = None
    if Chaos is not None:
        try:
            chaos = Chaos(mascots, BASE)
            for m in mascots:
                m.chaos = chaos
            app.aboutToQuit.connect(lambda: chaos.stop("keluar"))
        except Exception:
            crashlog.log_current("Chaos")
            chaos = None

    if life is not None:
        life.settings = settings
    memory = watcher = None
    try:
        import desk_win
        import memory_logic
        from activity import idle_seconds
        from watcher import Watcher
        memory = memory_logic.Memory(os.path.join(BASE, "memory.json"), int(settings.get("memory_days")))
        memory.prune()
        for m in mascots:
            m.memory = memory
        own = {"python.exe", "pythonw.exe", "py.exe", os.path.basename(sys.executable).lower()}

        def target_window():
            fg = desk_win.describe(desk_win.foreground_hwnd())
            return memory_logic.pick_target_window(fg, desk_win.windows_topdown, own)

        def extra_hide():
            import settings_window
            w = settings_window._instance
            return [w] if w is not None and w.isVisible() else []

        watcher = Watcher(mascots, settings, memory, client, idle_seconds, target_window)
        watcher.extra_hide = extra_hide
        for m in mascots:
            m.watcher = watcher
    except Exception:
        crashlog.log_current("Watcher")
    camera = None
    camera_error = ""
    try:
        from camera_controller import CameraController
        camera = CameraController(BASE)
        if life is not None:
            life.camera = camera
        app.aboutToQuit.connect(camera.stop)
    except Exception as e:
        camera_error = f"{type(e).__name__}: {e}"
        crashlog.log_current("Camera")
    lyrics = None
    try:
        from lyrics_service import LyricsService
        lyrics = LyricsService(BASE, settings, mascots, mgr)
    except Exception:
        crashlog.log_current("Lirik")
    ctx = {"ui": ui_ctl, "camera": camera, "camera_error": camera_error, "watcher": watcher, "memory": memory, "mascots": mascots, "mgr": mgr, "life": life, "chaos": chaos, "client": client,
           "settings": settings, "base": BASE, "ask_key": ask_api_key, "lyrics": lyrics}

    def open_settings():
        try:
            from settings_window import show_settings
            show_settings(ctx)
        except Exception:
            crashlog.log_current("settings")
            crashlog.fatal_box("Pengaturan", "Jendela pengaturan gagal dibuka. Lihat error.log.")

    for m in mascots:
        m.open_settings = open_settings
        m.app_ctx = ctx                         # dipakai chat untuk mengatur semua pengaturan lewat perintah

    # petunjuk singkat hanya untuk pertama kali dijalankan
    if not hint_seen():
        QTimer.singleShot(3300, lambda: mascots[0].say("Klik ganda aku untuk ngobrol, seret untuk memindahkan, klik kanan untuk menu!", 6500))
        mark_hint_seen()

    # satu ikon tray, satu submenu per karakter
    tray = QSystemTrayIcon(QIcon(mascots[0].sprites.frames["idle"][False][0][0]), app)
    tray.setToolTip(" & ".join(m.cfg["name"] for m in mascots) + "\nKlik dua kali: sembunyikan/tampilkan")
    tray_menu = QMenu()
    subs = []
    for m in mascots:
        sub = m.build_menu(tray_menu, include_quit=False, include_widgets=False)
        sub.setTitle("🐼  " + m.cfg["name"])
        tray_menu.addMenu(sub)
        subs.append(sub)
    widget_menu = build_widget_menu(mgr, tray_menu)
    tray_menu.addMenu(widget_menu)
    tray_menu.addSeparator()
    state = {"shown": True}

    def toggle_all():
        state["shown"] = not state["shown"]
        for m in mascots:
            m.setVisible(state["shown"])
            if not state["shown"]:
                m.bubble.hide()
        hide_act.setText("👁  Tampilkan semua" if not state["shown"] else "🙈  Sembunyikan semua")

    hide_act = QAction("🙈  Sembunyikan semua", tray_menu)
    hide_act.triggered.connect(toggle_all)
    tray_menu.addAction(hide_act)
    tray.activated.connect(lambda reason: toggle_all() if reason == QSystemTrayIcon.DoubleClick else None)
    set_act = QAction("⚙  Pengaturan...", tray_menu)
    set_act.triggered.connect(open_settings)
    tray_menu.addAction(set_act)
    key_act = QAction("🔑  Pengaturan API key chat...", tray_menu)
    key_act.triggered.connect(lambda: ask_api_key(client))
    tray_menu.addAction(key_act)
    quit_act = QAction("✖  Keluar", tray_menu)
    quit_act.triggered.connect(app.quit)
    tray_menu.addAction(quit_act)
    tray.setContextMenu(tray_menu)
    tray.show()
    app._keep = (mascots, tray, tray_menu, subs, widget_menu, mgr, quit_act, key_act, set_act, hide_act, client, life, chaos, settings, memory, watcher, camera, ctx, open_settings)  # cegah di-garbage-collect

    sys.exit(app.exec())


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except BaseException:
        import traceback
        crashlog.log_current("main")
        crashlog.fatal_box("Maskot gagal dijalankan",
                           "Terjadi galat saat memulai.\nRinciannya ada di file error.log di folder aplikasi.\n\n"
                           + traceback.format_exc()[-600:])
        raise
