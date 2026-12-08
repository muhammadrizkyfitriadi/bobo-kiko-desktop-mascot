"""Mesin kamera: baca webcam -> deteksi tangan (MediaPipe) -> tempel stiker -> kirim ke kamera virtual (OBS) + pratinjau.

Berjalan di thread sendiri. Semua pemrosesan lokal; tidak ada gambar yang disimpan atau dikirim lewat internet.
Paket berat (cv2, mediapipe, pyvirtualcam) diimpor saat mulai, bukan saat aplikasi dibuka.
"""
import sys
import threading
import time
import traceback

from PySide6.QtCore import QObject, Signal

import camera_config as cc
import camera_hints
import buddy_logic as bl
import face_logic as fl
import gesture_logic as gl


class CameraEngine(QObject):
    _diag = []
    preview = Signal(object)        # QImage (BGR888) untuk jendela pratinjau
    status = Signal(str)
    error = Signal(str)
    stopped = Signal()
    fired = Signal(str)             # nama gestur yang memicu stiker

    def __init__(self):
        super().__init__()
        self.thread = None
        self.stop_flag = threading.Event()
        self.effects = True
        self.show_preview = False
        self.cfg = cc.sanitize(None)
        self.stickers = {}
        self.face_model = None
        self.face_sprites = {}
        self.buddy_sprites = {}
        self.fps_now = 0.0
        self.vcam_name = ""                       # nama kamera virtual yang sedang aktif (kosong bila tidak ada)
        self._vcam_live = None
        self.vcam_retry = threading.Event()       # minta mesin mencoba membuat kamera virtual lagi

    # ----- kendali (thread GUI)
    def running(self):
        return self.thread is not None and self.thread.is_alive()

    def start(self, cfg, model_path, stickers, face_model=None, face_sprites=None, buddy_sprites=None):
        if self.running():
            return False
        self.cfg, self.stickers = cfg, stickers
        self.face_model, self.face_sprites = face_model, face_sprites or {}
        self.buddy_sprites = buddy_sprites or {}
        self.stop_flag.clear()
        self.vcam_retry.clear()
        self.vcam_name = ""
        self.thread = threading.Thread(target=self._run, args=(model_path,), daemon=True)
        self.thread.start()
        return True

    def stop(self, wait=3.0):
        self.stop_flag.set()
        t = self.thread
        if t is not None and t is not threading.current_thread():
            t.join(wait)

    def retry_vcam(self):
        """Coba buat ulang kamera virtual tanpa menghentikan kamera."""
        if self.running():
            self.vcam_retry.set()
            return True
        return False

    def update(self, cfg, stickers, face_sprites=None, buddy_sprites=None):
        """Terapkan perubahan pengaturan saat berjalan (gestur, stiker, jeda, aksesori wajah)."""
        self.cfg, self.stickers = cfg, stickers
        if face_sprites is not None:
            self.face_sprites = face_sprites
        if buddy_sprites is not None:
            self.buddy_sprites = buddy_sprites

    # ----- thread kerja
    def _run(self, model_path):
        cap = landmarker = None
        self._vcam_live = None
        self._face_det = None
        try:
            import cv2
            import mediapipe as mp
            import numpy as np
            try:
                import pyvirtualcam
            except Exception:
                pyvirtualcam = None
            w, h = cc.resolution(self.cfg)
            cap = self._open_camera(cv2, self.cfg["camera_index"], w, h, self.cfg["fps"])
            if cap is None:
                self.error.emit("Kamera tidak bisa dibuka. Mungkin sedang dipakai aplikasi lain (Zoom/Meet/WhatsApp memegang kamera asli?). "
                                "Pilih 'kamera virtual' di aplikasi rapat, bukan kamera aslinya, lalu coba lagi.")
                return
            W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or w, int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or h
            BaseOptions = mp.tasks.BaseOptions
            opts = mp.tasks.vision.HandLandmarkerOptions(
                base_options=BaseOptions(model_asset_path=model_path),
                running_mode=mp.tasks.vision.RunningMode.VIDEO, num_hands=2,
                min_hand_detection_confidence=0.55, min_hand_presence_confidence=0.5, min_tracking_confidence=0.5)
            landmarker = mp.tasks.vision.HandLandmarker.create_from_options(opts)
            face_det = None
            if self.face_model:
                try:
                    face_det = mp.tasks.vision.FaceDetector.create_from_options(mp.tasks.vision.FaceDetectorOptions(
                        base_options=BaseOptions(model_asset_path=self.face_model),
                        running_mode=mp.tasks.vision.RunningMode.VIDEO, min_detection_confidence=0.5))
                except Exception as e:
                    self.status.emit(f"Aksesori wajah dinonaktifkan: model wajah gagal dimuat ({str(e)[:80]}).")
            fps = int(self.cfg["fps"])

            def make_vcam():
                if pyvirtualcam is None:
                    self.vcam_name = ""
                    self.status.emit("Paket pyvirtualcam belum terpasang: hanya pratinjau.")
                    return None
                try:
                    v = pyvirtualcam.Camera(width=W, height=H, fps=fps)
                    self.vcam_name = str(v.device)
                    self.status.emit(f"Kamera virtual aktif: {v.device} ({W}x{H}). Pilih itu di aplikasi rapat.")
                    return v
                except Exception as e:
                    self.vcam_name = ""
                    self.status.emit(camera_hints.vcam_error_hint(e) + " (Pratinjau tetap jalan.)")
                    return None

            vcam = make_vcam()
            self._vcam_live = vcam
            self._face_det = face_det
            self._loop(cv2, np, mp, cap, landmarker, vcam, W, H, fps, make_vcam, face_det)
        except Exception as e:
            self.error.emit(f"Kamera berhenti karena galat: {e}")
            try:
                import crashlog
                crashlog.log_current("camera")
            except Exception:
                traceback.print_exc()
        finally:
            for obj, fn in ((landmarker, "close"), (getattr(self, "_face_det", None), "close"), (self._vcam_live, "close"), (cap, "release")):
                try:
                    if obj is not None:
                        getattr(obj, fn)()
                except Exception:
                    pass
            self.stopped.emit()

    @staticmethod
    def _open_camera(cv2, index, w, h, fps):
        backends = [cv2.CAP_DSHOW, cv2.CAP_ANY] if sys.platform.startswith("win") else [cv2.CAP_ANY]
        for be in backends:
            cap = cv2.VideoCapture(int(index), be)
            if not cap.isOpened():
                cap.release()
                continue
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, w)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)
            cap.set(cv2.CAP_PROP_FPS, fps)
            ok, _ = cap.read()
            if ok:
                return cap
            cap.release()
        return None

    def _loop(self, cv2, np, mp, cap, landmarker, vcam, W, H, fps, make_vcam=None, face_det=None):
        from PySide6.QtGui import QImage
        global compositor
        import compositor                      # butuh numpy: diimpor di sini agar aplikasi tetap terbuka walau paket belum terpasang
        layer = compositor.StickerLayer()
        tracker = None
        tracker_key = None
        fails = 0
        n = 0
        last_ts = 0
        hands_cache = []
        smoother = fl.FaceSmoother()
        last_fts = 0
        face_cache = None
        buddies = {}
        t_fps, c_fps = time.monotonic(), 0
        while not self.stop_flag.is_set():
            t0 = time.monotonic()
            if make_vcam is not None and self.vcam_retry.is_set():
                self.vcam_retry.clear()
                try:
                    if vcam is not None:
                        vcam.close()
                except Exception:
                    pass
                vcam = make_vcam()
                self._vcam_live = vcam
            ok, bgr = cap.read()
            if not ok:
                fails += 1
                if fails > 40:
                    self.error.emit("Kamera berhenti memberi gambar (dicabut atau direbut aplikasi lain).")
                    return
                time.sleep(0.03)
                continue
            fails = 0
            n += 1
            cfg = self.cfg
            if self.effects:
                key = (cfg["hold"], cfg["cooldown"], tuple(sorted(g for g, c in cfg["gestures"].items() if c["on"])))
                if key != tracker_key:
                    tracker = gl.GestureTracker(cfg["hold"], cfg["cooldown"], 0.25, enabled=key[2])
                    tracker_key = key
                if not (cfg["power_save"] and n % 2 == 0):
                    hands_cache = self._detect(cv2, np, mp, landmarker, bgr, last_ts := max(last_ts + 1, int(time.monotonic() * 1000)))
                now = time.monotonic()
                bcfg = cfg["buddy"]
                events = tracker.update(now, hands_cache)
                if bcfg["on"] and self.buddy_sprites:
                    for k, who in enumerate(sorted(self.buddy_sprites)):
                        b = buddies.setdefault(who, bl.Buddy(delay=0.25 * k))
                        for e in events:
                            b.event(now, e.gesture)
                for e in events:
                    c = cfg["gestures"].get(e.gesture)
                    st = self.stickers.get(e.gesture)
                    if c and st:
                        layer.add(st[0], st[1], c["anchor"], c["size"], c["seconds"], e.slot, e.pos, e.box, now)
                        self.fired.emit(e.gesture)
                for slot in range(2):
                    pos, box = tracker.hand_pos(slot)
                    layer.follow(slot, pos, box)
                fcfg = cfg["face"]
                if face_det is not None and fcfg["on"] and fcfg["items"] and self.face_sprites:
                    if not (cfg["power_save"] and n % 2 == 0):
                        last_fts = max(last_fts + 1, int(time.monotonic() * 1000))
                        face_cache = self._detect_face(cv2, np, mp, face_det, bgr, last_fts)
                        face = smoother.update(now, face_cache)
                    else:
                        face = smoother.current(now)
                    if face:
                        self._draw_face(bgr, face, fcfg)
                if bcfg["on"] and self.buddy_sprites:
                    self._draw_buddies(bgr, bcfg, buddies, now, bool(hands_cache))
                layer.render(bgr, now)
            else:
                smoother.face = None
                layer.clear()
                if tracker is not None:
                    tracker.reset()
            if vcam is not None:
                try:
                    vcam.send(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
                except Exception as e:            # mis. OBS ditutup saat rapat: kamera tetap jalan, kamera virtual dilepas
                    try:
                        vcam.close()
                    except Exception:
                        pass
                    vcam = None
                    self._vcam_live = None
                    self.vcam_name = ""
                    self.status.emit(f"Kamera virtual terputus ({str(e)[:80]}). Tekan 'Coba lagi kamera virtual' setelah OBS siap.")
            if self.show_preview and n % 3 == 0:
                pv = cv2.flip(bgr, 1) if cfg["mirror_preview"] else bgr
                pw = 480
                ph = max(1, int(pv.shape[0] * pw / pv.shape[1]))
                pv = np.ascontiguousarray(cv2.resize(pv, (pw, ph)))
                for k, t in enumerate(self._diag[:2] if self.effects else []):        # bantuan: apa yang terbaca (hanya di pratinjau)
                    cv2.putText(pv, "tangan: " + t, (8, 22 + 22 * k), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 3, cv2.LINE_AA)
                    cv2.putText(pv, "tangan: " + t, (8, 22 + 22 * k), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
                self.preview.emit(QImage(pv.data, pw, ph, pw * 3, QImage.Format_BGR888).copy())
            c_fps += 1
            if time.monotonic() - t_fps >= 2.0:
                self.fps_now = c_fps / (time.monotonic() - t_fps)
                t_fps, c_fps = time.monotonic(), 0
            if vcam is not None:
                vcam.sleep_until_next_frame()
            else:
                time.sleep(max(0.0, 1.0 / fps - (time.monotonic() - t0)))

    @staticmethod
    def _detect(cv2, np, mp, landmarker, bgr, ts_ms):
        h, w = bgr.shape[:2]
        sc = 480.0 / max(h, w)
        small = cv2.resize(bgr, (int(w * sc), int(h * sc))) if sc < 1 else bgr
        rgb = np.ascontiguousarray(cv2.cvtColor(small, cv2.COLOR_BGR2RGB))
        res = landmarker.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), ts_ms)
        hands, diag = [], []
        for lms in res.hand_landmarks or []:
            pts = [(p.x, p.y) for p in lms]
            pos, box = gl.hand_info(pts)
            g = gl.classify(pts)
            hands.append((g, pos, box))
            diag.append(f"{g or '?'} ({gl.describe(pts)})")
        CameraEngine._diag = diag
        return hands

    def _draw_face(self, bgr, face, fcfg):
        scale, offset = fcfg["scale"] / 100.0, fcfg["offset"] / 100.0
        for item in fl.FACE_ITEMS:                       # urutan tetap: kacamata/hidung dulu, lalu topi/telinga di atasnya
            spr = self.face_sprites.get(item)
            if item in fcfg["items"] and spr is not None:
                pl = fl.placement(item, face, scale, offset)
                if pl:
                    compositor.overlay_rotated(bgr, spr, pl[0], pl[1], pl[2], pl[3], pl[4], face.get("alpha", 1.0))

    @staticmethod
    def _detect_face(cv2, np, mp, det, bgr, ts_ms):
        h, w = bgr.shape[:2]
        sc = 480.0 / max(h, w)
        small = cv2.resize(bgr, (int(w * sc), int(h * sc))) if sc < 1 else bgr
        rgb = np.ascontiguousarray(cv2.cvtColor(small, cv2.COLOR_BGR2RGB))
        res = det.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), ts_ms)
        faces = []
        for d in res.detections or []:
            f = fl.eyes_from_keypoints([(k.x, k.y) for k in (d.keypoints or [])], w, h)
            if f:
                faces.append(f)
        return fl.pick_largest(faces)

    def _draw_buddies(self, bgr, bcfg, buddies, now, hand_present):
        H, W = bgr.shape[:2]
        size = int(W * bcfg["size"] / 100.0)
        names = sorted(self.buddy_sprites, key=lambda n: ["bobo", "kiko"].index(n) if n in ("bobo", "kiko") else 9)
        for who, (cx, cy) in zip(names, bl.corner_positions(bcfg["corner"], W, H, size, len(names))):
            sp = self.buddy_sprites[who]
            b = buddies.setdefault(who, bl.Buddy())
            prefix, fi, dy = b.update(now, hand_present, {k: len(v) for k, v in sp.items()})
            frames = sp.get(prefix) or sp.get("idle")
            if frames:
                compositor.overlay(bgr, frames[fi % len(frames)], cx, cy + dy * size, size, size)
