"""Pengendali fitur kamera: menyimpan konfigurasi, memasang paket/model, mengatur mesin & pintasan global."""
import importlib
import os
import threading

from PySide6.QtCore import QObject, Signal

import camera_config as cc
import camera_devices
import camera_hints
import camera_models
import pkg_installer
from camera_engine import CameraEngine
from hotkey import GlobalHotkey


class CameraController(QObject):
    log = Signal(str)
    progress = Signal(int)
    changed = Signal()              # status berubah (jalan/berhenti/efek/paket/model)
    preview = Signal(object)
    hot = Signal()                  # pintasan global ditekan (dipancarkan dari thread lain)

    def __init__(self, base):
        super().__init__()
        self.base = base
        self.path = os.path.join(base, "camera_settings.json")
        self.cfg = cc.load(self.path)
        self.engine = CameraEngine()
        self.hotkey = GlobalHotkey()
        self.busy = False
        self._names = None
        self.engine.status.connect(self.log.emit)
        self.engine.error.connect(self._on_error)
        self.engine.stopped.connect(self._on_stopped)
        self.engine.preview.connect(self.preview.emit)
        self.engine.fired.connect(lambda g: self.log.emit(f"Gestur terdeteksi: {g}"))
        self.hot.connect(self.toggle_effects)

    # ----- keadaan
    def running(self):
        return self.engine.running()

    def effects_on(self):
        return bool(self.engine.effects)

    def missing_packages(self):
        return pkg_installer.missing()

    def has_model(self):
        return camera_models.have_model(self.base)

    def has_face_model(self):
        return camera_models.have_model(self.base, "face")

    def face_sprites(self):
        """Sprite aksesori terpilih ({} bila Pillow/model wajah belum ada atau aksesori mati)."""
        f = self.cfg["face"]
        if not (f["on"] and f["items"] and self.has_face_model()):
            return {}
        try:
            import face_sprites
            return face_sprites.build(f["items"])
        except Exception as e:
            self.log.emit(f"Aksesori wajah tidak bisa dibuat: {e}")
            return {}

    def buddy_sprites(self):
        b = self.cfg["buddy"]
        if not b["on"]:
            return {}
        try:
            import buddy_sprites
            return buddy_sprites.build(self.base, b["who"])
        except Exception as e:
            self.log.emit(f"Maskot di video tidak bisa dimuat: {e}")
            return {}

    def face_model_path(self):
        return camera_models.model_path(self.base, "face") if self.has_face_model() else None

    # ----- nama & uji kamera
    def camera_names(self, refresh=False):
        if self._names is None or refresh:
            self._names = camera_devices.names()
        return self._names

    def source_name(self):
        names = self.camera_names()
        i = self.cfg["camera_index"]
        return names[i] if i < len(names) else ""

    def probe_camera(self, index=None):
        i = self.cfg["camera_index"] if index is None else int(index)
        if self.running() and i == self.cfg["camera_index"]:
            self.log.emit(f"Kamera {i} sedang dipakai aplikasi ini (hentikan dulu bila ingin menguji ulang).")
            return False

        def work():
            self.log.emit(camera_devices.probe(i)[3])
        return self._bg(work)

    def retry_vcam(self):
        if self.engine.retry_vcam():
            self.log.emit("Mencoba membuat kamera virtual lagi...")
            return True
        self.log.emit("Mulai kamera dulu, baru coba kamera virtual.")
        return False

    def status_text(self):
        miss = self.missing_packages()
        parts = ["Paket: " + ("lengkap ✔" if not miss else "belum terpasang (" + ", ".join(miss) + ")"),
                 "Model tangan: " + ("siap ✔" if self.has_model() else "belum diunduh"),
                 "Model wajah: " + ("siap ✔" if self.has_face_model() else "belum diunduh")]
        if self.running():
            src = self.source_name() or f"Kamera {self.cfg['camera_index']}"
            out = self.engine.vcam_name or "tidak ada (hanya pratinjau)"
            parts.append(f"Kamera: AKTIF 🎥 (efek {'ON' if self.effects_on() else 'OFF'}, ±{self.engine.fps_now:.0f} fps) · Sumber: {src} → Keluaran: {out}")
        else:
            parts.append("Kamera: berhenti")
        return " · ".join(parts)

    # ----- pemasangan (thread terpisah, tidak membekukan UI)
    def _bg(self, fn):
        if self.busy:
            self.log.emit("Masih ada proses lain berjalan, tunggu sebentar.")
            return False
        self.busy = True
        self.changed.emit()

        def run():
            try:
                fn()
            finally:
                self.busy = False
                self.changed.emit()
        threading.Thread(target=run, daemon=True).start()
        return True

    def install_packages(self):
        def work():
            self.log.emit("Memasang paket kamera (opencv, mediapipe, pyvirtualcam)... ini bisa beberapa menit.")
            ok, msg = pkg_installer.install()
            importlib.invalidate_caches()
            self.log.emit(("✔ " if ok else "✖ ") + msg)
        return self._bg(work)

    def download_model(self):
        def work():
            for kind, label in (("hand", "tangan (±8 MB)"), ("face", "wajah (±0,2 MB)")):
                if camera_models.have_model(self.base, kind):
                    continue
                self.log.emit(f"Mengunduh model {label}...")
                ok, msg = camera_models.download(self.base, self.progress.emit, kind=kind)
                self.log.emit(("✔ " if ok else "✖ ") + msg)
        return self._bg(work)

    # ----- jalan / berhenti
    def start(self, show_preview=False):
        if self.running():
            return True
        miss = self.missing_packages()
        if miss:
            self.log.emit("Pasang paket kamera dulu (tombol 'Pasang paket kamera').")
            return False
        if not self.has_model():
            self.log.emit("Unduh model tangan dulu (tombol 'Unduh model tangan').")
            return False
        src = self.source_name()
        if src and camera_hints.is_virtual_name(src):
            self.log.emit(f"✖ '{src}' adalah kamera virtual, bukan kamera asli. Pilih webcam asli (biasanya Kamera 0) sebagai sumber.")
            return False
        import stickers
        self.engine.effects = bool(self.cfg["effects_on_start"])
        self.engine.show_preview = bool(show_preview)
        if self.cfg["face"]["on"] and self.cfg["face"]["items"] and not self.has_face_model():
            self.log.emit("Model wajah belum diunduh, aksesori wajah dilewati (tekan 'Unduh model').")
        if not self.engine.start(self.cfg, camera_models.model_path(self.base), stickers.build_all(self.cfg),
                                 self.face_model_path(), self.face_sprites(), self.buddy_sprites()):
            return False
        hk = self.cfg["hotkey"]
        if self.hotkey.start(hk, self.hot.emit):
            self.log.emit(f"Pintasan darurat: {hk} = nyalakan/matikan efek seketika.")
        else:
            self.log.emit(f"Pintasan {hk} tidak bisa dipakai (sudah dipakai program lain?). Gunakan tombol di Pengaturan.")
        self.log.emit("Menyalakan kamera...")
        self.changed.emit()
        return True

    def stop(self):
        self.engine.stop()
        self.hotkey.stop()
        self.changed.emit()

    def _on_error(self, msg):
        self.log.emit("✖ " + msg)

    def _on_stopped(self):
        self.hotkey.stop()
        self.log.emit("Kamera berhenti.")
        self.changed.emit()

    def toggle_effects(self):
        self.engine.effects = not self.engine.effects
        self.log.emit("Efek " + ("DINYALAKAN" if self.engine.effects else "DIMATIKAN (kamera tampil polos)"))
        self.changed.emit()

    def set_effects(self, on):
        if bool(on) != self.engine.effects:
            self.toggle_effects()

    def set_preview(self, on):
        self.engine.show_preview = bool(on)

    # ----- konfigurasi
    def _apply(self, cfg):
        self.cfg = cc.sanitize(cfg)
        cc.save(self.path, self.cfg)
        if self.running():
            import stickers
            self.engine.update(self.cfg, stickers.build_all(self.cfg), self.face_sprites(), self.buddy_sprites())

    def set_option(self, key, value):
        c = dict(self.cfg)
        c[key] = value
        self._apply(c)

    def set_profile(self, i):
        if i == self.cfg["active_profile"]:
            self.changed.emit()                  # segarkan tombol (agar tidak 'terlepas' saat diklik lagi)
            return
        self._apply(cc.switch_profile(self.cfg, i))
        self.log.emit(f"Profil aktif: {cc.profile_name(self.cfg)}")
        self.changed.emit()

    def rename_profile(self, i, name):
        self._apply(cc.rename_profile(self.cfg, i, name))
        self.changed.emit()

    def set_buddy(self, **fields):
        c = dict(self.cfg)
        b = dict(self.cfg["buddy"])
        b.update(fields)
        c["buddy"] = b
        self._apply(c)

    def set_face(self, **fields):
        c = dict(self.cfg)
        f = dict(self.cfg["face"])
        f.update(fields)
        c["face"] = f
        self._apply(c)
        if self.running() and f["on"] and f["items"] and not self.engine.face_model and self.has_face_model():
            self.log.emit("Aksesori wajah aktif setelah kamera dimulai ulang.")

    def toggle_face_item(self, item, on):
        items = [i for i in self.cfg["face"]["items"] if i != item]
        if on:
            items.append(item)
        self.set_face(items=items)

    def set_gesture(self, name, **fields):
        c = dict(self.cfg)
        g = {k: dict(v) for k, v in self.cfg["gestures"].items()}
        g[name].update(fields)
        c["gestures"] = g
        self._apply(c)
