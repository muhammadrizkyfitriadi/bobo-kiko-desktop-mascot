"""Menempel stiker (RGBA) ke frame kamera. Hanya numpy (+cv2.resize bila tersedia, jika tidak dipakai resize numpy sederhana)."""
import math
import time

import numpy as np

ANCHORS = ["tangan", "tengah", "kiri atas", "kanan atas", "kiri bawah", "kanan bawah"]
POP_SECONDS = 0.25
FADE_SECONDS = 0.4


def _resize(img, w, h):
    w, h = max(1, int(w)), max(1, int(h))
    try:
        import cv2
        return cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA if w < img.shape[1] else cv2.INTER_LINEAR)
    except Exception:
        ys = (np.arange(h) * img.shape[0] / h).astype(int)
        xs = (np.arange(w) * img.shape[1] / w).astype(int)
        return img[ys][:, xs]


def overlay(frame, rgba, cx, cy, w, h, alpha=1.0, rgb_order=False):
    """Menempel `rgba` (H,W,4 uint8) berpusat di (cx,cy) berukuran w x h ke `frame` (BGR, diubah langsung).
    rgb_order=True bila frame berurutan RGB. Bagian yang keluar bingkai dipotong."""
    if alpha <= 0 or w < 2 or h < 2:
        return frame
    spr = _resize(rgba, w, h)
    h, w = spr.shape[:2]
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    fx0, fy0 = max(0, x0), max(0, y0)
    fx1, fy1 = min(frame.shape[1], x0 + w), min(frame.shape[0], y0 + h)
    if fx1 <= fx0 or fy1 <= fy0:
        return frame
    part = spr[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0]
    a = (part[..., 3:4].astype(np.float32) / 255.0) * float(min(1.0, alpha))
    col = part[..., :3] if rgb_order else part[..., 2::-1]
    dst = frame[fy0:fy1, fx0:fx1].astype(np.float32)
    frame[fy0:fy1, fx0:fx1] = (dst * (1.0 - a) + col.astype(np.float32) * a).astype(np.uint8)
    return frame


def overlay_rotated(frame, rgba, cx, cy, w, h, angle_deg, alpha=1.0, rgb_order=False):
    """Seperti overlay() tetapi stiker diputar `angle_deg` (konvensi cv2: positif = berlawanan arah jarum jam)."""
    if alpha <= 0 or w < 2 or h < 2:
        return frame
    spr = _resize(rgba, w, h)
    if abs(angle_deg) < 0.5:
        return overlay(frame, spr, cx, cy, spr.shape[1], spr.shape[0], alpha, rgb_order)
    import cv2
    hh, ww = spr.shape[:2]
    diag = int(math.ceil(math.hypot(hh, ww))) + 2
    canvas = np.zeros((diag, diag, 4), np.uint8)
    y0, x0 = (diag - hh) // 2, (diag - ww) // 2
    canvas[y0:y0 + hh, x0:x0 + ww] = spr
    m = cv2.getRotationMatrix2D((diag / 2.0, diag / 2.0), float(angle_deg), 1.0)
    rot = cv2.warpAffine(canvas, m, (diag, diag), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    return overlay(frame, rot, cx, cy, diag, diag, alpha, rgb_order)


def anchor_point(anchor, W, H, size_h, pos=None, box=None):
    """Titik pusat stiker (piksel). pos/box dari gesture_logic.hand_info (ternormalisasi)."""
    m = size_h * 0.6 + 12
    if anchor == "tangan" and pos is not None and box is not None:
        return pos[0] * W, box[1] * H - size_h * 0.6
    table = {"tengah": (W / 2, H / 2), "kiri atas": (m, m), "kanan atas": (W - m, m),
             "kiri bawah": (m, H - m), "kanan bawah": (W - m, H - m)}
    return table.get(anchor, (W / 2, H / 2))


def ease_out_back(t):
    c1, c3 = 1.70158, 2.70158
    t = min(1.0, max(0.0, t)) - 1.0
    return 1 + c3 * t ** 3 + c1 * t ** 2


class _Active:
    def __init__(self, frames, delays, anchor, size, seconds, slot, now, pos, box):
        self.frames, self.delays = frames, delays
        self.anchor, self.size, self.seconds, self.slot = anchor, size, seconds, slot
        self.t0 = now
        self.pos, self.box = pos, box
        self.total = sum(delays) if delays else 0.0

    def frame_at(self, now):
        if len(self.frames) == 1 or self.total <= 0:
            return self.frames[0]
        t = (now - self.t0) % self.total
        for f, d in zip(self.frames, self.delays):
            if t < d:
                return f
            t -= d
        return self.frames[-1]


class StickerLayer:
    MAX_ACTIVE = 6

    def __init__(self):
        self.active = []

    def clear(self):
        self.active.clear()

    def add(self, frames, delays, anchor, size_pct, seconds, slot=None, pos=None, box=None, now=None):
        if not frames:
            return False
        now = time.monotonic() if now is None else now
        self.active.append(_Active(frames, delays or [0.1] * len(frames), anchor, size_pct, seconds, slot, now, pos, box))
        del self.active[:-self.MAX_ACTIVE]
        return True

    def follow(self, slot, pos, box):
        """Stiker berjangkar 'tangan' mengikuti tangan yang sama selama masih terlihat."""
        for a in self.active:
            if a.slot == slot and a.anchor == "tangan" and pos is not None:
                a.pos, a.box = pos, box

    def render(self, frame, now=None, rgb_order=False):
        now = time.monotonic() if now is None else now
        H, W = frame.shape[:2]
        keep = []
        for a in self.active:
            age = now - a.t0
            if age >= a.seconds:
                continue
            keep.append(a)
            spr = a.frame_at(now)
            base_h = H * a.size / 100.0
            pop = ease_out_back(age / POP_SECONDS) if age < POP_SECONDS else 1.0
            sc = 0.3 + 0.7 * pop if age < POP_SECONDS else 1.0
            sh = base_h * sc
            sw = sh * spr.shape[1] / spr.shape[0]
            alpha = 1.0 if age < a.seconds - FADE_SECONDS else max(0.0, (a.seconds - age) / FADE_SECONDS)
            cx, cy = anchor_point(a.anchor, W, H, base_h, a.pos, a.box)
            cy += math.sin(age * 4.0) * base_h * 0.03 if a.anchor == "tangan" else 0      # goyang halus
            overlay(frame, spr, cx, cy, sw, sh, alpha, rgb_order)
        self.active = keep
        return frame
