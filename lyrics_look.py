"""Tampilan huruf lirik (murni Python): font, warna, garis tepi, transparansi, tebal, latar. Dipakai pengaturan, chat, dan overlay."""
import re

FONTS = ["Segoe UI", "Comic Sans MS", "Trebuchet MS", "Georgia", "Consolas", "Courier New", "Impact", "Arial Black"]
FONT_ALIAS = {"Segoe UI": ("segoe", "bawaan", "standar", "normal"), "Comic Sans MS": ("comic", "komik", "lucu"), "Trebuchet MS": ("trebuchet",),
              "Georgia": ("georgia", "serif", "klasik"), "Consolas": ("consolas", "kode", "mono"), "Courier New": ("courier", "mesin tik", "ketik"),
              "Impact": ("impact", "tegas"), "Arial Black": ("arial", "arial black", "gemuk")}
AUTO = "otomatis"
COLORS = {AUTO: None, "putih": "#ffffff", "kuning": "#ffe45c", "pink": "#ff9ac8", "biru": "#7cc8ff", "hijau": "#8be58b",
          "oranye": "#ffab5e", "ungu": "#c9a6ff", "merah": "#ff6b6b", "hitam": "#222222"}
COLOR_ALIAS = {"putih": ("putih", "white"), "kuning": ("kuning", "emas"), "pink": ("pink", "merah muda", "jambu"), "biru": ("biru", "langit"),
               "hijau": ("hijau", "bambu"), "oranye": ("oranye", "jingga", "jeruk"), "ungu": ("ungu", "lavender"), "merah": ("merah",),
               "hitam": ("hitam", "gelap"), AUTO: ("otomatis", "auto", "warna maskot", "sesuai maskot")}
DEFAULTS = {"lyrics_font": "Segoe UI", "lyrics_color": AUTO, "lyrics_outline": 5, "lyrics_opacity": 100, "lyrics_bold": True, "lyrics_bg": False}


def clean_font(f):
    return f if f in FONTS else DEFAULTS["lyrics_font"]


def clean_color(c):
    return c if c in COLORS else AUTO


def clean_outline(n):
    try:
        return max(0, min(10, int(n)))
    except Exception:
        return DEFAULTS["lyrics_outline"]


def clean_opacity(n):
    try:
        return max(30, min(100, int(n)))
    except Exception:
        return 100


def font_from_words(clean):
    for name, aliases in FONT_ALIAS.items():
        if any(re.search(r"\b" + re.escape(a) + r"\b", clean) for a in aliases):
            return name
    return None


def color_from_words(clean):
    for name, aliases in COLOR_ALIAS.items():
        if any(re.search(r"\b" + re.escape(a) + r"\b", clean) for a in aliases):
            return name
    return None


def luminance(hexcolor):
    h = (hexcolor or "#000000").lstrip("#")
    try:
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except Exception:
        return 0.0
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0


def resolve_color(name, accent_fallback):
    """Nama warna -> hex; 'otomatis' -> None (pemanggil memakai warna aksen maskot)."""
    return COLORS.get(clean_color(name))
