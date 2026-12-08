"""Lirik manual (murni Python, tanpa Qt): lirik yang kamu tempel/pilih sendiri untuk satu lagu. Disimpan terpisah dari cache otomatis
(tidak ikut terhapus saat 'kosongkan cache') dan SELALU diutamakan daripada LRCLIB / YouTube / pengenalan suara."""
import os

import lyrics_logic as ll

MAX_BYTES = 300 * 1024
MAX_CHARS = 60000
EXTS = (".lrc", ".txt")
SOURCE = "Lirik manual (buatan kamu)"


def clean_text(text):
    t = (text or "").replace("﻿", "").replace("\r\n", "\n").replace("\r", "\n")
    return t.strip()[:MAX_CHARS]


def is_synced(text):
    return len(ll.parse_lrc(text)) >= 2


def make_record(text, duration=0):
    """-> rekaman cache atau None bila teks kosong/terlalu pendek. Teks berstempel waktu ([mm:ss.xx]) => tersinkron; selain itu => perkiraan."""
    t = clean_text(text)
    if len(t) < 3:
        return None
    if is_synced(t):
        return {"found": True, "synced": t, "plain": "", "instrumental": False, "duration": duration or 0, "source": SOURCE, "manual": True}
    rows = [r for r in t.splitlines() if r.strip()]
    if len(rows) < 1:
        return None
    return {"found": True, "synced": "", "plain": "\n".join(rows), "instrumental": False, "duration": duration or 0, "source": SOURCE + " — waktu perkiraan", "manual": True}


def read_file(path):
    """-> (teks, pesan galat). Hanya .lrc/.txt, maksimal 300 KB; coba UTF-8, UTF-16, lalu Windows-1252."""
    p = (path or "").strip().strip('"').strip("'")
    if not p:
        return "", "Alamat berkas kosong."
    if os.path.splitext(p)[1].lower() not in EXTS:
        return "", "Hanya berkas .lrc atau .txt yang bisa dipakai."
    try:
        if os.path.getsize(p) > MAX_BYTES:
            return "", "Berkas terlalu besar (maksimal 300 KB)."
        raw = open(p, "rb").read()
    except Exception:
        return "", "Berkas tidak bisa dibaca (cek alamatnya)."
    encs = ("utf-16", "utf-8-sig", "cp1252") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig", "cp1252")
    for enc in encs:
        try:
            return raw.decode(enc), ""
        except Exception:
            continue
    return "", "Isi berkas tidak bisa dibaca sebagai teks."


class LayeredCache:
    """Dipakai mesin lirik sebagai cache: manual lebih dulu, lalu cache otomatis. Tulis & kosongkan hanya mengenai cache otomatis."""

    def __init__(self, manual, auto):
        self.manual, self.auto = manual, auto

    def get(self, key):
        d = self.manual.get(key)
        return d if d is not None else self.auto.get(key)

    def put(self, key, data):
        if self.manual.get(key) is None:
            self.auto.put(key, data)

    def clear(self):
        return self.auto.clear()


def describe(rec):
    if not rec:
        return "Belum ada lirik manual untuk lagu ini."
    n = len([r for r in (rec.get("synced") or rec.get("plain") or "").splitlines() if r.strip()])
    return f"Lirik manual aktif ({n} baris, " + ("tersinkron ✔" if rec.get("synced") else "tanpa stempel waktu → waktu diperkirakan") + ")."
