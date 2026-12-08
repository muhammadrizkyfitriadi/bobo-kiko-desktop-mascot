"""Utilitas warna murni (dipakai theme.py dan ui_themes.py; terpisah agar tidak ada impor melingkar)."""
DEFAULT_ACCENT = "#8dbf7a"


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def valid(s):
    try:
        if isinstance(s, str) and len(s) == 7 and s[0] == "#":
            _rgb(s)
            return s
    except ValueError:
        pass
    return DEFAULT_ACCENT


def mix(a, b, t):
    ra, rb = _rgb(a), _rgb(b)
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(ra, rb))


def lighten(h, t=0.55):
    return mix(h, "#ffffff", t)


def darken(h, t=0.25):
    return mix(h, "#000000", t)
