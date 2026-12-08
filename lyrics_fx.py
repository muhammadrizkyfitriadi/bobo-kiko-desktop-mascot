"""Gerak & tata letak lirik melayang (murni Python, tanpa Qt). Overlay hanya menggambar hasil state()."""
import math

STYLES = ["mulut", "asap", "karaoke", "melintas"]
STYLE_LABEL = {"mulut": "Dari mulut maskot 🐼", "asap": "Asap dari widget musik 💨", "karaoke": "Pita karaoke 🎤", "melintas": "Melintas di layar ➡"}
STYLE_ALIAS = {"mulut": ("mulut", "maskot", "nyanyi", "bernyanyi", "duet"), "asap": ("asap", "widget", "melayang", "mengepul"),
               "karaoke": ("karaoke", "pita"), "melintas": ("melintas", "lewat", "geser", "danmaku", "berjalan")}


POSITIONS = ["otomatis", "atas-kiri", "atas", "atas-kanan", "kiri", "tengah", "kanan", "bawah-kiri", "bawah", "bawah-kanan"]
POS_LABEL = {"otomatis": "Otomatis (sesuai gaya)", "atas-kiri": "↖ Atas kiri", "atas": "⬆ Atas", "atas-kanan": "↗ Atas kanan",
             "kiri": "⬅ Kiri", "tengah": "⏺ Tengah", "kanan": "➡ Kanan", "bawah-kiri": "↙ Bawah kiri", "bawah": "⬇ Bawah",
             "bawah-kanan": "↘ Bawah kanan"}
DEFAULT_MARGIN = 60
LANE_GAP = 0.085


def pos_from_words(clean):
    """Teks (huruf kecil, tanpa tanda baca) -> kunci posisi atau None. Contoh: 'kiri atas' -> 'atas-kiri', 'di bawah' -> 'bawah'."""
    import re
    if re.search(r"\botomatis\b|\bauto\b|\bsesuai gaya\b|\bsemula\b", clean):
        return "otomatis"
    v = "atas" if re.search(r"\batas\b", clean) else "bawah" if re.search(r"\bbawah\b", clean) else None
    h = "kiri" if re.search(r"\bkiri\b", clean) else "kanan" if re.search(r"\bkanan\b", clean) else None
    if v and h:
        return f"{v}-{h}"
    if v or h:
        return v or h
    if re.search(r"\btengah\b|\bsenter\b|\bmiddle\b", clean):
        return "tengah"
    return None


def clean_pos(p):
    return p if p in POSITIONS else "otomatis"


def clean_margin(m):
    try:
        return max(0, min(400, int(m)))
    except Exception:
        return DEFAULT_MARGIN


