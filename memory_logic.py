"""Ingatan aktivitas & aturan pengamat layar (murni Python, tanpa Qt) agar bisa diuji.

Yang disimpan HANYA catatan teks singkat ("sedang menulis dokumen di Word"), bukan gambar layar.
File: memory.json. Catatan disaring dari email, tautan, deretan angka panjang, dan teks mirip kunci/token.
"""
import json
import os
import re
import time

import desk_rules as dr

MAX_NOTES = 200
NOTE_MAX_CHARS = 140
DEDUP_SECONDS = 1800

# Jendela yang tidak pernah difoto oleh pengamat (selain daftar blokir mode mengacau)
PRIVATE_TITLE = re.compile(
    r"incognito|inprivate|private browsing|penjelajahan pribadi|jendela pribadi|"
    r"kata sandi|password|passwd|sandi|login|log in|sign in|masuk|otp|verifikasi|verification|"
    r"bank|mbanking|m-banking|internet banking|dompet|wallet|e-?wallet|kartu kredit|credit card|"
    r"pembayaran|payment|checkout|rekening|transfer|vpn|authenticator|kunci api|api key|token|"
    r"recovery|seed phrase|private key", re.IGNORECASE)

WATCH_CONSENT = (
    "Dengan ini kamu mengizinkan {names} MELIHAT LAYARMU sesekali secara otomatis.\n\n"
    "• Setiap beberapa menit (kamu yang atur), saat kamu sedang aktif, satu tangkapan layar monitor tempat maskot berada "
    "dikirim ke penyedia API chat (OpenAI/Google) — ini memakai kuota/biaya API-mu.\n"
    "• Gambar tidak disimpan di komputer ini. Yang diingat hanya catatan teks singkat tentang apa yang kamu kerjakan, "
    "di file memory.json di folder aplikasi. Kamu bisa melihat dan menghapusnya kapan saja di Pengaturan.\n"
    "• Tidak mengambil gambar saat jendela aktif terlihat sensitif (kata sandi, bank, mode pribadi, terminal, dll.), "
    "tetapi daftar itu tidak sempurna: tutup hal rahasia sebelum mengaktifkan, atau matikan pengamat saat membukanya.\n"
    "• Bisa dimatikan kapan saja.\n\nAktifkan?")

WATCH_RULES = (
    "Kamu sedang 'melirik' layar pengguna secara spontan (bukan karena diminta). Lihat gambar itu dan balas PERSIS dengan dua baris:\n"
    "KOMENTAR: <satu komentar pendek (maks 110 karakter) sesuai karaktermu tentang yang sedang dikerjakan pengguna; "
    "boleh menyemangati, bercanda, atau memberi tips kecil. Tulis '-' bila tidak ada yang menarik atau layar tidak jelas>\n"
    "CATATAN: <ringkasan faktual sangat singkat (maks 100 karakter) apa yang dikerjakan pengguna, mis. 'menulis laporan di Word' "
    "atau 'menonton video tutorial Python'. Tulis '-' bila tidak jelas>\n"
    "ATURAN KERAS: jangan menulis kata sandi, token, nomor kartu/rekening, alamat email, nomor telepon, nama orang atau isi pesan pribadi "
    "yang tampak. Jangan menilai atau menghakimi pengguna. Jangan mengarang apa yang tidak terlihat."
)

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_URL = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
_DIGITS = re.compile(r"\d[\d\s().-]{5,}\d")
_TOKEN = re.compile(r"\b(?=\w*\d)(?=\w*[A-Za-z])[\w-]{20,}\b|\b(?:sk|pk|ghp|AIza|AQ)[\w-]{10,}")


def sanitize(text):
    t = " ".join(str(text or "").split())
    for rx in (_EMAIL, _URL, _TOKEN, _DIGITS):
        t = rx.sub("", t)
    t = " ".join(t.split()).strip(" -:;,.")
    if len(t) > NOTE_MAX_CHARS:
        t = t[:NOTE_MAX_CHARS - 1].rstrip() + "…"
    return t


def parse_reply(text):
    """-> (komentar | "", catatan | ""). Toleran: tanpa label, seluruh teks dianggap komentar."""
    text = str(text or "").strip()
    com = note = None
    for line in text.splitlines():
        m = re.match(r"\s*\**\s*(KOMENTAR|CATATAN)\s*\**\s*[:：]\s*(.*)$", line, re.IGNORECASE)
        if m:
            val = m.group(2).strip().strip("*").strip()
            if m.group(1).upper() == "KOMENTAR":
                com = val
            else:
                note = val
    if com is None and note is None:
        com, note = text, ""
    com = (com or "").strip()
    if com in ("-", "–", "—") or not com.strip("-–— "):
        com = ""
    note = sanitize(note or "")
    if note in ("-", ""):
        note = ""
    if len(com) > 160:
        com = com[:159].rstrip() + "…"
    return com, note


def is_own(win, own_exes):
    return bool(win) and dr.exe_base(win.get("exe")) in own_exes


