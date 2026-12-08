"""Pengingat dari kalimat chat ("ingatkan aku istirahat 25 menit lagi"). Murni Python."""
import re

_TRIGGER = re.compile(r"\b(?:ingatkan\w*|ingetin\w*|ingatin\w*|timer|alarm|pengingat|hitung\s+mundur|bangunkan\s+aku)\b")
_DUR = re.compile(r"(\d+(?:[.,]\d+)?)\s*(detik|dtk|menit|mnt|jam)\b")
_HALF_HOUR = re.compile(r"\bsetengah\s+jam\b")
_ONE_HOUR = re.compile(r"\bsejam\b")
_FILLER = {"aku", "saya", "ku", "kamu", "dong", "ya", "yah", "tolong", "bisa", "lagi", "dalam", "selama", "untuk",
           "buat", "agar", "supaya", "setelah", "nanti", "kalau", "udah", "sudah", "bisa", "mau", "nih", "deh", "kak",
           "timer", "alarm", "ingatkan", "ingetin", "ingatin", "pengingat", "hitung", "mundur", "bangunkan", "akan",
           "sebentar", "setengah", "jam", "sejam", "menit", "detik"}
_UNIT = {"detik": 1, "dtk": 1, "menit": 60, "mnt": 60, "jam": 3600}
MIN_SECONDS, MAX_SECONDS = 5, 24 * 3600


def parse_reminder(text):
    """-> (detik, label) atau None. Contoh: 'ingatkan aku istirahat 25 menit lagi' -> (1500, 'istirahat')."""
    raw = (text or "").strip().lower()
    if not raw or raw.endswith("?"):
        return None
    clean = re.sub(r"[^\w\s.,]", " ", raw)
    if not _TRIGGER.search(clean):
        return None
    total = 0.0
    for num, unit in _DUR.findall(clean):
        total += float(num.replace(",", ".")) * _UNIT[unit]
    if _HALF_HOUR.search(clean):
        total += 1800
    if _ONE_HOUR.search(clean):
        total += 3600
    if total < MIN_SECONDS or total > MAX_SECONDS:
        return None
    rest = _DUR.sub(" ", clean)
    rest = re.sub(r"[.,]", " ", rest)
    words = [w for w in rest.split() if w not in _FILLER and not w.isdigit()]
    label = " ".join(words).strip()
    return int(round(total)), label


def format_duration(seconds):
    s = int(seconds)
    parts = []
    if s >= 3600:
        parts.append(f"{s // 3600} jam")
        s %= 3600
    if s >= 60:
        parts.append(f"{s // 60} menit")
        s %= 60
    if s and not (parts and len(parts) >= 2):
        parts.append(f"{s} detik")
    return " ".join(parts) or "0 detik"


class ReminderList:
    def __init__(self):
        self.items = []     # [(waktu_jatuh_tempo, label)]

    def add(self, seconds, label, now):
        self.items.append((now + seconds, label))
        return now + seconds

    def due(self, now):
        fired = [x for x in self.items if x[0] <= now]
        self.items = [x for x in self.items if x[0] > now]
        return [lab for _, lab in sorted(fired)]

    def clear(self):
        self.items = []
