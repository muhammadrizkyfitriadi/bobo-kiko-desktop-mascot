"""Pilihan gerak maskot (murni Python): boleh MELAYANG di seluruh layar, atau hanya BERJALAN di bawah (di atas taskbar).
Kunci pengaturan: mascot_float (True = boleh melayang, bawaan)."""
import re

ON_MSG = "Mode melayang aktif ☁️ — aku boleh terbang dan berkeliling di layar."
OFF_MSG = "Mode darat aktif 🐾 — aku hanya berjalan di bawah (di atas taskbar)."
REFUSE = "Aku lagi mode jalan di bawah aja 🐾 (nyalakan 'boleh melayang' kalau mau aku terbang)"

_ON = re.compile(r"\b(?:boleh|izinkan|bolehkan|perbolehkan|aktifkan|nyalakan|hidupkan|bebaskan)\b.*\b(?:melayang|terbang)\b"
                 r"|\b(?:mode|pilihan)\s+(?:melayang|terbang)\b.*\b(?:nyala|on|aktif|hidup)\b|\bmode\s+(?:melayang|terbang)\b(?!.*\b(?:mati|off|nonaktif)\b)")
_OFF = re.compile(r"\b(?:jangan|dilarang|larang|tidak\s+boleh|gak\s+boleh|nggak\s+boleh|matikan|nonaktifkan|hentikan)\b.*\b(?:melayang|terbang)\b"
                  r"|\b(?:mode|pilihan)\s+(?:melayang|terbang)\b.*\b(?:mati|off|nonaktif)\b"
                  r"|\b(?:hanya|cuma|saja)\b.*\b(?:jalan|berjalan)\b.*\b(?:bawah|tanah|darat|taskbar)\b|\bmode\s+darat\b|\bjalan\s+di\s+bawah\s+(?:saja|aja)\b")


def parse(clean):
    """Teks bersih -> True (boleh melayang) | False (hanya di bawah) | None. Perintah gerak biasa ('terbang') tidak ikut tertangkap."""
    if _OFF.search(clean):
        return False
    if _ON.search(clean):
        return True
    return None


def is_on(settings):
    try:
        return True if settings is None else bool(settings.get("mascot_float"))
    except Exception:
        return True


def set_on(settings, mascots, on):
    """Simpan lalu terapkan ke semua maskot (yang sedang di udara turun bila mode darat). -> pesan."""
    on = bool(on)
    if settings is not None:
        settings.set("mascot_float", on)
    for m in mascots or []:
        fn = getattr(m, "apply_float_mode", None)
        try:
            if callable(fn):
                fn()
        except Exception:
            pass
    return ON_MSG if on else OFF_MSG