def pick_target_window(fg, topdown_fn, own_exes):
    """Jendela yang dinilai untuk difoto. Bila jendela aktif adalah aplikasi maskot sendiri (mis. jendela Pengaturan
    saat menekan 'Lirik sekarang'), pakai jendela terlihat teratas berikutnya yang bukan milik maskot."""
    if not is_own(fg, own_exes):
        return fg
    try:
        for w in topdown_fn() or []:
            if is_own(w, own_exes) or w.get("minimized") or w.get("cls") in dr.SHELL_CLASSES:
                continue
            r = w.get("rect") or (0, 0, 0, 0)
            if (r[2] - r[0]) >= 200 and (r[3] - r[1]) >= 120:
                return w
    except Exception:
        pass
    return None


def screen_allowed(fg):
    """fg = dict dari desk_win.describe (atau None). Mengembalikan (boleh, alasan)."""
    if not fg:
        return False, "jendela aktif tidak terbaca"
    exe = dr.exe_base(fg.get("exe"))
    title = fg.get("title") or ""
    if not exe:
        return False, "aplikasi tak dikenal"
    if exe in dr.BLOCK_EXE:
        return False, "aplikasi sensitif"
    if fg.get("cls") in dr.SHELL_CLASSES and fg.get("cls") not in ("Progman", "WorkerW"):
        return False, "jendela sistem"
    if PRIVATE_TITLE.search(title) or dr.DANGER_TITLE.search(title):
        return False, "judul jendela sensitif"
    if fg.get("minimized"):
        return False, "jendela diminimalkan"
    return True, ""


def should_look(now, next_at, enabled, consented, has_key, idle, busy, today_count, cap):
    """(boleh, alasan). idle None = tak diketahui -> dianggap hadir."""
    if not enabled or not consented:
        return False, "mati"
    if not has_key:
        return False, "tak ada API key"
    if now < next_at:
        return False, "belum waktunya"
    if today_count >= cap:
        return False, "batas harian"
    if idle is not None and idle > 90:
        return False, "pengguna tidak aktif"
    if busy:
        return False, "maskot sibuk"
    return True, ""


def ago(seconds):
    s = max(0, int(seconds))
    if s < 90:
        return "baru saja"
    if s < 3600:
        return f"{s // 60} menit lalu"
    if s < 86400:
        return f"{s // 3600} jam lalu"
    return f"{s // 86400} hari lalu"


class Memory:
    def __init__(self, path, days=30):
        self.path = path
        self.days = days
        self.notes = []
        self.day = ""
        self.count = 0
        try:
            with open(path, "r", encoding="utf-8") as f:
                d = json.load(f)
            for n in d.get("notes", []):
                if isinstance(n, dict) and isinstance(n.get("note"), str) and isinstance(n.get("t"), (int, float)):
                    self.notes.append({"t": float(n["t"]), "who": str(n.get("who", "")), "note": sanitize(n["note"])})
            self.day = str(d.get("day", ""))
            self.count = int(d.get("count", 0))
        except Exception:
            pass

    # ----- penghitung harian (bertahan setelah restart)
    @staticmethod
    def _today(now):
        return time.strftime("%Y-%m-%d", time.localtime(now))

    def today_count(self, now=None):
        now = time.time() if now is None else now
        return self.count if self.day == self._today(now) else 0

    def count_look(self, now=None):
        now = time.time() if now is None else now
        if self.day != self._today(now):
            self.day, self.count = self._today(now), 0
        self.count += 1
        self.save()

    # ----- catatan
    def prune(self, now=None):
        now = time.time() if now is None else now
        cutoff = now - self.days * 86400
        self.notes = [n for n in self.notes if n["t"] >= cutoff][-MAX_NOTES:]

    def add(self, note, who="", now=None):
        now = time.time() if now is None else now
        note = sanitize(note)
        if not note:
            return False
        last = self.notes[-1] if self.notes else None
        if last and last["note"].lower() == note.lower() and now - last["t"] < DEDUP_SECONDS:
            return False
        self.notes.append({"t": now, "who": who, "note": note})
        self.prune(now)
        self.save()
        return True

    def recent(self, n=8):
        return self.notes[-n:]

    def remove(self, index):
        if 0 <= index < len(self.notes):
            del self.notes[index]
            self.save()
            return True
        return False

    def clear(self):
        self.notes = []
        self.save()

    def rows(self, now=None):
        now = time.time() if now is None else now
        return [(i, ago(now - n["t"]), n["who"], n["note"]) for i, n in enumerate(self.notes)][::-1]

    def prompt_block(self, watch_on=False, now=None, n=8):
        now = time.time() if now is None else now
        parts = []
        if watch_on:
            parts.append("Pengguna mengaktifkan pengamat layar: kadang kamu melihat layarnya secara otomatis dan berkomentar. "
                         "(Ini menggantikan aturan bahwa kamu hanya melihat saat diminta.)")
        rec = self.recent(n)
        if rec:
            lines = [f"- {ago(now - x['t'])}: {x['note']}" for x in rec]
            parts.append("Hal yang kamu ingat tentang apa yang dikerjakan pengguna belakangan ini (catatan singkat, bisa tidak lengkap; "
                         "pakai secara wajar saat relevan, jangan dibacakan semuanya):\n" + "\n".join(lines))
        return "\n\n".join(parts)

    def status_text(self, now=None):
        now = time.time() if now is None else now
        if not self.notes:
            return "Belum ada yang diingat."
        return "\n".join(f"• {ago(now - x['t'])}: {x['note']}" for x in self.recent(5))

    def save(self):
        try:
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"notes": self.notes, "day": self.day, "count": self.count}, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.path)
            return True
        except Exception:
            return False
