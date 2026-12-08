"""Pengenal perintah "kehidupan" maskot dari chat (murni Python): beri makan, aksesori, mini-game, status.

parse_life_command(text, friend_names) -> None atau salah satu:
    ("feed", None)
    ("dress", (item, True/False))      item bisa "all" untuk lepas semua
    ("game", ("catch", None)) / ("game", ("race", nama_jagoan_huruf_kecil | None))
    ("status", None)
"""
import re

import accessories

_BLOCK = {"jangan", "tidak", "gak", "nggak", "bukan", "kenapa", "mengapa", "bagaimana", "gimana", "cara"}
_MAX_WORDS = 9

_FEED = re.compile(r"\b(?:kasih|beri|berikan|ambilkan|bawakan|sediakan|siapkan|tambah)\w*\b.*\b(?:bambu|makan\w*|cemilan|camilan)\b"
                   r"|\b(?:kasih|beri|berikan)\b.*\bmakan\b|\bwaktunya makan\b")
_ON = re.compile(r"\b(?:pakai|pakaikan|kenakan|pasang|pasangkan|dandan|coba)\w*\b")
_OFF = re.compile(r"\b(?:lepas|lepaskan|copot|copotkan|buka|bukakan|hapus|tanggalkan)\w*\b")
_ALL = re.compile(r"\b(?:semua|semuanya|aksesori|aksesoris|kostum)\b")
_RACE = re.compile(r"\bbalap\w*|\badu lari\b|\blomba lari\b|\bmain lari\b")
_CATCH = re.compile(r"\btangkap\w*\s+bola\b|\bmain\s+bola\b|\bbola\s+tangkap\w*|\bgame\s+bola\b")
_STATUS = re.compile(r"\bstatus\b|\bmood\b|\bkedekatan\b|\bsuasana hati\w*|\b(?:kamu|kau)\b.*\b(?:marah|ngambek|kesal|sebal)\b")
_SORRY = re.compile(r"\b(?:maaf\w*|sorry|sori)\b|\bjangan\s+(?:marah|ngambek|kesal|sebal)\b")

_ITEM_RX = [(re.compile(p), name) for p, name in (
    (r"\bkacamata\s+(?:hitam|gelap|item)\b|\bsunglasses\b", "kacamata hitam"),
    (r"\bkaca\s?mata\b", "kacamata"),
    (r"\bmahkota\b|\bcrown\b", "mahkota"),
    (r"\btopi\b|\bkupluk\b|\bhat\b", "topi"),
    (r"\bsyal\b|\bscarf\b", "syal"),
)]


def find_item(clean):
    for rx, name in _ITEM_RX:
        if rx.search(clean):
            return name
    return None


_CHAOS = re.compile(r"\bmengacau\b|\bngacau\b|\bmode usil\b|\bmode iseng\b|\busil\b|\bmengacak\b")
_CH_ON = re.compile(r"\b(?:aktifkan|izinkan|nyalakan|hidupkan|boleh)\w*\b")
_CH_OFF = re.compile(r"\b(?:matikan|nonaktifkan|berhenti|stop|hentikan|jangan|larang|cukup)\w*\b")
_CH_NOW = re.compile(r"\b(?:sekarang|ayo|mulai|coba|silakan|gas)\b")


_SETTINGS = re.compile(r"\b(?:buka|bukakan|tampilkan|lihat|munculkan)\w*\b.*\b(?:pengaturan|settings?|setelan)\b|^(?:pengaturan|settings?|setelan)$")


_CAM_OFF = re.compile(r"\b(?:matikan|stop|hentikan|berhenti)\b.*\b(?:kamera|efek)\b")
_MEMORY = re.compile(r"\b(?:apa|yang)\b.*\b(?:kamu|kau)\s+(?:ingat|catat)\b|\bingatanmu\b|\bcatatanmu\b|\btadi aku (?:ngapain|apa)\b")
_WATCH_OFF = re.compile(r"\b(?:berhenti|stop|matikan|hentikan|jangan|cukup)\w*\b.*\b(?:lihat|intip|lirik|pantau|awasi|amati)\w*\b.*\blayar\w*\b|"
                        r"\bmatikan\b.*\bpengamat\b")


def parse_life_command(text, friend_names=()):
    raw = (text or "").strip()
    if not raw:
        return None
    _m = re.sub(r"[^\w\s]", " ", raw.lower())
    if len(_m.split()) <= 6 and _CAM_OFF.search(_m):
        return ("camera", "off")
    if len(_m.split()) <= 7 and _SORRY.search(_m):
        return ("sorry", None)
    if len(_m.split()) <= 9 and _WATCH_OFF.search(_m):
        return ("watch", "off")
    if len(_m.split()) <= 9 and _MEMORY.search(_m):
        return ("memory", "show")
    _c = re.sub(r"[^\w\s]", " ", raw.lower()).strip()
    if len(_c.split()) <= 5 and _SETTINGS.search(_c) and "api" not in _c.split() and "key" not in _c.split():
        return ("settings", None)
    clean = re.sub(r"[^\w\s]", " ", raw.lower())
    words = clean.split()
    if words and len(words) <= 8 and _CHAOS.search(clean):
        if _CH_OFF.search(clean):
            return ("chaos", "off")
        if raw.endswith("?"):
            return None
        if _CH_ON.search(clean):
            return ("chaos", "on")
        if _CH_NOW.search(clean):
            return ("chaos", "now")
        return None
    if not words or len(words) > _MAX_WORDS or _BLOCK.intersection(words):
        return None
    if _STATUS.search(clean):
        return ("status", None)
    if _RACE.search(clean) and friend_names is not None:
        pick = next((n.lower() for n in friend_names if re.search(r"\b" + re.escape(n.lower()) + r"\b", clean)), None)
        return ("game", ("race", pick))
    if _CATCH.search(clean):
        return ("game", ("catch", None))
    if raw.endswith("?"):
        return None
    if _FEED.search(clean):
        return ("feed", None)
    item = find_item(clean)
    if _OFF.search(clean) and (item or _ALL.search(clean)):
        return ("dress", (item or "all", False))
    if _ON.search(clean) and item:
        return ("dress", (item, True))
    return None
