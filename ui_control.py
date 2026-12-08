"""Kendali tema tampilan (murni Python): dipakai halaman Tampilan di Pengaturan dan perintah chat. Menyimpan ke AppSettings,
memperbarui keadaan tema (theme.set_ui) lalu memanggil `apply` (penerapan ulang QSS ke semua jendela)."""
import theme
import ui_themes as ut


class UiControl:
    def __init__(self, settings, apply=None):
        self.settings = settings
        self._apply = apply or (lambda: None)
        theme.load_ui(settings)

    # ----- baca
    def style(self):
        return theme.ui()["style"]

    def mode(self):
        return theme.ui()["mode"]

    def preset(self):
        return theme.ui()["preset"]

    def round(self):
        return theme.ui()["round"]

    def font(self):
        return theme.ui()["font"]

    def density(self):
        return theme.ui()["density"]

    def size(self):
        return theme.ui()["size"]

    # ----- tulis
    def _commit(self, key, ui_key, value):
        theme.set_ui(**{ui_key: value})
        if self.settings is not None:
            self.settings.set(key, theme.ui()[ui_key])
        try:
            self._apply()
        except Exception:
            pass

    def set_style(self, s):
        if s not in ut.STYLES:
            return "Tema tidak dikenal. Pilihan: " + ", ".join(ut.STYLE_LABEL[x] for x in ut.STYLES) + "."
        self._commit("ui_style", "style", s)
        return f"Tema tampilan: {ut.STYLE_LABEL[s]} — {ut.STYLE_INFO[s]}"

    def cycle_style(self):
        i = ut.STYLES.index(self.style())
        return self.set_style(ut.STYLES[(i + 1) % len(ut.STYLES)])

    def set_preset(self, name):
        if name not in theme.ACCENT_THEMES:
            return "Warna tidak dikenal. Pilihan: " + ", ".join(theme.ACCENT_THEMES) + "."
        theme.set_ui(preset=name, mode="seragam")
        if self.settings is not None:
            self.settings.set("ui_theme", name)
            self.settings.set("ui_accent_mode", "seragam")
        try:
            self._apply()
        except Exception:
            pass
        return f"Warna aksen {name} dipakai di semua jendela 🎨"

    def use_mascot_accent(self):
        self._commit("ui_accent_mode", "mode", "maskot")
        return "Warna chat & widget kembali mengikuti warna tiap maskot."

    def set_round(self, r):
        if r not in ut.ROUNDS:
            return "Pilihan sudut: " + ", ".join(ut.ROUNDS) + "."
        self._commit("ui_round", "round", r)
        return f"Bentuk sudut: {ut.ROUND_LABEL[r]}"

    def set_font(self, f):
        if f not in ut.FONTS:
            return "Huruf tidak dikenal. Pilihan: " + ", ".join(ut.FONTS) + "."
        self._commit("ui_font", "font", f)
        return "Huruf tampilan: " + ("sesuai tema" if f == "tema" else f)

    def set_density(self, d):
        if d not in ut.DENSITIES:
            return "Pilihan kerapatan: " + ", ".join(ut.DENSITIES) + "."
        self._commit("ui_density", "density", d)
        return f"Kerapatan tampilan: {d}"

    def set_size(self, n):
        n = ut.clean_size(n)
        self._commit("ui_size", "size", n)
        return f"Ukuran teks tampilan: {'+' if n > 0 else ''}{n}"

    def bump_size(self, d):
        return self.set_size(self.size() + d)

    def reset(self):
        theme.set_ui(style="kawaii", mode="maskot", round="tema", font="tema", density="normal", size=0)
        if self.settings is not None:
            for k, v in (("ui_style", "kawaii"), ("ui_accent_mode", "maskot"), ("ui_round", "tema"), ("ui_font", "tema"),
                         ("ui_density", "normal"), ("ui_size", 0)):
                self.settings.set(k, v)
        try:
            self._apply()
        except Exception:
            pass
        return "Tampilan dikembalikan ke bawaan (Kawaii, warna mengikuti maskot)."

    def describe(self):
        u = theme.ui()
        acc = "mengikuti warna maskot" if u["mode"] == "maskot" else f"seragam {u['preset']}"
        return (f"🎨 Tampilan: {ut.STYLE_LABEL[u['style']]}, warna {acc}, sudut {ut.ROUND_LABEL[u['round']]}, "
                f"huruf {'sesuai tema' if u['font'] == 'tema' else u['font']}, kerapatan {u['density']}, ukuran teks {u['size']:+d}")