def ease_out_cubic(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def ease_out_back(t):
    t = max(0.0, min(1.0, t))
    c1 = 1.70158
    return 1 + (c1 + 1) * (t - 1) ** 3 + c1 * (t - 1) ** 2


def tempo(text, dur):
    """Karakter per detik -> frekuensi goyangan (Hz): baris cepat bergoyang cepat."""
    cps = len(text) / max(1.0, dur)
    return 0.5 + min(14.0, cps) * 0.08


class Floater:
    def __init__(self, text, style, born, dur, origin, color, seed=0, tw=0, lane=0, rank=0, side=1, vdir=-1, align=0, margin=DEFAULT_MARGIN):
        self.text, self.style, self.born, self.dur = text, style, born, dur
        self.origin, self.color, self.seed, self.tw, self.lane, self.rank, self.side = origin, color, seed, tw, lane, rank, side
        self.vdir, self.align, self.margin = vdir, align, margin
        self.hz = tempo(text, dur)
        self.life = life_of(style, dur, tw)

    def alive(self, now):
        return now - self.born < self.life


def life_of(style, dur, tw=0, screen_w=1920):
    if style == "karaoke":
        return dur + 1.2
    if style == "melintas":
        return max(7.0, (screen_w + tw) / 260.0)
    if style == "asap":
        return max(5.5, dur + 3.5)
    return max(5.0, dur + 2.5)


def state(f, now, W, H):
    """-> dict(x, y, alpha, scale, rot, progress) : pusat teks dalam piksel layar."""
    a = max(0.0, now - f.born)
    u = min(1.0, a / f.life)
    ox, oy = f.origin
    sway = math.sin(2 * math.pi * f.hz * a + f.seed)
    pop = ease_out_back(a / 0.35)
    fade_in = min(1.0, a / 0.15)
    if f.style == "mulut":
        x = ox + f.side * 36 * ease_out_cubic(u) + (10 + 26 * u) * sway
        y = oy - 26 - 150 * ease_out_cubic(u)
        alpha = fade_in * (1.0 if u < 0.62 else max(0.0, 1 - (u - 0.62) / 0.38))
        return dict(x=x, y=y, alpha=alpha, scale=pop, rot=4.0 * sway, progress=1.0)
    if f.style == "asap":
        x = ox + 46 * math.sin(2 * math.pi * f.hz * 0.6 * a + f.seed) * (0.4 + u)
        y = oy + f.vdir * (20 + 220 * ease_out_cubic(u))
        alpha = fade_in * 0.92 * (1.0 if u < 0.35 else max(0.0, 1 - (u - 0.35) / 0.65))
        return dict(x=x, y=y, alpha=alpha, scale=0.8 + 0.5 * ease_out_cubic(u), rot=3.0 * sway, progress=1.0)
    if f.style == "karaoke":
        base_y = oy + f.vdir * f.rank * 46
        half = f.tw / 2.0 + 24
        if f.align < 0:
            x = ox + half
        elif f.align > 0:
            x = ox - half
        else:
            x = ox
        x = max(half + 4, min(W - half - 4, x))
        alpha = fade_in * (1.0 if f.rank == 0 else 0.45) * (1.0 if a < f.life - 0.4 else max(0.0, (f.life - a) / 0.4))
        sc = (pop if f.rank == 0 else 1.0) * (1.0 if f.rank == 0 else 0.78)
        return dict(x=x, y=base_y, alpha=alpha, scale=sc, rot=0.0, progress=min(1.0, a / max(0.5, f.dur)))
    # melintas: dari kanan ke kiri
    span = W + f.tw + 120
    x = W + f.tw / 2.0 + 60 - span * u
    y = oy + H * LANE_GAP * (f.lane % 3) + 7 * sway
    alpha = min(1.0, a / 0.3) * (1.0 if u < 0.94 else max(0.0, (1 - u) / 0.06))
    return dict(x=x, y=y, alpha=alpha, scale=1.0, rot=0.0, progress=1.0)


# ----------------------------------------------------------------------------- asal kemunculan
def effective_style(style, n_mascots):
    """Gaya 'mulut' butuh maskot yang tampil; bila tak ada, jatuh ke 'asap'."""
    if style not in STYLES:
        style = "mulut"
    return "asap" if style == "mulut" and n_mascots == 0 else style


def layout(style, idx, mascot_rects, widget_rect, screen, pos="otomatis", margin=DEFAULT_MARGIN):
    """Seperti pick_origin tetapi menghormati posisi pilihan. -> (ox, oy, side, vdir, align).
    vdir: arah naik(-1)/turun(+1) untuk asap & tumpukan karaoke; align: -1 rata kiri, 0 tengah, 1 rata kanan (karaoke).
    'mulut' selalu mengikuti mulut maskot (posisi tidak berlaku)."""
    sx, sy, W, H = screen
    pos = clean_pos(pos)
    ox, oy, side = pick_origin(style, idx, mascot_rects, widget_rect, screen)
    if style == "mulut" and mascot_rects:
        return ox, oy, side, -1, 0
    if pos == "otomatis":
        if style == "melintas":
            return sx + W / 2.0, sy + H * 0.16, 1, -1, 0
        if style == "asap" and not widget_rect:
            return ox, oy, side, -1, 0
        if style == "asap":
            return ox, oy, side, -1, 0
        return ox, oy, side, -1, 0
    m = clean_margin(margin)
    v = "atas" if pos.startswith("atas") else "bawah" if pos.startswith("bawah") else "tengah"
    h = "kiri" if pos.endswith("kiri") else "kanan" if pos.endswith("kanan") else "tengah"
    ax = sx + m if h == "kiri" else sx + W - m if h == "kanan" else sx + W / 2.0
    align = -1 if h == "kiri" else 1 if h == "kanan" else 0
    if style == "melintas":
        g = H * LANE_GAP
        top = sy + m + 20 if v == "atas" else sy + H / 2.0 - g if v == "tengah" else sy + H - m - 20 - 2 * g
        return sx + W / 2.0, top, 1, -1, 0
    ay = sy + m + 30 if v == "atas" else sy + H / 2.0 if v == "tengah" else sy + H - m - 30
    vdir = 1 if v == "atas" else -1
    if style == "asap":
        ax = min(max(ax, sx + 80), sx + W - 80)
        return ax, ay, (1 if h != "kanan" else -1), vdir, 0
    return ax, ay, 1, vdir, align


def pick_origin(style, idx, mascot_rects, widget_rect, screen):
    """mascot_rects: [(x, y, w, h)] maskot yang tampil; widget_rect: (x, y, w, h) widget musik/media yang terbuka atau None;
    screen: (sx, sy, W, H) layar tujuan. Semua koordinat GLOBAL. -> (ox, oy, side), side = arah geser (-1 kiri, 1 kanan).
    Baris ganjil/genap bergantian antar maskot (duet)."""
    sx, sy, W, H = screen
    if style == "mulut" and mascot_rects:
        x, y, w, h = mascot_rects[idx % len(mascot_rects)]
        cx = x + w / 2.0
        return cx, y + h * 0.42, (1 if cx < sx + W / 2 else -1)
    if style == "asap":
        if widget_rect:
            x, y, w, h = widget_rect
            return x + w / 2.0, y + 8, 1 if idx % 2 == 0 else -1
        return sx + W * 0.14, sy + H * 0.84, 1
    return sx + W / 2.0, sy + H * 0.86, 1
