"""Generator sprite pixel untuk dua mascot orisinal:
  - "bobo": panda bulat (santai)   - "kiko": panda ramping dengan pita (hiperaktif)
Keduanya berwarna sama (hitam-putih), dibedakan oleh bentuk badan, bercak mata, dan aksesori.

Menggambar di kanvas 32x32 lalu diperbesar 2x (nearest) menjadi 64x64.
Jalankan:  python tools/make_sprites.py            (semua karakter)
           python tools/make_sprites.py kiko       (satu karakter)
Hasil:     characters/<id>/sprites/<pose>_<nomor>.png
"""
import math
import os
import sys
from PIL import Image, ImageChops

CHAR_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "characters")
OUT_DIR = CHAR_ROOT
N = 32  # kanvas logis
UP = 2  # pembesaran -> 64x64

OUT = (40, 34, 48, 255)
BODY = (252, 252, 252, 255)
SHADE = (222, 224, 234, 255)
WHITE = (255, 255, 255, 255)
CHEEK = (255, 150, 165, 255)
FOOT = (255, 175, 125, 255)
LEAF = (115, 205, 125, 255)
LEAF_D = (60, 150, 90, 255)
SPARK = (255, 232, 120, 255)
ZZ = (120, 150, 235, 255)
RED = (232, 80, 90, 255)
COOKIE = (226, 172, 102, 255)
CHOC = (112, 72, 52, 255)
NOTE = (150, 120, 235, 255)
DARK = (70, 66, 80, 255)
PATCH = (52, 48, 62, 255)
PUPIL = (14, 12, 20, 255)
BAMBOO = (140, 205, 110, 255)
BAMBOO_L = (172, 226, 142, 255)
BAMBOO_D = (80, 150, 80, 255)

# --- gaya per karakter (diset lewat set_style) ---
NOSE = PUPIL
ARC = WHITE            # warna mata tertutup
PATCHES = True         # bercak mata hitam (panda)
MUZZLE = False         # moncong putih (panda merah)
MUZZLE_C = (255, 247, 238, 255)
TAILON = False
TAIL_C = (232, 130, 72, 255)
TAIL_D = (150, 72, 42, 255)
EAR = DARK
EAR_INNER = None
BROW = False           # bintik alis putih
BROW_C = (255, 247, 238, 255)
BODY_SX = 1.0          # faktor lebar badan
BODY_SY = 1.0          # faktor tinggi badan
PATCH_TILT = 0.0       # kemiringan bercak mata (radian)
PATCH_RX = 3.0
PATCH_RY = 3.8
BOW = False            # pita di telinga kiri
BOW_C = (255, 128, 158, 255)
BOW_D = (214, 72, 112, 255)
EAR_X = 6.5
CHEEK_X = (7, 8, 23, 24)

STYLES = {
    "bobo": dict(OUT=(40, 34, 48, 255), BODY=(252, 252, 252, 255), SHADE=(222, 224, 234, 255),
                 DARK=(70, 66, 80, 255), EAR=(70, 66, 80, 255), ARC=WHITE, PATCHES=True,
                 MUZZLE=False, TAILON=False, EAR_INNER=None, BROW=False, CHEEK=(255, 150, 165, 255),
                 NOSE=(14, 12, 20, 255), PUPIL=(14, 12, 20, 255),
                 BODY_SX=1.0, BODY_SY=1.0, PATCH_TILT=0.0, PATCH_RX=3.0, PATCH_RY=3.8,
                 BOW=False, EAR_X=6.5, CHEEK_X=(7, 8, 23, 24)),
}
# Kiko: warna sama dengan Bobo, bentuk berbeda (ramping, bercak miring, pita)
STYLES["kiko"] = dict(STYLES["bobo"], BODY_SX=0.9, BODY_SY=1.06, PATCH_TILT=0.5, PATCH_RX=3.2,
                      PATCH_RY=4.1, BOW=True, EAR_X=6.0, CHEEK_X=(8, 9, 22, 23))


def set_style(name):
    g = globals()
    for k, v in STYLES[name].items():
        g[k] = v


