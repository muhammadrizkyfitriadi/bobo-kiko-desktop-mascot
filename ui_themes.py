"""Daftar tema tampilan (murni Python). Tiap tema = kumpulan 'token' (warna, garis, sudut, huruf, kerapatan, TATA LETAK menu, latar)
yang dipakai theme.py (QSS), ui_backdrop.py (latar), gelembung & lirik (lukisan), dan jendela Pengaturan (mode navigasi).
Menambah tema baru = satu entri di THEMES + satu di _derive() + ekstra QSS di theme.py + bentuk latar di ui_backdrop.py."""
import re

import theme_color_utils as cu

STYLES = ["kawaii", "kaca", "pixel", "gelap", "neon", "kertas", "aqua", "retro", "terminal", "hutan"]
STYLE_LABEL = {"kawaii": "🌸 Kawaii pastel", "kaca": "🪟 Kaca", "pixel": "👾 Pixel retro", "gelap": "🌙 Gelap ringkas",
               "neon": "🌃 Neon synthwave", "kertas": "📓 Kertas catatan", "aqua": "🌊 Aqua laut", "retro": "🍂 Retro 70-an",
               "terminal": "🖥️ Terminal", "hutan": "🌲 Hutan"}
STYLE_INFO = {"kawaii": "RAMAI & ceria: semua serba bulat, pastel menyala, hiasan hati/bunga, huruf lucu, menu daftar besar di kiri.",
              "kaca": "LEGA & tenang: kaca bening, huruf tipis, banyak ruang kosong, menu berupa deretan ikon ramping di kiri.",
              "pixel": "KOTAK & tegas: hijau ala Game Boy, garis tebal, bayangan keras, huruf mesin ketik, menu berupa tab di atas.",
              "gelap": "RINGKAS & teknis: gelap pekat, rapat, aksen tipis menyala, menu kecil di kiri tanpa hiasan.",
              "neon": "MENYALA: ungu-gelap dengan cahaya neon, jaring synthwave & matahari, menu di sisi KANAN.",
              "kertas": "HANGAT & manual: kertas bergaris, tulisan tangan, kartu seperti sticky note, tanda sorot stabilo.",
              "aqua": "SEGAR: biru-tosca bergradasi, ombak di bawah, tombol pil, header biru laut.",
              "retro": "NOSTALGIK: krem-cokelat-oranye, huruf serif tebal, garis pelangi 70-an, sudut membulat tebal.",
              "terminal": "HACKER: hitam pekat, hijau fosfor, huruf mesin, tanpa hiasan selain garis pindai.",
              "hutan": "TENANG: hijau lumut & kayu, daun-daun, huruf serif lembut, kartu seperti papan kayu."}
STYLE_ALIAS = {"kawaii": ("kawaii", "pastel", "lucu", "imut", "manis", "ceria"),
               "kaca": ("kaca", "glass", "glassmorphism", "bening", "tenang", "lega"),
               "pixel": ("pixel", "piksel", "retro", "game", "8bit", "gameboy"),
               "gelap": ("gelap", "dark", "hitam", "malam", "minimalis", "minimal", "ringkas"),
               "neon": ("neon", "cyber", "cyberpunk", "synthwave", "retrowave", "vaporwave", "futuristik"),
               "kertas": ("kertas", "buku", "catatan", "notebook", "sketsa", "tulisan tangan", "manual"),
               "aqua": ("aqua", "laut", "samudra", "ocean", "ombak", "biru laut", "segar"),
               "retro": ("retro 70an", "retro 70", "70an", "70-an", "vintage", "nostalgia", "nostalgik", "jadul"),
               "terminal": ("terminal", "hacker", "peretas", "console", "konsol", "matrix", "cmd"),
               "hutan": ("hutan", "forest", "alam", "daun", "kayu")}

ROUNDS = ["tema", "kotak", "sedang", "bulat"]
ROUND_LABEL = {"tema": "Sesuai tema", "kotak": "Kotak", "sedang": "Sedang", "bulat": "Sangat bulat"}
ROUND_RADII = {"kotak": (0, 0, 0), "sedang": (6, 8, 10), "bulat": (14, 18, 26)}
FONTS = ["tema", "Segoe UI", "Comic Sans MS", "Trebuchet MS", "Georgia", "Consolas", "Courier New", "Segoe Print", "Bahnschrift"]
DENSITIES = ["normal", "lega", "padat"]
DENSITY_SCALE = {"normal": 1.0, "lega": 1.3, "padat": 0.75}
MAX_SIZE = 6
NAV_MODES = ["list", "rail", "top", "compact", "right"]   # daftar lebar kiri | deretan ikon kiri | tab atas | daftar ringkas kiri | daftar kanan

