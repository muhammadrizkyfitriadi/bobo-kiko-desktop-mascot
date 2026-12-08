"""Mode 'mengacau desktop': maskot beraksi langsung di aplikasi (mengetik, membuka folder, menggambar).
MATI secara bawaan, butuh persetujuan, dan dibatasi aturan keras di desk_rules.py (tanpa hapus/tutup/kombinasi tombol)."""
import json
import os
import random
import threading

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QAction, QGuiApplication
from PySide6.QtWidgets import QMessageBox

import activity
import desk_rules as dr
import desk_win
import props

CONSENT_VERSION = 2
CONSENT_TEXT = (
    "Mode mengacau membuat Bobo & Kiko menggerakkan mouse dan keyboard-mu SENDIRI, langsung di layar.\n\n"
    "Yang boleh mereka lakukan (hanya itu):\n"
    "• Mengetik kalimat pendek di Notepad / WordPad / Word / OneNote\n"
    "• Membuka FOLDER (bukan file) di File Explorer\n"
    "• Menggambar coretan di Paint / Whiteboard / Krita\n"
    "• Menggulir halaman (turun lalu naik lagi ke posisi awal) di Explorer, editor, PDF, dan browser\n"
    "• Menari dengan kursor (TANPA klik) dan menggoyang jendela sedikit lalu mengembalikannya\n"
    "• Mencoret layar dengan lapisan transparan milik maskot (tidak menyentuh aplikasi apa pun)\n\n"
    "Yang TIDAK PERNAH mereka lakukan: menghapus apa pun, Backspace/Delete/Enter, tombol kombinasi (Ctrl/Alt/Win), klik kanan, "
    "menutup jendela atau tab, atau beraksi di dialog, terminal, pengelola sandi, dan pengaturan sistem.\n\n"
    "Kamu bisa menghentikannya kapan saja: tekan Esc, geser mouse, atau matikan lewat menu. "
    "Teks yang diketik / coretan yang digambar tetap tertinggal di dokumenmu, jadi hapus sendiri bila tak suka.\n\n"
    "Aktifkan mode mengacau?")

DEFAULT_STATE = {"enabled": False, "modes": {k: True for k in dr.MODES}, "consent": CONSENT_VERSION,
                 "interval_min": 40, "interval_max": 110}

DEFAULT_LINES = {
    "start_type": ["Aku mau nulis juga ah!", "Pinjam keyboardnya ya~"],
    "start_draw": ["Aku mau gambar!", "Kanvas kosong? Sini kuhias!"],
    "start_folder": ["Folder apa ini ya? Kubuka!", "Penasaran, kubuka folder ini~"],
    "start_scroll": ["Kugulir dikit ya, penasaran isinya!", "Scroll scroll scroll~"],
    "start_cursor": ["Kursornya kupinjam sebentar!", "Ikuti kursornya, hihi!"],
    "start_shake": ["Gempa kecil! Goyang goyang!", "Jendelanya kugoyang dikit ya~"],
    "start_overlay": ["Aku coret-coret layarnya, nanti hilang kok!", "Lihat gambarku di layar!"],
    "done": ["Selesai! Bagus kan?", "Hehe, sudah ya!"],
    "abort_user": ["Oke oke, aku berhenti!", "Iya iya, mundur deh."],
    "abort_other": ["Eh, batal. Ada yang berubah."],
    "none": ["Aku nggak bisa iseng di sini. Buka Notepad, Paint, atau folder dulu ya!"],
    "off": ["Siap, mode usil dimatikan."],
}


def _line(m, key):
    pool = (m.cfg.get("chaos_lines") or {}).get(key) or DEFAULT_LINES.get(key) or [""]
    return random.choice(pool)


