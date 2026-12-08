"""Pengendali pengaturan lirik (murni Python): dipakai jendela Pengaturan DAN perintah chat, sehingga keduanya selalu sama."""
import asr_logic as al
import lyrics_fx as fx
import lyrics_look as lk


class LyricsControl:
    def __init__(self, settings, apply=None, status=None, test=None, clear_cache=None, install=None, asr_install=None, asr_status=None, yt_install=None, manual=None):
        self.settings = settings
        self._apply = apply or (lambda: None)
        self._status = status or (lambda: "")
        self._test = test or (lambda: None)
        self._clear = clear_cache or (lambda: 0)
        self._install = install or (lambda: "Tidak tersedia.")
        self._asr_install = asr_install or (lambda: "Tidak tersedia.")
        self._asr_status = asr_status or (lambda: "")
        self._yt_install = yt_install or (lambda: "Tidak tersedia.")
        self._manual = manual

    def _get(self, key, default):
        return self.settings.get(key) if self.settings else default

    def _set(self, key, value):
        ok = bool(self.settings and self.settings.set(key, value))
        self._apply()
        return ok

    # ----- baca
    def enabled(self):
        return bool(self._get("lyrics_enabled", True))

    def style(self):
        s = self._get("lyrics_style", "mulut")
        return s if s in fx.STYLES else "mulut"

    def size(self):
        return int(self._get("lyrics_size", 20))

    def offset(self):
        return int(self._get("lyrics_offset", 0))

    def status(self):
        return self._status()

    # ----- ubah (semua mengembalikan kalimat balasan)
    def set_enabled(self, on):
        self._set("lyrics_enabled", bool(on))
        return "Lirik melayang dinyalakan 🎤" if on else "Lirik melayang dimatikan."

    def set_style(self, name):
        if name not in fx.STYLES:
            return "Gaya lirik tidak dikenal. Pilihan: " + ", ".join(fx.STYLES) + "."
        self._set("lyrics_style", name)
        return f"Gaya lirik: {fx.STYLE_LABEL[name]}"

    def cycle_style(self):
        i = fx.STYLES.index(self.style())
        return self.set_style(fx.STYLES[(i + 1) % len(fx.STYLES)])

    def set_size(self, pt):
        pt = max(12, min(48, int(pt)))
        self._set("lyrics_size", pt)
        return f"Ukuran lirik: {pt}"

    def resize(self, delta):
        before = self.size()
        msg = self.set_size(before + delta)
        return msg if self.size() != before else ("Lirik sudah paling besar." if delta > 0 else "Lirik sudah paling kecil.")

    def set_offset(self, ms):
        ms = max(-5000, min(5000, int(ms)))
        self._set("lyrics_offset", ms)
        return f"Waktu lirik digeser {ms / 1000:+.1f} dtk (+ = lebih cepat)."

    def shift(self, delta_ms):
        return self.set_offset(self.offset() + delta_ms)

    def test(self):
        self._test()
        return "Ini contoh tampilan lirik! 🎤"

    def clear_cache(self):
        n = self._clear()
        return f"Cache lirik dikosongkan ({n} berkas)."

    def install_winsdk(self):
        return self._install()

    # ----- pengenalan suara lokal (Whisper)
    def asr_enabled(self):
        return bool(self._get("asr_enabled", False))

    def asr_consented(self):
        return bool(self._get("asr_consent", False))

    def asr_model(self):
        return al.clean_model(self._get("asr_model", al.DEFAULT_MODEL))

    def asr_lang(self):
        return al.clean_lang(self._get("asr_lang", "auto"))

    def asr_always(self):
        return bool(self._get("asr_always", False))

    def asr_status(self):
        return self._asr_status()

    def set_asr_enabled(self, on, consent=False):
        """on=True butuh persetujuan (consent=True dari dialog/chat, atau persetujuan lama). -> (berhasil, pesan)"""
        if not self.settings:
            return False, "Pengaturan tidak tersedia."
        if not on:
            self._set("asr_enabled", False)
            return True, "Pengenalan suara dimatikan."
        if not (consent or self.asr_consented()):
            return False, "Perlu persetujuan."
        self.settings.set("asr_consent", True)
        self._set("asr_enabled", True)
        return True, ("Pengenalan suara AKTIF 🎧 — bekerja saat lagu diputar tapi lirik online tidak ada. "
                      "Pertama kali model diunduh dulu. Bila paketnya belum ada, pasang dulu (Pengaturan → Lirik atau ketik 'pasang paket pengenalan suara').")

    def set_asr_model(self, m):
        if m not in al.MODELS:
            return "Model tidak dikenal. Pilihan: " + ", ".join(al.MODELS) + "."
        self._set("asr_model", m)
        return f"Model pengenalan suara: {m} — {al.MODEL_INFO[m]}"

    def set_asr_lang(self, code):
        if code not in al.LANGS:
            return "Bahasa tidak dikenal. Pilihan: " + ", ".join(al.LANGS.values()) + "."
        self._set("asr_lang", code)
        return f"Bahasa pengenalan suara: {al.LANGS[code]}"

    def set_asr_always(self, on):
        self._set("asr_always", bool(on))
        return ("Pengenalan suara dipakai SELALU saat lagu diputar." if on else
                "Pengenalan suara hanya dipakai bila lirik online tidak ditemukan.")

    def install_asr(self):
        return self._asr_install()

    # ----- subtitle YouTube
    def yt_enabled(self):
        return bool(self._get("yt_enabled", True))

    def set_yt_enabled(self, on):
        self._set("yt_enabled", bool(on))
        return ("Subtitle YouTube dipakai sebagai cadangan lirik 📺 (alamat tab browser dibaca di komputermu, "
                "lalu subtitle video diambil dari YouTube)." if on else "Subtitle YouTube tidak dipakai lagi.")

    def install_yt(self):
        return self._yt_install()

    # ----- posisi & tampilan huruf
    def pos(self):
        return fx.clean_pos(self._get("lyrics_pos", "otomatis"))

    def margin(self):
        return fx.clean_margin(self._get("lyrics_margin", fx.DEFAULT_MARGIN))

    def look(self):
        g = self._get
        return {"font": lk.clean_font(g("lyrics_font", "Segoe UI")), "color": lk.clean_color(g("lyrics_color", lk.AUTO)),
                "outline": lk.clean_outline(g("lyrics_outline", 5)), "opacity": lk.clean_opacity(g("lyrics_opacity", 100)),
                "bold": bool(g("lyrics_bold", True)), "bg": bool(g("lyrics_bg", False))}

    def set_pos(self, p):
        if p not in fx.POSITIONS:
            return "Posisi tidak dikenal. Pilihan: " + ", ".join(fx.POSITIONS) + "."
        self._set("lyrics_pos", p)
        note = " (Gaya 'mulut' tetap keluar dari mulut maskot.)" if self.style() == "mulut" and p != "otomatis" else ""
        return f"Posisi lirik: {fx.POS_LABEL[p]}{note}"

    def set_margin(self, px):
        px = fx.clean_margin(px)
        self._set("lyrics_margin", px)
        return f"Jarak lirik dari tepi layar: {px} px."

    def set_font(self, name):
        if name not in lk.FONTS:
            return "Huruf tidak dikenal. Pilihan: " + ", ".join(lk.FONTS) + "."
        self._set("lyrics_font", name)
        return f"Huruf lirik: {name}"

    def set_color(self, name):
        if name not in lk.COLORS:
            return "Warna tidak dikenal. Pilihan: " + ", ".join(lk.COLORS) + "."
        self._set("lyrics_color", name)
        return "Warna lirik: " + ("mengikuti warna maskot" if name == lk.AUTO else name)

    def set_outline(self, n):
        n = lk.clean_outline(n)
        self._set("lyrics_outline", n)
        return f"Garis tepi huruf lirik: {n}" + (" (tanpa garis)" if n == 0 else "")

    def set_opacity(self, n):
        n = lk.clean_opacity(n)
        self._set("lyrics_opacity", n)
        return f"Kepekatan lirik: {n}%"

    def set_bold(self, on):
        self._set("lyrics_bold", bool(on))
        return "Huruf lirik tebal." if on else "Huruf lirik normal."

    def set_bg(self, on):
        self._set("lyrics_bg", bool(on))
        return "Lirik diberi latar kotak." if on else "Latar kotak lirik dimatikan."

    def reset_look(self):
        for k, v in (("lyrics_font", "Segoe UI"), ("lyrics_color", lk.AUTO), ("lyrics_outline", 5), ("lyrics_opacity", 100),
                     ("lyrics_bold", True), ("lyrics_bg", False), ("lyrics_pos", "otomatis"), ("lyrics_margin", fx.DEFAULT_MARGIN)):
            self.settings and self.settings.set(k, v)
        self._apply()
        return "Posisi & tampilan huruf lirik dikembalikan ke bawaan."

    # ----- lirik manual
    def manual_available(self):
        return self._manual is not None

    def manual_info(self):
        if self._manual is None:
            return "Fitur lirik manual tidak tersedia."
        import lyrics_manual as lm
        _k, rec = self._manual.manual_current()
        return lm.describe(rec) + f" (Total lagu bermanual: {self._manual.manual_count()})"

    def manual_text(self, text):
        return self._manual.manual_set(text) if self._manual is not None else "Fitur lirik manual tidak tersedia."

    def manual_file(self, path):
        import lyrics_manual as lm
        text, err = lm.read_file(path)
        return err if err else self.manual_text(text)

    def manual_remove(self):
        return self._manual.manual_remove() if self._manual is not None else "Fitur lirik manual tidak tersedia."