_SANS = "'Segoe UI', 'Noto Sans', 'Helvetica Neue', sans-serif"
_MONO = "'Cascadia Mono', 'Consolas', 'Courier New', monospace"
_CUTE = "'Comic Sans MS', 'Chalkboard SE', 'Segoe UI', sans-serif"
_LIGHT = "'Segoe UI Light', 'Segoe UI Variable Display', 'Segoe UI', 'Noto Sans', sans-serif"
_TECH = "'Bahnschrift', 'Segoe UI Semibold', 'Segoe UI', sans-serif"
_HAND = "'Segoe Print', 'Ink Free', 'Bradley Hand ITC', 'Comic Sans MS', cursive"

THEMES = {
    # ---- 🌸 RAMAI: pastel menyala mengikuti warna aksen, sangat bulat, huruf lucu, besar, rapat-ceria
    "kawaii": dict(muted="#7a5a78", sysbg_t=0.8, bw=3, radii=(18, 22, 30), font=_CUTE, dark=False, fs_adj=1, dens=1.1, nav="list",
                   shadow=(4, "rgba(120,60,110,80)"), bubble_r=22, fade_ms=260, hard=False),
    # ---- 🪟 LEGA: kaca, huruf tipis, banyak ruang, menu hanya ikon
    "kaca": dict(text="#222a3d", line="rgba(255, 255, 255, 210)", on_acc="#1d2536", muted="#586079", paper="#e6ecf8", cream="rgba(255, 255, 255, 150)",
                 field="rgba(255, 255, 255, 190)", sysbg="rgba(255, 255, 255, 120)", hover="rgba(255, 255, 255, 120)", scroll="rgba(255, 255, 255, 190)",
                 dis_bg="rgba(255, 255, 255, 90)", dis_bd="rgba(255, 255, 255, 140)", dis_fg="#8e96ad", sep="rgba(255, 255, 255, 170)",
                 err_bg="rgba(255, 220, 220, 200)", err_bd="rgba(230, 120, 120, 200)", err_fg="#8a2b22", bw=1, radii=(14, 20, 28),
                 font=_LIGHT, dark=False, light_t=0.7, shadow=(0, "rgba(40,60,120,50)"), bubble_r=20, glass=True, fade_ms=420, fs_adj=1, dens=1.35,
                 nav="rail", o_line="#9fb0d8", o_text="#222a3d", o_off=(200, 210, 232), o_knob="#ffffff", o_fill="#f4f7ff", o_fill_a=225, o_lyr="#222a3d"),
    # ---- 👾 KOTAK: hijau Game Boy, garis tebal, tab atas
    "pixel": dict(text="#10300f", line="#10300f", on_acc="#10300f", muted="#3f5f3a", paper="#c7d9a0", cream="#e4efc0", field="#f3f8dc",
                  sysbg="#b3c88a", hover="rgba(16, 48, 15, 45)", scroll="#10300f", dis_bg="#b8c994", dis_bd="#7e9468", dis_fg="#6f8a5c",
                  sep="#10300f", err_bg="#ecd3a4", err_bd="#10300f", err_fg="#5a1a0a", bw=3, radii=(0, 0, 0), font=_MONO, dark=False, light_t=0.5,
                  shadow=(4, "rgba(16,48,15,255)"), bubble_r=0, hard=True, fs_adj=-1, fade_ms=0, mix_paper=True, dens=0.95, nav="top",
                  o_line="#10300f", o_text="#10300f", o_off=(160, 184, 120), o_knob="#f3f8dc", o_fill="#e4efc0", o_fill_a=255, o_lyr="#10300f"),
    # ---- 🌙 RINGKAS: gelap pekat, rapat, huruf teknis kecil, menu ringkas
    "gelap": dict(text="#dfe2ee", line="#2b2e3a", on_acc="#0c0d11", muted="#8b8fa6", paper="#0f1014", cream="#181a21", field="#0c0d11",
                  sysbg="#20222b", hover="rgba(255, 255, 255, 22)", scroll="#2b2e3a", dis_bg="#1b1d24", dis_bd="#272a34", dis_fg="#5d6072",
                  sep="#262935", err_bg="#33191e", err_bd="#7d3a42", err_fg="#ffb3ba", bw=1, radii=(3, 4, 6), font=_TECH, dark=True, light_t=0.0,
                  shadow=(2, "rgba(0,0,0,150)"), bubble_r=5, fade_ms=120, fs_adj=-1, dens=0.78, nav="compact", o_line="#3a3e4e", o_text="#dfe2ee",
                  o_off=(48, 51, 66), o_knob="#dfe2ee", o_fill="#181a21", o_fill_a=245, o_lyr="#05060a"),
    # ---- 🌃 MENYALA: neon di atas ungu-gelap, menu di kanan
    "neon": dict(text="#ece8ff", line="#ff2bd6", on_acc="#07030f", muted="#a79cd6", paper="#0a0614", cream="#150b2b", field="#0d0720",
                 sysbg="#1c1038", hover="rgba(255, 43, 214, 40)", scroll="#5b2a8f", dis_bg="#170d2c", dis_bd="#35205a", dis_fg="#6a5c99",
                 sep="#3a1d66", err_bg="#2a0f26", err_bd="#ff2bd6", err_fg="#ff9ae9", bw=2, radii=(0, 0, 0), font=_TECH, dark=True, light_t=0.0,
                 shadow=(0, "rgba(255,43,214,120)"), bubble_r=0, glow=True, fade_ms=200, fs_adj=0, dens=1.0, nav="right",
                 o_line="#ff2bd6", o_text="#ece8ff", o_off=(54, 32, 90), o_knob="#ece8ff", o_fill="#150b2b", o_fill_a=240, o_lyr="#0a0614"),
    # ---- 📓 HANGAT: kertas bergaris, tulisan tangan, sticky note
    "kertas": dict(text="#26385c", line="#26385c", on_acc="#26385c", muted="#7b7466", paper="#fbf6e6", cream="#fff7b8", field="#ffffff",
                   sysbg="#efe6c8", hover="rgba(38, 56, 92, 28)", scroll="#c9bf9f", dis_bg="#efe9d4", dis_bd="#c9bf9f", dis_fg="#a39a82",
                   sep="#9ec3e6", err_bg="#ffd9d0", err_bd="#c0574a", err_fg="#8a2b22", bw=1, radii=(2, 3, 5), font=_HAND, dark=False, light_t=0.5,
                   shadow=(3, "rgba(80,70,40,70)"), bubble_r=3, fade_ms=240, fs_adj=1, dens=1.1, nav="list", marker=True,
                   o_line="#26385c", o_text="#26385c", o_off=(205, 196, 168), o_knob="#fffdf0", o_fill="#fff7b8", o_fill_a=255, o_lyr="#26385c"),
    # ---- 🌊 SEGAR: gradasi laut, tombol pil, header biru
    "aqua": dict(text="#0b3a52", line="#2a8fb5", on_acc="#04283a", muted="#4f7d92", paper="#dff4fb", cream="#f4fcff", field="#ffffff",
                 sysbg="#c4e8f4", hover="rgba(42, 143, 181, 36)", scroll="#7cc4de", dis_bg="#d2ebf4", dis_bd="#a6d2e2", dis_fg="#7fa6b8",
                 sep="#a6d6e8", err_bg="#ffe1dc", err_bd="#e07a6a", err_fg="#8a2b22", bw=2, radii=(14, 18, 24), font=_SANS, dark=False, light_t=0.55,
                 shadow=(2, "rgba(10,70,100,70)"), bubble_r=18, fade_ms=300, fs_adj=0, dens=1.05, nav="list",
                 o_line="#2a8fb5", o_text="#0b3a52", o_off=(170, 214, 230), o_knob="#ffffff", o_fill="#f4fcff", o_fill_a=250, o_lyr="#04283a",
                 side_bg="#bfe6f3", hdr_bg="#2a8fb5"),
    # ---- 🍂 NOSTALGIK: krem-cokelat-oranye, serif tebal
    "retro": dict(text="#4a2a14", line="#6b3a1a", on_acc="#3a1f0c", muted="#8a6a4e", paper="#f6e7c8", cream="#fbf0d8", field="#fffaf0",
                  sysbg="#ecd6a8", hover="rgba(107, 58, 26, 34)", scroll="#c79a5e", dis_bg="#eadbb8", dis_bd="#c9b28a", dis_fg="#a8916c",
                  sep="#d7b97e", err_bg="#f8d6c4", err_bd="#b5482a", err_fg="#7a2410", bw=3, radii=(10, 14, 22), font="'Georgia', 'Palatino Linotype', 'Times New Roman', serif",
                  dark=False, light_t=0.5, shadow=(3, "rgba(74,42,20,120)"), bubble_r=16, fade_ms=200, fs_adj=1, dens=1.1, nav="list",
                  o_line="#6b3a1a", o_text="#4a2a14", o_off=(214, 190, 150), o_knob="#fffaf0", o_fill="#fbf0d8", o_fill_a=255, o_lyr="#4a2a14",
                  side_bg="#e3b86a", hdr_bg="#d9822b"),
    # ---- 🖥️ HACKER: hitam & hijau fosfor
    "terminal": dict(text="#3dff7a", line="#1f9d4a", on_acc="#001a08", muted="#2fbf5e", paper="#000000", cream="#04100a", field="#000000",
                     sysbg="#06180d", hover="rgba(61, 255, 122, 26)", scroll="#1f9d4a", dis_bg="#030c06", dis_bd="#0f4a24", dis_fg="#1c7a3c",
                     sep="#0f4a24", err_bg="#1a0505", err_bd="#ff4d4d", err_fg="#ff8a8a", bw=1, radii=(0, 0, 0), font=_MONO, dark=True, light_t=0.0,
                     shadow=(0, "rgba(0,0,0,0)"), bubble_r=0, fade_ms=0, fs_adj=0, dens=0.85, nav="compact",
                     o_line="#1f9d4a", o_text="#3dff7a", o_off=(15, 74, 36), o_knob="#3dff7a", o_fill="#000000", o_fill_a=245, o_lyr="#000000",
                     side_bg="#000000", hdr_bg="#000000", accent_fixed="#3dff7a"),
    # ---- 🌲 TENANG: lumut & kayu
    "hutan": dict(text="#2b3a24", line="#5c4326", on_acc="#1d2a16", muted="#6e7a5c", paper="#d9e2c0", cream="#ecf1d8", field="#f8faee",
                  sysbg="#c4d1a4", hover="rgba(92, 67, 38, 30)", scroll="#8a9a64", dis_bg="#cfd8b4", dis_bd="#a9b78a", dis_fg="#8a9672",
                  sep="#b5c48f", err_bg="#f3d9c4", err_bd="#a8552a", err_fg="#6e2c10", bw=2, radii=(8, 10, 14), font="'Georgia', 'Cambria', serif",
                  dark=False, light_t=0.45, shadow=(3, "rgba(60,45,20,110)"), bubble_r=12, fade_ms=260, fs_adj=0, dens=1.05, nav="right",
                  o_line="#5c4326", o_text="#2b3a24", o_off=(180, 194, 146), o_knob="#f8faee", o_fill="#ecf1d8", o_fill_a=252, o_lyr="#2b3a24",
                  side_bg="#a9ba7e", hdr_bg="#7a5a34"),
}