class Chaos(QObject):
    folders_found = Signal(object, object, object)       # info, items, actor (hasil pencarian di thread)

    def __init__(self, mascots, base_dir, win=None, backend=None):
        super().__init__()
        self.mascots = mascots
        self.path = os.path.join(base_dir, "chaos_state.json")
        self.win = win or desk_win
        self.backend = backend or (desk_win.Backend() if desk_win.IS_WIN else None)
        self.state = json.loads(json.dumps(DEFAULT_STATE))
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                # kemampuan bertambah sejak persetujuan lama -> wajib setuju ulang
                self.state["enabled"] = bool(d.get("enabled", False)) and int(d.get("consent", 1)) >= CONSENT_VERSION
                for k in dr.MODES:
                    self.state["modes"][k] = bool((d.get("modes") or {}).get(k, True))
                for k in ("interval_min", "interval_max"):
                    if isinstance(d.get(k), (int, float)) and d[k] >= 15:
                        self.state[k] = float(d[k])
        except Exception:
            pass
        self.run = None
        self.actor = None
        self.pending_start = False
        self.ov = None
        self.overlay_win = None
        self.ov_timer = QTimer()
        self.ov_timer.timeout.connect(self.ov_step)
        self.countdown = random.uniform(self.state["interval_min"], self.state["interval_max"])
        self.timer = QTimer()
        self.timer.timeout.connect(self.on_tick)
        self.timer.start(1000)
        self.exec_timer = QTimer()
        self.exec_timer.timeout.connect(self.exec_step)
        self.folders_found.connect(self._on_folders)

    # ----- pengaturan
    def save(self):
        try:
            self.state["consent"] = CONSENT_VERSION if self.state["enabled"] else self.state.get("consent", CONSENT_VERSION)
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.state, f, indent=1)
            os.replace(tmp, self.path)
        except Exception:
            pass

    @property
    def enabled(self):
        return bool(self.state["enabled"])

    def enabled_modes(self):
        return tuple(k for k in dr.MODES if self.state["modes"].get(k))

    def ask_consent(self):
        r = QMessageBox.question(None, "Mode mengacau desktop", CONSENT_TEXT, QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        return r == QMessageBox.Yes

    def set_enabled(self, on, ask=True):
        if on and not self.enabled:
            if not self.win.IS_WIN:
                return "Mode mengacau hanya bekerja di Windows."
            if ask and not self.ask_consent():
                return "Oke, mode mengacau tetap mati."
        if not on:
            self.stop("dimatikan")
        self.state["enabled"] = bool(on)
        self.save()
        self.countdown = random.uniform(self.state["interval_min"], self.state["interval_max"])
        return "Mode mengacau AKTIF. Esc atau geser mouse untuk menghentikan kapan saja. 🌀" if on else "Mode mengacau dimatikan. ✋"

    def set_mode(self, mode, on):
        if mode in dr.MODES:
            self.state["modes"][mode] = bool(on)
            self.save()

    def set_intervals(self, lo, hi):
        lo = max(15.0, float(lo))
        hi = max(lo, float(hi))
        self.state["interval_min"], self.state["interval_max"] = lo, hi
        self.countdown = min(self.countdown, hi)
        self.save()

    def toggle_mode(self, mode):
        self.state["modes"][mode] = not self.state["modes"].get(mode, True)
        self.save()

    # ----- perintah chat
    def execute(self, arg):
        if arg == "on":
            return self.set_enabled(True)
        if arg == "off":
            return self.set_enabled(False)
        if arg == "stop":
            self.stop("dihentikan")
            return "Dihentikan."
        return self.act_now()

    # ----- jadwal
    def busy_elsewhere(self):
        life = getattr(self.mascots[0], "life", None) if self.mascots else None
        return bool(life and life.game) or any(m.chatting for m in self.mascots)

    def busy(self):
        return self.run is not None or self.pending_start or self.ov is not None

    def on_tick(self):
        if not self.enabled or self.busy():
            return
        life = getattr(self.mascots[0], "life", None) if self.mascots else None
        self.countdown -= max(1.0, min(2.5, life.chaos_multiplier())) if life is not None else 1.0   # maskot kesal -> lebih sering
        if self.countdown > 0:
            return
        self.countdown = random.uniform(self.state["interval_min"], self.state["interval_max"])
        self.try_auto()

    def try_auto(self):
        """Mode otomatis: hanya saat pengguna diam sebentar (tidak sedang mengetik); aksi jendela hanya di jendela AKTIF."""
        if self.busy() or self.busy_elsewhere() or self.backend is None:
            return
        idle = activity.idle_seconds()
        if idle is None or idle < 4.0:
            return
        modes = self.enabled_modes()
        if "overlay" in modes and random.random() < 0.2:
            self.start_overlay()
            return
        info = self.win.describe(self.win.foreground_hwnd())
        if not info or info["minimized"]:
            return
        mode = dr.choose_mode(dr.eligible(info["exe"], info["title"], info["cls"], modes, zoomed=info.get("zoomed", False)))
        if mode:
            self.begin(info, mode)

    def act_now(self):
        """Dari menu/chat: cari jendela yang cocok paling atas, bawa ke depan, lalu beraksi."""
        if not self.enabled:
            return "Mode mengacau belum diaktifkan. Aktifkan dulu lewat menu 🌀 atau ketik 'aktifkan mode mengacau'."
        if self.busy():
            return "Aku masih sibuk iseng!"
        if self.busy_elsewhere():
            return "Selesaikan permainan/chat dulu ya."
        modes = self.enabled_modes()
        for info in self.win.windows_topdown():
            if info["minimized"]:
                continue
            mode = dr.choose_mode(dr.eligible(info["exe"], info["title"], info["cls"], modes, zoomed=info.get("zoomed", False)))
            if mode:
                if self.win.foreground_hwnd() != info["hwnd"] and not self.win.bring_to_front(info["hwnd"]):
                    continue
                self.begin(info, mode)
                return f"Beraksi: {dr.MODE_LABEL[mode].lower()} di “{info['title'][:40]}” ✨"
        if "overlay" in modes and self.start_overlay():
            return "Tidak ada jendela yang cocok, jadi aku mencoret layar saja! 🎨"
        return "Tidak ada jendela yang cocok. Buka Notepad, Paint, atau folder di File Explorer dulu."

    # ----- memulai
    def pick_actor(self):
        free = [m for m in self.mascots if m.state not in ("drag", "fall") and not m.chatting]
        if not free:
            return None
        try:                                           # yang paling kesal lebih mungkin jadi pelaku
            return random.choices(free, [1.0 + 2.0 * m.mood.temper() for m in free])[0]
        except Exception:
            return random.choice(free)

    def begin(self, info, mode):
        actor = self.pick_actor()
        if actor is None:
            return
        self.actor = actor
        self.pending_start = True
        if mode == "folder":
            threading.Thread(target=lambda: self.folders_found.emit(info, self.win.explorer_items(info["hwnd"]), actor), daemon=True).start()
            return
        self._launch(info, mode, actor, None)

    def _on_folders(self, info, items, actor):
        if not self.pending_start:
            return
        pick = dr.pick_folder(items, info["rect"])
        if pick is None:
            self.pending_start = False
            actor.say(_line(actor, "none"), 5000)
            self.actor = None
            return
        self._launch(info, "folder", actor, pick[1])

    def _launch(self, info, mode, actor, folder_rect):
        text = dr.pick_text(actor.cfg.get("chaos_texts"), actor.cfg["name"]) if mode == "type" else ""
        plan = dr.build_plan(mode, text=text, win_rect=info["rect"], folder_rect=folder_rect)
        if not plan:
            self.pending_start = False
            self.actor = None
            actor.say(_line(actor, "none"), 5000)
            return
        guard = dr.guard_for(mode, info["rect"], folder_rect)
        tp = dr.target_point(mode, plan) or ((info["rect"][0] + info["rect"][2]) // 2, info["rect"][1] + 120)
        dpr = QGuiApplication.primaryScreen().devicePixelRatio() or 1.0
        lx, ly = tp[0] / dpr, tp[1] / dpr
        actor.say(_line(actor, "start_" + mode), 3000)
        actor.go_to(lambda: (lx + 70, ly - 30), pose="float", speed=260, air=True, timeout=60.0, abort=lambda: self.stop("maskot diganggu"))
        self._pending = (plan, guard, info["hwnd"], mode)
        QTimer.singleShot(1500, self._go)

    def _go(self):
        if not self.pending_start or getattr(self, "_pending", None) is None:
            return
        plan, guard, hwnd, mode = self._pending
        self._pending = None
        self.pending_start = False
        if self.backend.user_holding_mouse() if hasattr(self.backend, "user_holding_mouse") else False:
            self.stop("mouse sedang dipegang")
            return
        self.run = dr.Executor(plan, self.backend, guard, hwnd)
        self.mode = mode
        self.exec_timer.start(16)

    # ----- jalan & berhenti
    def exec_step(self):
        r = self.run
        if r is None:
            self.exec_timer.stop()
            return
        st = r.tick()
        if st == "running":
            return
        self.exec_timer.stop()
        self.run = None
        actor, self.actor = self.actor, None
        if actor is not None:
            actor.errand = None
            actor.obey = False
            actor.set_state(actor.idle_state())
            if st == "done":
                actor.say(_line(actor, "done"), 3500)
                if actor.mood is not None:
                    actor.mood.event("game")
            else:
                user = ("Esc" in r.reason) or ("mouse" in r.reason)
                actor.say(_line(actor, "abort_user" if user else "abort_other"), 3500)

    def stop(self, reason="dihentikan"):
        """Hentikan seketika (menu, mati, keluar aplikasi)."""
        self.pending_start = False
        self._pending = None
        self._end_overlay()
        if self.run is not None:
            self.run.cancel(reason)
            self.exec_timer.stop()
            self.run = None
        actor, self.actor = self.actor, None
        if actor is not None and actor.state == "errand":
            actor.errand = None
            actor.obey = False
            actor.set_state(actor.idle_state())

    # ----- overlay: coretan transparan milik maskot (tidak menyentuh aplikasi lain)
    def start_overlay(self):
        actor = self.pick_actor()
        if actor is None or self.ov is not None:
            return False
        area = QGuiApplication.primaryScreen().availableGeometry()
        kind, strokes = dr.overlay_strokes((area.left(), area.top(), area.right(), area.bottom()))
        strokes = [st for st in strokes if len(st) > 1]
        if not strokes:
            return False
        self.actor = actor
        self.overlay_win = props.Overlay(actor.cfg.get("accent") or "#ff8fb3")
        self.overlay_win.show()
        self.ov = {"strokes": strokes, "si": 0, "pi": 0, "acc": 0.0, "phase": "draw", "t": 0.0, "last": strokes[0][0]}
        self.overlay_win.new_stroke()
        actor.say(_line(actor, "start_overlay"), 3000)
        actor.go_to(lambda: self.ov["last"] if self.ov else (0, 0), pose="float", speed=420, air=True, timeout=90.0,
                    abort=lambda: self.stop("maskot diganggu"))
        self.ov_timer.start(16)
        return True

    def ov_step(self):
        ov = self.ov
        if ov is None:
            self.ov_timer.stop()
            return
        dt = 0.016
        if self.backend is not None and self.backend.esc_pressed():
            actor = self.actor
            self._end_overlay()
            if actor is not None:
                self._release_actor(actor)
                actor.say(_line(actor, "abort_user"), 3500)
            return
        if ov["phase"] == "draw":
            ov["acc"] += 420.0 * dt / 8.0                  # titik per tick (jarak titik ~8 px)
            while ov["acc"] >= 1.0 and ov["phase"] == "draw":
                ov["acc"] -= 1.0
                st = ov["strokes"][ov["si"]]
                if ov["pi"] < len(st):
                    x, y = st[ov["pi"]]
                    self.overlay_win.add_point(x, y)
                    ov["last"] = (x, y)
                    ov["pi"] += 1
                else:
                    ov["si"] += 1
                    ov["pi"] = 0
                    if ov["si"] >= len(ov["strokes"]):
                        ov["phase"], ov["t"] = "hold", 0.0
                    else:
                        self.overlay_win.new_stroke()
        elif ov["phase"] == "hold":
            ov["t"] += dt
            if ov["t"] >= 2.5:
                ov["phase"], ov["t"] = "fade", 0.0
        else:
            ov["t"] += dt
            self.overlay_win.set_alpha(1.0 - ov["t"] / 1.5)
            if ov["t"] >= 1.5:
                actor = self.actor
                self._end_overlay()
                if actor is not None:
                    self._release_actor(actor)
                    actor.say(_line(actor, "done"), 3500)
                    if actor.mood is not None:
                        actor.mood.event("game")

    def _end_overlay(self):
        self.ov = None
        self.ov_timer.stop()
        if self.overlay_win is not None:
            self.overlay_win.hide()
            self.overlay_win.deleteLater()
            self.overlay_win = None

    def _release_actor(self, actor):
        if self.actor is actor:
            self.actor = None
        actor.errand = None
        actor.obey = False
        actor.set_state(actor.idle_state())

    # ----- menu
    def build_menu(self, menu, mascot):
        from PySide6.QtWidgets import QMenu                       # noqa: F401 (stub-friendly)
        sub = menu.addMenu("🌀  Mode mengacau")

        def fill():
            sub.clear()
            on = self.enabled
            t = QAction(("✅  Aktif (klik untuk mematikan)" if on else "☐  Izinkan mengacau desktop..."), sub)
            t.triggered.connect(lambda: mascot.say(self.set_enabled(not self.enabled), 6000))
            sub.addAction(t)
            kinds = sub.addMenu("Jenis aksi")
            for k in dr.MODES:
                a = QAction(("✔  " if self.state["modes"].get(k) else "     ") + dr.MODE_LABEL[k], kinds)
                a.triggered.connect(lambda _=False, k=k: self.toggle_mode(k))
                kinds.addAction(a)
            now = QAction("▶  Beraksi sekarang", sub)
            now.triggered.connect(lambda: mascot.say(self.act_now(), 6000))
            sub.addAction(now)
            stop = QAction("⏹  Hentikan sekarang", sub)
            stop.triggered.connect(lambda: self.stop("dihentikan lewat menu"))
            sub.addAction(stop)
        fill()
        sub.aboutToShow.connect(fill)
