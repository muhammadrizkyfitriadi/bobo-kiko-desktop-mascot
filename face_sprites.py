"""Gambar aksesori wajah orisinal (RGBA numpy) dibuat dengan Pillow, supersampling 4x agar halus. Tanpa Qt."""
import numpy as np

from face_logic import ASPECT, FACE_ITEMS

BASE_W = 480
SS = 3          # supersampling


def _canvas(item):
    from PIL import Image, ImageDraw
    w = BASE_W * SS
    h = int(BASE_W * ASPECT[item]) * SS
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img), w, h


def _finish(img, item):
    from PIL import Image
    w = BASE_W
    h = int(BASE_W * ASPECT[item])
    return np.array(img.resize((w, h), Image.LANCZOS), dtype=np.uint8)


def _glasses(dark):
    img, d, w, h = _canvas("kacamata_hitam" if dark else "kacamata")
    r = int(h * 0.46)
    cy = h // 2
    cxl, cxr = int(w * 0.27), int(w * 0.73)
    frame = (35, 35, 40, 255) if dark else (60, 40, 25, 255)
    lw = int(h * 0.09)
    fill = (15, 15, 20, 235) if dark else (190, 225, 255, 70)
    d.line([(cxl + r, cy - int(h * 0.1)), (cxr - r, cy - int(h * 0.1))], fill=frame, width=lw)        # jembatan
    d.line([(0, cy - int(h * 0.05)), (cxl - r, cy)], fill=frame, width=lw)                           # tangkai
    d.line([(w, cy - int(h * 0.05)), (cxr + r, cy)], fill=frame, width=lw)
    for cx in (cxl, cxr):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill, outline=frame, width=lw)
        hl = (255, 255, 255, 150)
        d.ellipse([cx - int(r * 0.55), cy - int(r * 0.6), cx - int(r * 0.1), cy - int(r * 0.2)], fill=hl)  # kilau
    return _finish(img, "kacamata_hitam" if dark else "kacamata")


def _crown():
    img, d, w, h = _canvas("mahkota")
    gold, edge = (255, 205, 40, 255), (150, 100, 10, 255)
    base_y = int(h * 0.92)
    pts = [(int(w * 0.04), base_y), (int(w * 0.04), int(h * 0.38)), (int(w * 0.24), int(h * 0.62)), (int(w * 0.38), int(h * 0.12)),
           (int(w * 0.5), int(h * 0.55)), (int(w * 0.62), int(h * 0.12)), (int(w * 0.76), int(h * 0.62)),
           (int(w * 0.96), int(h * 0.38)), (int(w * 0.96), base_y)]
    d.polygon(pts, fill=gold, outline=edge)
    d.line(pts + [pts[0]], fill=edge, width=int(h * 0.025))
    d.rectangle([int(w * 0.04), int(h * 0.74), int(w * 0.96), base_y], fill=(240, 180, 20, 255), outline=edge, width=int(h * 0.025))
    for fx, col in ((0.2, (220, 40, 60, 255)), (0.5, (40, 120, 230, 255)), (0.8, (40, 190, 110, 255))):
        r = int(h * 0.07)
        cx, cy = int(w * fx), int(h * 0.83)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col, outline=edge, width=int(h * 0.015))
    for tx in (0.38, 0.62):
        r = int(h * 0.05)
        cx, cy = int(w * tx), int(h * 0.12)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 245, 200, 255), outline=edge)
    return _finish(img, "mahkota")


def _party_hat():
    img, d, w, h = _canvas("topi_pesta")
    tip = (w // 2, int(h * 0.1))
    bl, br = (int(w * 0.05), int(h * 0.97)), (int(w * 0.95), int(h * 0.97))
    d.polygon([tip, bl, br], fill=(255, 90, 130, 255), outline=(120, 20, 60, 255))
    for i, col in enumerate(((255, 230, 80, 255), (80, 200, 255, 255), (255, 230, 80, 255))):       # garis miring berwarna
        y = int(h * (0.35 + 0.2 * i))
        fx = (y - tip[1]) / (bl[1] - tip[1])
        xl, xr = int(tip[0] + (bl[0] - tip[0]) * fx), int(tip[0] + (br[0] - tip[0]) * fx)
        d.line([(xl, y), (xr, y)], fill=col, width=int(h * 0.05))
    d.polygon([bl, br, (br[0], int(h * 0.92)), (bl[0], int(h * 0.92))], fill=(255, 230, 80, 255))
    r = int(h * 0.075)
    d.ellipse([tip[0] - r, tip[1] - r, tip[0] + r, tip[1] + r], fill=(255, 255, 255, 255), outline=(200, 200, 200, 255))
    return _finish(img, "topi_pesta")


def _panda_ears():
    img, d, w, h = _canvas("telinga_panda")
    r = min(int(h * 0.46), int(w * 0.16))
    for cx in (int(w * 0.19), int(w * 0.81)):
        cy = int(h * 0.52)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(25, 25, 28, 255), outline=(0, 0, 0, 255))
        ri = int(r * 0.55)
        d.ellipse([cx - ri, cy - ri + int(r * 0.12), cx + ri, cy + ri + int(r * 0.12)], fill=(255, 170, 190, 255))
    return _finish(img, "telinga_panda")


def _clown_nose():
    img, d, w, h = _canvas("hidung_badut")
    r = int(min(w, h) * 0.48)
    cx, cy = w // 2, h // 2
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(235, 40, 50, 255), outline=(140, 10, 20, 255), width=int(r * 0.06))
    d.ellipse([cx - int(r * 0.6), cy - int(r * 0.65), cx - int(r * 0.1), cy - int(r * 0.25)], fill=(255, 255, 255, 170))
    return _finish(img, "hidung_badut")


_BUILD = {"kacamata": lambda: _glasses(False), "kacamata_hitam": lambda: _glasses(True), "mahkota": _crown,
          "topi_pesta": _party_hat, "telinga_panda": _panda_ears, "hidung_badut": _clown_nose}
_cache = {}


def sprite(item):
    if item not in _cache:
        _cache[item] = _BUILD[item]()
    return _cache[item]


def build(items):
    return {i: sprite(i) for i in items if i in _BUILD}


assert set(_BUILD) == set(FACE_ITEMS)