def clean_style(s):
    return s if s in STYLES else "kawaii"


def clean_round(r):
    return r if r in ROUNDS else "tema"


def clean_font(f):
    return f if f in FONTS else "tema"


def clean_density(d):
    return d if d in DENSITIES else "normal"


def clean_size(n):
    try:
        return max(-2, min(MAX_SIZE, int(n)))
    except Exception:
        return 0


def style_from_words(clean):
    """Alias terpanjang yang cocok menang (mis. 'retro 70an' -> retro, bukan 'retro' milik pixel)."""
    best, blen = None, 0
    for name, aliases in STYLE_ALIAS.items():
        for a in aliases:
            if len(a) > blen and re.search(r"\b" + re.escape(a) + r"\b", clean):
                best, blen = name, len(a)
    return best


def _pad(v, h, k):
    return f"{max(1, round(v * k))}px {max(2, round(h * k))}px"


def _derive_kawaii(t, accent):
    """Kawaii: SEMUA permukaan ikut warna aksen (pastel menyala), garis & teks berwarna gelap dari aksen yang sama."""
    deep = cu.mix(accent, "#2a1030", 0.72)
    t.update(text=deep, line=cu.mix(accent, "#4a1d4a", 0.55), on_acc=deep, paper=cu.mix(accent, "#ffffff", 0.80), cream=cu.mix(accent, "#ffffff", 0.93),
             field="#ffffff", sysbg=cu.mix(accent, "#ffffff", 0.68), hover="rgba(90, 30, 90, 32)", scroll=cu.mix(accent, "#ffffff", 0.35),
             dis_bg=cu.mix(accent, "#ffffff", 0.75), dis_bd=cu.mix(accent, "#ffffff", 0.45), dis_fg=cu.mix(accent, "#6a4a6a", 0.4),
             sep=cu.mix(accent, "#ffffff", 0.55), err_bg="#ffe0e6", err_bd="#e07a90", err_fg="#8a1f3a", light_t=0.45)
    t.update(o_line=t["line"], o_text=deep, o_off=(235, 210, 225), o_knob="#ffffff", o_fill=t["cream"], o_fill_a=255, o_lyr=deep)


