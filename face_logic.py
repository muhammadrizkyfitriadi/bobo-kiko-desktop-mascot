"""Penempatan aksesori wajah dari keypoint detektor wajah (murni Python). Koordinat piksel, y ke bawah."""
import math

FACE_ITEMS = ["telinga_panda", "topi_pesta", "mahkota", "kacamata", "kacamata_hitam", "hidung_badut"]
LABEL = {"telinga_panda": "Telinga panda 🐼", "topi_pesta": "Topi pesta 🎉", "mahkota": "Mahkota 👑",
         "kacamata": "Kacamata 👓", "kacamata_hitam": "Kacamata hitam 😎", "hidung_badut": "Hidung badut 🔴"}
# lebar sprite (x jarak antar mata), jarak tepi bawah sprite di atas garis mata (x jarak antar mata); None = di hidung
SPEC = {
    "kacamata": (2.7, None), "kacamata_hitam": (2.7, None),
    "hidung_badut": (0.55, "nose"),
    "mahkota": (2.2, 1.05), "topi_pesta": (1.5, 1.05), "telinga_panda": (2.6, 1.0),
}
ASPECT = {"kacamata": 0.40, "kacamata_hitam": 0.40, "hidung_badut": 1.0,
          "mahkota": 0.75, "topi_pesta": 1.4, "telinga_panda": 0.40}      # tinggi / lebar sprite


def eyes_from_keypoints(kps, W, H):
    """kps: daftar (x, y) ternormalisasi [mata, mata, hidung, ...] dalam urutan apa pun untuk dua mata pertama.
    -> dict {'l': (x,y), 'r': (x,y), 'nose': (x,y)} dalam piksel; 'l' = mata paling kiri DI GAMBAR."""
    if not kps or len(kps) < 3:
        return None
    a = (kps[0][0] * W, kps[0][1] * H)
    b = (kps[1][0] * W, kps[1][1] * H)
    nose = (kps[2][0] * W, kps[2][1] * H)
    l, r = (a, b) if a[0] <= b[0] else (b, a)
    if math.hypot(r[0] - l[0], r[1] - l[1]) < 4:
        return None
    return {"l": l, "r": r, "nose": nose}


def placement(item, face, scale=1.0, offset=0.0):
    """-> (cx, cy, w, h, sudut_derajat_untuk_rotasi_cv2) atau None.
    scale: pengali ukuran (1.0 = standar). offset: geser naik/turun dalam satuan jarak antar mata (+ = naik)."""
    if item not in SPEC or not face:
        return None
    (lx, ly), (rx, ry) = face["l"], face["r"]
    d = math.hypot(rx - lx, ry - ly)
    theta = math.atan2(ry - ly, rx - lx)                   # kemiringan kepala di layar
    ux, uy = math.sin(theta), -math.cos(theta)             # vektor "atas" kepala
    ex, ey = (lx + rx) / 2.0, (ly + ry) / 2.0
    wf, bottom = SPEC[item]
    w = wf * d * scale
    h = w * ASPECT[item]
    if bottom == "nose":
        cx, cy = face["nose"]
        cy -= uy * 0.0
    elif bottom is None:                                   # kacamata: tepat di garis mata
        cx, cy = ex + ux * offset * d, ey + uy * offset * d
    else:
        up = (bottom + offset) * d * 1.0 + h / 2.0
        cx, cy = ex + ux * up, ey + uy * up
    return cx, cy, w, h, -math.degrees(theta)


class FaceSmoother:
    """Menghaluskan getaran deteksi (EMA) dan memudar masuk/keluar ketika wajah muncul/hilang."""

    def __init__(self, alpha=0.55, fade_in=0.15, grace=0.35, fade_out=0.3):
        self.alpha, self.fade_in, self.grace, self.fade_out = alpha, fade_in, grace, fade_out
        self.face = None
        self.first = None
        self.last_seen = None

    def update(self, now, face):
        """face: dict dari eyes_from_keypoints atau None (tidak terdeteksi pada frame ini). -> dict + 'alpha', atau None."""
        if face is not None:
            if self.face is None or now - (self.last_seen or now) > self.grace + self.fade_out:
                self.face, self.first = {k: tuple(v) for k, v in face.items()}, now
            else:
                a = self.alpha
                self.face = {k: (self.face[k][0] * (1 - a) + v[0] * a, self.face[k][1] * (1 - a) + v[1] * a) for k, v in face.items()}
            self.last_seen = now
        return self.current(now)

    def current(self, now):
        if self.face is None or self.last_seen is None:
            return None
        gone = now - self.last_seen
        if gone > self.grace + self.fade_out:
            self.face = None
            return None
        alpha_in = min(1.0, (now - self.first) / self.fade_in) if self.fade_in > 0 else 1.0
        alpha_out = 1.0 if gone <= self.grace else max(0.0, 1.0 - (gone - self.grace) / self.fade_out)
        out = dict(self.face)
        out["alpha"] = min(alpha_in, alpha_out)
        return out


def pick_largest(faces):
    """faces: daftar dict dari eyes_from_keypoints. Mengembalikan yang jarak matanya terbesar (pengguna di depan kamera)."""
    best, bd = None, -1.0
    for f in faces:
        d = math.hypot(f["r"][0] - f["l"][0], f["r"][1] - f["l"][1])
        if d > bd:
            best, bd = f, d
    return best