class Canvas:
    def __init__(self):
        self.img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        self.px = self.img.load()

    def put(self, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < N and 0 <= y < N:
            self.px[x, y] = c

    def ellipse(self, cx, cy, rx, ry, color, shade=None):
        for y in range(N):
            for x in range(N):
                dx = (x + 0.5 - cx) / rx
                dy = (y + 0.5 - cy) / ry
                if dx * dx + dy * dy <= 1.0:
                    c = color
                    if shade is not None and (dx * 0.5 + dy * 0.85) > 0.62:
                        c = shade
                    self.px[x, y] = c

    def ellipse_rot(self, cx, cy, rx, ry, ang, color):
        ca, sa = math.cos(ang), math.sin(ang)
        for y in range(N):
            for x in range(N):
                dx, dy = x + 0.5 - cx, y + 0.5 - cy
                xr = dx * ca + dy * sa
                yr = -dx * sa + dy * ca
                if (xr / rx) ** 2 + (yr / ry) ** 2 <= 1.0:
                    self.px[x, y] = color

    def blob(self, cx, cy, rx, ry, fill, shade=None):
        self.ellipse(cx, cy, rx + 1, ry + 1, OUT)
        self.ellipse(cx, cy, rx, ry, fill, shade)


def eyes(c, cy, kind, dx=0):
    """Mata di atas bercak gelap: pupil gelap + kilau putih; mata tertutup digambar putih."""
    for ex0 in (11, 19):  # simetris terhadap garis x=16
        ex = ex0 + dx
        y = int(cy - 1)
        if kind in ("open", "worry", "angry"):
            for yy in range(y - 1, y + 3):
                c.put(ex, yy, PUPIL); c.put(ex + 1, yy, PUPIL)
            c.put(ex, y - 1, WHITE); c.put(ex, y, WHITE)
        elif kind == "wide":
            for yy in range(y - 2, y + 3):
                for xx in range(ex - 1, ex + 3):
                    c.put(xx, yy, PUPIL)
            for xx in (ex - 1, ex):
                c.put(xx, y - 2, WHITE); c.put(xx, y - 1, WHITE)
        elif kind == "blink":
            for xx in range(ex - 1, ex + 3):
                c.put(xx, y + 1, ARC)
        elif kind == "happy":
            c.put(ex - 1, y + 1, ARC); c.put(ex, y, ARC); c.put(ex + 1, y, ARC); c.put(ex + 2, y + 1, ARC)
        elif kind == "sleep":
            c.put(ex - 1, y, ARC); c.put(ex, y + 1, ARC); c.put(ex + 1, y + 1, ARC); c.put(ex + 2, y, ARC)
        if BROW:
            c.put(ex0, y - 3, BROW_C); c.put(ex0 + 1, y - 3, BROW_C)
        if kind == "worry":
            if ex0 < 16:
                c.put(ex - 1, y - 4, OUT); c.put(ex, y - 5, OUT); c.put(ex + 1, y - 5, OUT)
            else:
                c.put(ex + 2, y - 4, OUT); c.put(ex + 1, y - 5, OUT); c.put(ex, y - 5, OUT)
        elif kind == "angry":
            if ex0 < 16:
                c.put(ex - 1, y - 5, OUT); c.put(ex, y - 4, OUT); c.put(ex + 1, y - 4, OUT)
            else:
                c.put(ex + 2, y - 5, OUT); c.put(ex + 1, y - 4, OUT); c.put(ex, y - 4, OUT)


def mouth(c, cy, kind):
    y = int(cy + 3)
    if kind == "smile":
        c.put(14, y, OUT); c.put(15, y + 1, OUT); c.put(16, y + 1, OUT); c.put(17, y, OUT)
    elif kind == "o":
        for xx in (15, 16):
            for yy in (y, y + 1):
                c.put(xx, yy, OUT)
    elif kind == "open":
        for xx in (14, 15, 16, 17):
            c.put(xx, y, OUT)
        for xx in (15, 16):
            c.put(xx, y + 1, OUT)
            c.put(xx, y + 2, CHEEK)
        c.put(14, y + 1, OUT); c.put(17, y + 1, OUT)
    elif kind == "frown":
        c.put(14, y + 1, OUT); c.put(15, y, OUT); c.put(16, y, OUT); c.put(17, y + 1, OUT)
    elif kind == "big":
        for xx in (14, 15, 16, 17):
            for yy in (y, y + 1, y + 2):
                c.put(xx, yy, OUT)
        c.put(15, y + 2, CHEEK); c.put(16, y + 2, CHEEK)
    elif kind == "flat":
        c.put(15, y + 1, OUT); c.put(16, y + 1, OUT)


def sparkle(c, x, y):
    for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
        c.put(x + dx, y + dy, SPARK)


def zz(c, x, y, size=1):
    for px, py in ((0, 0), (1, 0), (2, 0), (3, 0), (2, 1), (1, 2), (0, 3), (1, 3), (2, 3), (3, 3)):
        c.put(x + px, y + py, ZZ)


def draw(dy=0, sx=1.0, sy=1.0, eye="open", mth="smile", arms="down", foot=(0, 0),
         foot_drop=0, tilt=0, spark=None, zzs=0, arm_swing=0, eye_dx=0, ox=0,
         spread=5, cookie=None, anger=0, notes=None, crumbs=False):
    c = Canvas()
    bottom = 26 + dy
    ry = 9 * sy * BODY_SY
    rx = 10 * sx * BODY_SX
    cy = bottom - ry
    cx = 16.0

    # telinga (di belakang badan); tilt menggerakkan salah satu telinga
    top = cy - ry
    lift_l = -1 if tilt < 0 else 0
    lift_r = -1 if tilt > 0 else 0
    c.blob(cx - EAR_X, top + 1.5 + lift_l, 2.7, 2.7, EAR)
    c.blob(cx + EAR_X, top + 1.5 + lift_r, 2.7, 2.7, EAR)
    if EAR_INNER:
        c.put(cx - 7, top + 1.5 + lift_l, EAR_INNER); c.put(cx - 7, top + 2.5 + lift_l, EAR_INNER)
        c.put(cx + 6, top + 1.5 + lift_r, EAR_INNER); c.put(cx + 6, top + 2.5 + lift_r, EAR_INNER)

    # ekor belang (di belakang badan, bergoyang mengikuti tilt)
    if TAILON:
        wag = -1 if tilt > 0 else (1 if tilt < 0 else 0)
        tx, ty = cx - rx - 0.8, cy + 3 + wag
        c.blob(tx, ty, 2.9, 5.0, TAIL_C)
        for yy in range(int(ty) - 6, int(ty) + 7):
            if yy % 3 == 0:
                for xx in range(int(tx) - 4, int(tx) + 5):
                    if 0 <= xx < N and 0 <= yy < N and c.px[xx, yy] == TAIL_C:
                        c.px[xx, yy] = TAIL_D

    # lengan (di belakang badan)
    if arms == "down":
        c.blob(cx - rx - 0.5, cy + 2 + arm_swing, 1.6, 3, DARK)
        c.blob(cx + rx + 0.5, cy + 2 - arm_swing, 1.6, 3, DARK)
    elif arms == "out":
        ax = min(rx, 10.0) + 0.6
        c.blob(cx - ax, cy + 1, 2.2, 1.8, DARK)
        c.blob(cx + ax, cy + 1, 2.2, 1.8, DARK)
    elif arms == "wave":
        c.blob(cx - rx - 0.5, cy + 2, 1.6, 3, DARK)
        c.blob(cx + rx + 1.0, cy - 5 + arm_swing, 1.6, 3, DARK)
    elif arms == "up":
        c.blob(cx - rx - 0.5, cy - 5 - arm_swing, 1.6, 3, DARK)
        c.blob(cx + rx + 0.5, cy - 5 + arm_swing, 1.6, 3, DARK)

    # kaki
    fy = bottom + 0.5 + foot_drop
    c.blob(cx - spread, fy - foot[0], 2.6, 1.6, DARK)
    c.blob(cx + spread, fy - foot[1], 2.6, 1.6, DARK)

    # badan
    c.blob(cx, cy, rx, ry, BODY, SHADE)
    # kilap
    c.put(cx - 6, cy - 5, WHITE); c.put(cx - 5, cy - 5, WHITE); c.put(cx - 6, cy - 4, WHITE)
    # bercak mata / moncong + hidung
    ey = int(cy - 1) + 1
    if PATCHES:
        c.ellipse_rot(12, ey, PATCH_RX, PATCH_RY, -PATCH_TILT, PATCH)
        c.ellipse_rot(20, ey, PATCH_RX, PATCH_RY, PATCH_TILT, PATCH)
    if MUZZLE:
        c.ellipse(cx, cy + 3.6, 5.4, 3.3, MUZZLE_C)
    c.put(15, int(cy + 1), NOSE); c.put(16, int(cy + 1), NOSE)
    # pipi
    for xx in CHEEK_X:
        c.put(xx, cy + 2, CHEEK)
        c.put(xx, cy + 3, CHEEK)
    eyes(c, cy, eye, eye_dx)
    mouth(c, cy, mth)
    if BOW:  # pita di telinga kiri
        bx, by = cx - EAR_X - 2.2, top + 5.0 + lift_l
        c.blob(bx - 1.6, by, 1.3, 1.6, BOW_C)
        c.blob(bx + 1.6, by, 1.3, 1.6, BOW_C)
        c.blob(bx, by, 0.9, 1.1, BOW_D)

    if cookie:  # `cookie` = panjang batang bambu (piksel)
        L = int(cookie)
        x0 = int(cx - L / 2)
        iy = int(cy + 4)
        for x in range(x0 - 1, x0 + L + 1):
            c.put(x, iy - 1, OUT); c.put(x, iy + 2, OUT)
        for yy in (iy, iy + 1):
            c.put(x0 - 1, yy, OUT); c.put(x0 + L, yy, OUT)
        for i, x in enumerate(range(x0, x0 + L)):
            joint = i % 5 == 4
            c.put(x, iy, BAMBOO_D if joint else BAMBOO)
            c.put(x, iy + 1, BAMBOO_D if joint else BAMBOO_L)
        c.put(x0 + L - 1, iy - 2, LEAF); c.put(x0 + L, iy - 2, LEAF); c.put(x0 + L + 1, iy - 3, LEAF)
        c.blob(cx - 6.5, cy + 5, 1.8, 1.8, DARK)
        c.blob(cx + 6.5, cy + 5, 1.8, 1.8, DARK)
    if crumbs:
        c.put(12, cy + 10, LEAF); c.put(20, cy + 9, LEAF)
    if anger:
        ax, ay = 25, 5
        for dx_, dy_ in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            for k in range(anger):
                c.put(ax + dx_ * (1 + k), ay + dy_ * (1 + k) if False else ay + dy_ * k, RED)
        c.put(ax, ay, RED)
    if notes:
        for (x, y) in notes:
            c.put(x, y, NOTE); c.put(x, y + 1, NOTE); c.put(x, y + 2, NOTE)
            c.put(x - 1, y + 3, NOTE); c.put(x + 1, y, NOTE); c.put(x + 2, y + 1, NOTE)
    if spark:
        for (x, y) in spark:
            sparkle(c, x, y)
    if zzs:
        zz(c, 22, 2)
        if zzs > 1:
            zz(c, 27, 0)
    img = c.img
    if ox:
        img = ImageChops.offset(img, ox, 0)
    return img


def save(pose, frames):
    os.makedirs(OUT_DIR, exist_ok=True)
    for i, img in enumerate(frames):
        big = img.resize((N * UP, N * UP), Image.NEAREST)
        big.save(os.path.join(OUT_DIR, f"{pose}_{i}.png"))
    return len(frames)


def build_poses(name):
    poses = {}

    poses["idle"] = [
        draw(), draw(sy=0.96), draw(eye="blink", tilt=1), draw(sy=0.96, tilt=-1),
    ]
    poses["walk"] = [
        draw(foot=(2, 0), arm_swing=1, tilt=1),
        draw(dy=-1, foot=(0, 0), tilt=0),
        draw(foot=(0, 2), arm_swing=-1, tilt=-1),
        draw(dy=-1, foot=(0, 0), tilt=0),
    ]
    poses["float"] = [
        draw(dy=-2, arms="out", foot_drop=2, foot=(-1, 0), eye="open", spark=[(4, 8)], tilt=1),
        draw(dy=-1, arms="out", foot_drop=2, foot=(0, -1), eye="happy", spark=[(27, 10)], tilt=0),
        draw(dy=-2, arms="out", foot_drop=2, foot=(-1, 0), eye="open", spark=[(5, 14)], tilt=-1),
        draw(dy=-3, arms="out", foot_drop=2, foot=(0, -1), eye="happy", spark=[(26, 6)], tilt=0),
    ]
    poses["curious"] = [
        draw(eye="wide", mth="o", tilt=2), draw(eye="wide", mth="o", tilt=-2),
    ]
    poses["drag"] = [
        draw(dy=-1, arms="up", eye="worry", mth="o", foot_drop=2, foot=(-1, 1), arm_swing=1, tilt=2),
        draw(dy=-1, arms="up", eye="worry", mth="o", foot_drop=2, foot=(1, -1), arm_swing=-1, tilt=-2),
    ]
    poses["fall"] = [
        draw(sx=0.92, sy=1.08, arms="up", eye="wide", mth="o", foot=(2, 2), tilt=3),
        draw(sx=0.92, sy=1.08, arms="up", eye="wide", mth="o", foot=(1, 3), tilt=-3),
    ]
    poses["land"] = [draw(sx=1.12, sy=0.82, eye="blink", mth="smile", arms="out")]
    poses["click"] = [
        draw(dy=-1, eye="happy", mth="open", arms="up", spark=[(4, 6), (27, 8)], tilt=2),
        draw(dy=0, eye="happy", mth="open", arms="up", arm_swing=1, spark=[(5, 9), (26, 5)], tilt=-2),
    ]
    poses["sleep"] = [
        draw(sy=0.97, eye="sleep", mth="flat", zzs=1),
        draw(sy=0.93, eye="sleep", mth="flat", zzs=2),
    ]

    poses["sit"] = [
        draw(sy=0.84, spread=7), draw(sy=0.82, spread=7, eye="blink", tilt=1),
        draw(sy=0.84, spread=7, eye_dx=-2, tilt=-1), draw(sy=0.84, spread=7, eye_dx=2),
    ]
    poses["wave"] = [
        draw(arms="wave", arm_swing=-1, eye="happy", mth="open"),
        draw(arms="wave", arm_swing=1, eye="open", mth="smile", tilt=1),
        draw(arms="wave", arm_swing=-1, eye="happy", mth="open", tilt=-1),
        draw(arms="wave", arm_swing=1, eye="open", mth="smile"),
    ]
    poses["dance"] = [
        draw(arms="up", foot=(2, 0), eye="happy", mth="open", tilt=1, ox=-1, notes=[(4, 5)]),
        draw(dy=-1, arms="out", eye="happy", mth="smile", spark=[(27, 6)]),
        draw(arms="up", arm_swing=1, foot=(0, 2), eye="happy", mth="open", tilt=-1, ox=1, notes=[(27, 6)]),
        draw(dy=-1, arms="out", eye="happy", mth="smile", spark=[(4, 8)]),
    ]
    poses["run"] = [
        draw(dy=-1, sx=0.95, sy=1.03, arms="down", arm_swing=2, foot=(3, 0), mth="open", tilt=2, ox=1),
        draw(dy=-3, sx=0.95, sy=1.03, arms="down", arm_swing=-2, foot=(2, 2), mth="open", tilt=3, ox=1),
        draw(dy=-1, sx=0.95, sy=1.03, arms="down", arm_swing=-2, foot=(0, 3), mth="open", tilt=2, ox=1),
        draw(dy=-3, sx=0.95, sy=1.03, arms="down", arm_swing=2, foot=(2, 2), mth="open", tilt=3, ox=1),
    ]
    poses["jump"] = [
        draw(sx=0.92, sy=1.1, arms="up", eye="happy", mth="open", foot=(2, 2), tilt=2, spark=[(4, 12)]),
        draw(dy=-1, arms="out", eye="open", mth="o", foot_drop=1, foot=(-1, -1), tilt=-2),
    ]
    poses["yawn"] = [
        draw(sy=1.05, arms="up", eye="sleep", mth="o", tilt=1),
        draw(sy=1.1, arms="up", eye="sleep", mth="big", tilt=2),
        draw(sy=0.96, arms="down", eye="blink", mth="smile"),
    ]
    poses["look"] = [
        draw(eye_dx=-2), draw(eye_dx=-2, tilt=1), draw(eye_dx=2), draw(eye_dx=2, tilt=-1),
    ]
    poses["eat"] = [
        draw(eye="happy", mth="none", cookie=16, tilt=1),
        draw(eye="happy", mth="none", cookie=13, crumbs=True),
        draw(eye="open", mth="none", cookie=10, tilt=-1),
        draw(eye="happy", mth="none", cookie=8, crumbs=True),
    ]
    poses["pout"] = [
        draw(sx=1.06, sy=0.96, eye="angry", mth="frown", ox=-1, anger=2),
        draw(sx=1.06, sy=0.96, eye="angry", mth="frown", ox=1, anger=3),
    ]

    # --- pose khas per karakter ---
    def spin(img):  # 4 sudut, searah jarum jam
        return [img.rotate(-90 * k) for k in range(4)]

    if name == "bobo":   # berguling seperti bola
        poses["roll"] = spin(draw(dy=-1, sy=0.95, eye="happy", mth="smile", foot_drop=-3, arms="down"))
    if name == "kiko":   # salto
        poses["flip"] = spin(draw(dy=-1, sx=0.95, arms="out", eye="happy", mth="open", foot=(2, 2)))
    return poses


def build_char(name):
    global OUT_DIR
    set_style(name)
    OUT_DIR = os.path.join(CHAR_ROOT, name, "sprites")
    os.makedirs(OUT_DIR, exist_ok=True)
    for f in os.listdir(OUT_DIR):
        if f.endswith(".png"):
            os.remove(os.path.join(OUT_DIR, f))
    poses = build_poses(name)
    total = sum(save(pose, frames) for pose, frames in poses.items())
    print(f"{name}: {total} frame disimpan di {os.path.abspath(OUT_DIR)}")
    return poses


if __name__ == "__main__":
    names = sys.argv[1:] or list(STYLES)
    for n in names:
        build_char(n)