def build(style="kawaii", accent="#8dbf7a", round_="tema", font="tema", density="normal", size=0):
    """-> dict token lengkap (semua nilai str/angka/bool) untuk templat QSS, latar, gambar, dan tata letak menu."""
    style = clean_style(style)
    t = dict(THEMES[style])
    accent = cu.valid(accent)
    if t.get("accent_fixed"):
        accent = t["accent_fixed"]                             # terminal: selalu hijau fosfor
    if style == "kawaii":
        _derive_kawaii(t, accent)
    k = DENSITY_SCALE[clean_density(density)] * t.get("dens", 1.0)
    sz = clean_size(size)
    r_s, r_m, r_l = ROUND_RADII.get(clean_round(round_), t["radii"])
    fnt = t["font"] if clean_font(font) == "tema" else f"'{font}', {_SANS}"
    adj = t.get("fs_adj", 0) + sz
    dark = t["dark"]
    out = dict(t)
    out.update(
        style=style, accent=accent,
        accent_light=cu.mix(accent, t["paper"], 0.8) if dark else cu.mix(accent, t["cream"], 0.55) if t.get("mix_paper") else cu.lighten(accent, t.get("light_t", 0.6)),
        accent_dark=cu.lighten(accent, 0.25) if dark else cu.darken(accent, 0.3),
        r_s=r_s, r_m=r_m, r_l=r_l, font=fnt, round=clean_round(round_),
        fs_s=9 + adj, fs_n=10 + adj, fs_t=13 + adj, fs_xl=15 + adj, fs_b=24 + adj, fs_h=34 + adj,
        pad_b=_pad(6, 14, k), pad_f=_pad(4, 8, k), pad_i=_pad(7, 11, k), pad_n=_pad(9, 10, k), pad_g=f"{round(16 * k)}px {round(10 * k)}px {round(10 * k)}px {round(10 * k)}px",
        pad_c=_pad(4, 9, k), hard=bool(t.get("hard")), glass=bool(t.get("glass")), glow=bool(t.get("glow")), marker=bool(t.get("marker")),
        nav=t.get("nav", "list"), k=k,
    )
    if style == "neon":
        out["neon_b"] = "#ff2bd6" if cu.mix(accent, "#ff2bd6", 0.0) != "#ff2bd6" else "#00f0ff"
        out["line"] = accent                                   # garis neon = warna aksen pilihan
        out["hover"] = f"rgba({int(accent[1:3], 16)}, {int(accent[3:5], 16)}, {int(accent[5:7], 16)}, 45)"
        out["o_line"] = accent
        out["shadow"] = (0, f"rgba({int(accent[1:3], 16)}, {int(accent[3:5], 16)}, {int(accent[5:7], 16)}, 130)")
    out["base"] = t["paper"]
    out["root_bg"] = "transparent"                              # latar & pola digambar oleh ui_backdrop (paintEvent jendela)
    if t.get("glass"):
        out["side_bg"] = "rgba(255, 255, 255, 110)"
        out["hdr_bg"] = "rgba(255, 255, 255, 130)"
    elif style == "neon":
        out["side_bg"] = "rgba(10, 6, 20, 215)"
        out["hdr_bg"] = "#0a0614"
    elif dark:
        out["side_bg"] = "#12131a"
        out["hdr_bg"] = "#12131a"
    elif t.get("hard"):
        out["side_bg"] = t["sysbg"]
        out["hdr_bg"] = t["text"]
    elif style == "kertas":
        out["side_bg"] = "rgba(255, 247, 184, 150)"
        out["hdr_bg"] = "rgba(251, 246, 230, 235)"
    else:
        out["side_bg"] = out["accent_light"]
        out["hdr_bg"] = out["accent_light"]
    for k in ("side_bg", "hdr_bg"):
        if k in t:
            out[k] = t[k]
    out["paint"] = dict(
        fill=out["o_fill"], fill_a=out["o_fill_a"], line=out["o_line"], text=out["o_text"], off=out["o_off"], knob=out["o_knob"], lyr_ink=out["o_lyr"],
        bw=max(1, t["bw"]) if not t.get("glass") else 2,
        radius=t.get("bubble_r", 10) if clean_round(round_) == "tema" else r_m,
        shadow_dx=out["shadow"][0], shadow_rgba=out["shadow"][1], glass=bool(t.get("glass")), glow=bool(t.get("glow")), dark=dark, hard=bool(t.get("hard")),
        font=fnt.split(",")[0].strip("' "), accent=accent)
    return out
