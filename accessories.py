"""Aksesori untuk maskot (murni Python, tanpa Qt): menghitung kotak-kotak piksel yang digambar di atas sprite.

Sprite panda berbentuk bola, jadi posisi aksesori diambil dari kotak pembatas tubuh (body_bbox):
topi di atas kepala (di antara telinga), kacamata di garis mata, syal di bawah wajah.
`shapes(item, bbox, scale, accent)` -> [(x, y, w, h, (r, g, b, a))] dalam koordinat piksel jendela maskot.
"""

ITEMS = {                       # kunci -> label menu
    "topi": "🧢  Topi",
    "mahkota": "👑  Mahkota",
    "kacamata": "👓  Kacamata",
    "kacamata hitam": "🕶  Kacamata hitam",
    "syal": "🧣  Syal",
}
ALIASES = {"sunglasses": "kacamata hitam", "scarf": "syal", "crown": "mahkota", "hat": "topi", "kacamata item": "kacamata hitam",
           "kacamata gelap": "kacamata hitam", "kupluk": "topi", "peci": "topi", "kaca mata": "kacamata"}

HIDE_POSES = {"roll", "flip"}               # sprite diputar: kepala tidak di atas, jadi aksesori disembunyikan
HIDE_POSES_BY_ITEM = {"syal": {"roll", "flip", "eat"}}

PALETTE = {
    "K": (58, 40, 64, 255), "W": (255, 255, 255, 255), "R": (226, 66, 84, 255), "Y": (255, 205, 70, 255),
    "B": (80, 160, 255, 255), "L": (200, 230, 255, 140), "D": (40, 30, 52, 255), "H": (255, 255, 255, 200),
}

HAT = [
    "......KK......",
    ".....KWWK.....",
    "....KKKKKK....",
    "...KRRRRRRK...",
    "..KRRRRRRRRK..",
    "..KRRRRRRRRK..",
    ".KWWWWWWWWWWK.",
    ".KKKKKKKKKKKK.",
]
CROWN = [
    ".K.....K.....K.",
    "KYK...KYK...KYK",
    "KYYK.KYYYK.KYYK",
    "KYYYKYYYYYKYYYK",
    "KYYYYYYYYYYYYYK",
    "KYYRYYYBYYYRYYK",
    "KKKKKKKKKKKKKKK",
]
_LENS = [
    "..KKKKK..",
    ".KLLLLLK.",
    "KLLLLLLLK",
    "KLLLLLLLK",
    "KLLLLLLLK",
    "KLLLLLLLK",
    ".KLLLLLK.",
    "..KKKKK..",
]
_SUNLENS = [
    "..KKKKK..",
    ".KDDDDDK.",
    "KDHDDDDDK",
    "KDDDDDDDK",
    "KDDDDDDDK",
    "KDDDDDDDK",
    ".KDDDDDK.",
    "..KKKKK..",
]


def _glasses(lens):
    rows = []
    for i, r in enumerate(lens):
        mid = "KKKK" if i == 3 else "...."
        side = "KK" if i == 3 else ".."
        rows.append(side + r + mid + r + side)
    return rows


GLASSES = _glasses(_LENS)
SUNGLASSES = _glasses(_SUNLENS)


def body_bbox(rgba, w, h):
    """Kotak pembatas tubuh panda (x0, y0, x1, y1) dari byte RGBA8888 (w*h*4), eksklusif x1/y1.
    Efek berwarna (Z tidur, kilau, bambu, pipi) diabaikan: hanya piksel keabu-abuan/putih/hitam yang dihitung.
    None bila kosong."""
    x0, y0, x1, y1 = w, h, -1, -1
    stride = w * 4
    for y in range(h):
        base = y * stride
        for x in range(w):
            i = base + x * 4
            if rgba[i + 3] < 128:
                continue
            r, g, b = rgba[i], rgba[i + 1], rgba[i + 2]
            if max(r, g, b) - min(r, g, b) > 48:
                continue
            if x < x0:
                x0 = x
            if x > x1:
                x1 = x
            if y < y0:
                y0 = y
            if y > y1:
                y1 = y
    if x1 < 0:
        return None
    return (x0, y0, x1 + 1, y1 + 1)


def normalize(name):
    n = (name or "").strip().lower()
    n = ALIASES.get(n, n)
    return n if n in ITEMS else None


def visible(item, pose):
    return pose not in HIDE_POSES_BY_ITEM.get(item, HIDE_POSES)


def _bitmap_rects(rows, left, top, scale, palette=PALETTE):
    out = []
    for ry, row in enumerate(rows):
        x = 0
        while x < len(row):
            ch = row[x]
            if ch == ".":
                x += 1
                continue
            e = x
            while e < len(row) and row[e] == ch:
                e += 1
            out.append((left + x * scale, top + ry * scale, (e - x) * scale, scale, palette[ch]))
            x = e
    return out


def _scarf(width, scale, accent):
    """Pita syal selebar `width` px (dalam piksel sprite) + ekor menggantung di sisi kanan."""
    main = tuple(accent) + (255,)
    light = tuple(min(255, int(c + (255 - c) * 0.45)) for c in accent) + (255,)
    k = PALETTE["K"]
    pal = {"K": k, "S": main, "T": light}
    w = max(16, int(width))
    rows = ["." + "K" * (w - 2) + "."]
    for i in range(4):
        cells = []
        for x in range(w):
            if x in (0, w - 1):
                cells.append("K")
            else:
                cells.append("T" if (x // 3 + i) % 4 == 0 else "S")
        rows.append("".join(cells))
    rows.append("." + "K" * (w - 2) + ".")
    # ekor
    tail = w - 9
    for i in range(7):
        r = ["."] * w
        r[tail] = "K"
        for x in range(tail + 1, tail + 5):
            r[x] = "T" if i % 3 == 0 else "S"
        r[tail + 5] = "K"
        rows.append("".join(r))
    rows.append("".join("K" if tail <= x <= tail + 5 else "." for x in range(w)))
    return rows, pal


def shapes(item, bbox, scale=1, accent=(255, 143, 179)):
    """Daftar persegi (x, y, w, h, rgba) untuk `item` di atas tubuh dengan kotak `bbox`."""
    if bbox is None or item not in ITEMS:
        return []
    x0, y0, x1, y1 = bbox
    bw, bh = x1 - x0, y1 - y0
    cx = (x0 + x1) / 2.0
    s = max(1, int(scale))
    if item in ("topi", "mahkota"):
        rows = HAT if item == "topi" else CROWN
        left = int(round(cx - len(rows[0]) * s / 2.0))
        top = int(round(y0 + 0.24 * bh - len(rows) * s))
        return _bitmap_rects(rows, left, top, s)
    if item in ("kacamata", "kacamata hitam"):
        rows = GLASSES if item == "kacamata" else SUNGLASSES
        left = int(round(cx - len(rows[0]) * s / 2.0))
        top = int(round(y0 + 0.45 * bh - len(rows) * s / 2.0))
        return _bitmap_rects(rows, left, top, s)
    if item == "syal":
        rows, pal = _scarf(bw / s * 0.62, s, accent)
        left = int(round(cx - len(rows[0]) * s / 2.0))
        top = int(round(y0 + 0.66 * bh))
        return _bitmap_rects(rows, left, top, s, pal)
    return []
