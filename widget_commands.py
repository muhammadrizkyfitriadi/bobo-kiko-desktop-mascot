"""Perintah chat untuk membuka/menutup/mengontrol widget (murni Python).

parse_widget_command("putar musik") -> [("music", "play")]
Aksi: open, close, play, pause, next, prev, start
"""
import re

import currency

KEYWORDS = {
    "clock": r"\bkalender\w*|\bjam\b|\btanggal\w*|\bwaktu\b|\bclock\b",
    "weather": r"\bcuaca\w*|\bweather\b",
    "music": r"\bmusik\w*|\blagu\w*|\bpemutar\w*|\bmusic\b|\bplaylist\b",
    "water": r"\bhidrasi\b|\bpencatat\s+(?:minum|air)\b|\bcatatan\s+minum\b|\bminum\s+air\b|\bair\s+minum\b",
    "currency": r"\bkurs\b|\bmata\s+uang\b|\bkonverter\b",
    "media": r"\bspotify\b|\byoutube\b|\bmedia\b|\bvolume\b|\bmute\b|\bbisukan\w*|\bsuara\b|\biklan\b|\bads?\b",
    "pomodoro": r"\bpomodoro\w*|\bfokus\b",
    "system": r"\bmonitor\w*|\bcpu\b|\bram\b|\bbaterai\w*|\bsistem\b",
    "notes": r"\bcatatan\w*|\bto\s*do\w*|\btodo\w*|\bdaftar\s+tugas\b|\btugas\b|\bnotes?\b",
}
_KEY_RX = {k: re.compile(p, re.I) for k, p in KEYWORDS.items()}
_OPEN = re.compile(r"\b(?:buka\w*|tampil\w*|munculkan\w*|lihat\w*|liat\w*|cek\w*|nyalakan\w*|hidupkan\w*|tunjuk\w*|show|open)\b")
_CLOSE = re.compile(r"\b(?:tutup\w*|sembunyi\w*|hilangkan\w*|singkirkan\w*|close|hide)\b")
_PLAY = re.compile(r"\b(?:putar\w*|mainkan\w*|setel\w*|play|dengar\w*|nyalain|lanjut\w*|resume)\b")
_PAUSE = re.compile(r"\b(?:jeda\w*|pause|stop|henti\w*|berhenti|matikan\w*|diam\w*)\b")
_SKIPAD = re.compile(r"\b(?:lewat\w*|skip|lompati|tutup|hilangkan|matikan)\b.*\b(?:iklan|ads?)\b|\b(?:iklan|ads?)\b.*\b(?:lewat\w*|skip|lompati)\b")
_NEXT = re.compile(r"\b(?:berikutnya|selanjutnya|next|skip|ganti)\b")
_VOL_UP = re.compile(r"\b(?:besarkan\w*|naikkan\w*|keraskan\w*|tambah\w*|up|nyaring)\b")
_VOL_DOWN = re.compile(r"\b(?:kecilkan\w*|turunkan\w*|pelankan\w*|kurangi\w*|down)\b")
_MUTE = re.compile(r"\b(?:mute|bisukan\w*|senyap\w*)\b|\bmatikan\s+(?:suara|volume)\b")
_PREV = re.compile(r"\b(?:sebelumnya|previous|prev|balik)\b")
_START = re.compile(r"\b(?:mulai\w*|jalankan\w*|start)\b")
_BLOCK = {"jangan", "tidak", "gak", "nggak", "bukan", "kenapa", "mengapa", "bagaimana", "gimana", "cara"}
_MAX_WORDS = 8


_WATER_LOG = re.compile(
    r"\b(?:sudah|udah|abis|habis|baru\s+(?:saja|aja)?|catat(?:kan)?)\s*(?:aku\s+)?minum\b|\bminum\s+(?:air\s+)?(\d+|se)\s*gelas\b|\bcatat\s+(\d+)\s*gelas\b")
_GLASSES = re.compile(r"(\d+)\s*gelas")


def _water_log(clean):
    if not _WATER_LOG.search(clean):
        return None
    m = _GLASSES.search(clean)
    return max(1, min(10, int(m.group(1)))) if m else 1


def parse_widget_command(text):
    raw = (text or "").strip().lower()
    conv = currency.parse_conversion(raw)
    if conv:
        amount, frm, to = conv
        return [("currency", f"convert:{amount:.10g}:{frm}:{to}")]
    clean0 = re.sub(r"[^\w\s]", " ", raw)
    if not _BLOCK.intersection(clean0.split()) and len(clean0.split()) <= 9:
        n = _water_log(clean0)
        if n:
            return [("water", f"add:{n}")]
    clean = re.sub(r"[^\w\s]", " ", raw)
    words = clean.split()
    if not words or len(words) > _MAX_WORDS or _BLOCK.intersection(words):
        return []
    keys = [k for k, rx in _KEY_RX.items() if rx.search(clean)]
    if not keys:
        return []
    if "media" in keys and "music" in keys:
        keys.remove("music")            # "lagu spotify berikutnya" = satu perintah ke pemutar sistem
    out = []
    has_open, has_close = bool(_OPEN.search(clean)), bool(_CLOSE.search(clean))
    for k in keys[:2]:
        if k == "media" and _SKIPAD.search(clean):
            out.append((k, "skipad"))
        elif has_close and not _OPEN.search(clean):
            out.append((k, "close"))
        elif k == "media":
            if _SKIPAD.search(clean):
                out.append((k, "skipad"))
            elif _MUTE.search(clean):
                out.append((k, "mute"))
            elif _VOL_UP.search(clean):
                out.append((k, "volup"))
            elif _VOL_DOWN.search(clean):
                out.append((k, "voldown"))
            elif _PAUSE.search(clean):
                out.append((k, "pause"))
            elif _NEXT.search(clean):
                out.append((k, "next"))
            elif _PREV.search(clean):
                out.append((k, "prev"))
            elif _PLAY.search(clean):
                out.append((k, "play"))
            elif has_open or len(words) <= 3:
                out.append((k, "open"))
        elif k == "music":
            if _PAUSE.search(clean):
                out.append((k, "pause"))
            elif _NEXT.search(clean):
                out.append((k, "next"))
            elif _PREV.search(clean):
                out.append((k, "prev"))
            elif _PLAY.search(clean):
                out.append((k, "play"))
            elif has_open or len(words) <= 3:
                out.append((k, "open"))
        elif k == "pomodoro":
            if _PAUSE.search(clean):
                out.append((k, "pause"))
            elif _START.search(clean):
                out.append((k, "start"))
            elif has_open or len(words) <= 3:
                out.append((k, "open"))
        elif has_open or len(words) <= 3:
            out.append((k, "open"))
    return out
