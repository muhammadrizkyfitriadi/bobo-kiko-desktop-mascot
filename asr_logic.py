"""Logika murni pengenalan suara lirik (tanpa Qt, tanpa model): potong audio, lewati senyap, saring halusinasi, buang ulangan,
dan aturan KAPAN fitur boleh jalan. Model & penangkap suara ada di asr_worker.py."""
import re

RATE = 16000                       # Whisper memakai 16 kHz mono
CHUNK_SEC = 5.0                    # panjang potongan yang dikirim ke model
MIN_RMS = 0.006                    # di bawah ini dianggap senyap (tidak dikirim ke model)
MODELS = ["tiny", "base", "small", "medium"]
DEFAULT_MODEL = "small"
MODEL_INFO = {"tiny": "tercepat, kurang akurat (~75 MB)", "base": "cepat, lumayan (~150 MB)",
              "small": "seimbang, disarankan (~500 MB)", "medium": "paling akurat, berat (~1,5 GB)"}
LANGS = {"auto": "Otomatis", "id": "Indonesia", "en": "Inggris", "ja": "Jepang", "ko": "Korea", "ms": "Melayu",
         "es": "Spanyol", "zh": "Mandarin"}
LANG_ALIAS = {"auto": ["otomatis", "auto"], "id": ["indonesia", "indo"], "en": ["inggris", "english"], "ja": ["jepang", "japanese"],
              "ko": ["korea", "korean"], "ms": ["melayu", "malaysia"], "es": ["spanyol", "spanish"], "zh": ["mandarin", "cina", "china"]}

CONSENT_TEXT = ("Pengenalan suara akan MENDENGARKAN suara yang keluar dari speaker (musik/video yang sedang kamu putar) dan "
                "mengubahnya jadi teks lirik memakai model di komputermu sendiri. Audio diproses di sini, TIDAK dikirim ke "
                "internet dan TIDAK disimpan. Model perlu diunduh sekali (ratusan MB) dan memakai CPU saat bekerja. "
                "Fitur ini mati secara bawaan dan bisa dimatikan kapan saja.")

# frasa yang sering "dikarang" Whisper saat audio hanya musik/senyap
_HALLU = [
    r"thanks? for watching", r"thank you for watching", r"terima ?kasih (?:telah|sudah|atas)? ?(?:menonton|nonton|menyaksikan)",
    r"jangan lupa (?:untuk )?(?:subscribe|like|berlangganan)", r"subscribe", r"like,? (?:share|comment)", r"subtitles? (?:by|made)",
    r"amara\.org", r"subtitle", r"sampai jumpa", r"see you (?:next|in the)", r"please subscribe", r"www\.", r"https?://",
    r"^\W*(?:music|musik|applause|tepuk tangan|silence|\[.*\]|\(.*\))\W*$", r"^[\W_♪♫🎵🎶]*$",
]
_HALLU_RE = re.compile("|".join(_HALLU), re.I)


# ----- audio
def to_mono_16k(data, rate):
    """data: array float (n,) atau (n, ch) -> array float32 mono 16 kHz (interpolasi linear). Masukan aneh -> array kosong."""
    import numpy as np
    try:
        a = np.asarray(data, dtype=np.float32)
        if a.size == 0 or not rate or rate <= 0:
            return np.zeros(0, dtype=np.float32)
        if a.ndim > 1:
            a = a.mean(axis=1)
        a = np.nan_to_num(a, nan=0.0, posinf=0.0, neginf=0.0)
        if int(rate) != RATE:
            n = max(1, int(round(len(a) * RATE / float(rate))))
            a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)
        return np.clip(a, -1.0, 1.0).astype(np.float32)
    except Exception:
        return np.zeros(0, dtype=np.float32)


def rms(a):
    import numpy as np
    if a is None or len(a) == 0:
        return 0.0
    return float(np.sqrt(np.mean(np.square(a, dtype=np.float64))))


def is_silent(a, thr=MIN_RMS):
    return rms(a) < thr


class ChunkBuffer:
    """Mengumpulkan potongan kecil audio hingga cukup panjang. take() -> array|None."""

    def __init__(self, sec=CHUNK_SEC):
        self.need = int(sec * RATE)
        self.parts, self.n = [], 0

    def add(self, a):
        import numpy as np
        if a is None or len(a) == 0:
            return
        self.parts.append(a)
        self.n += len(a)
        if self.n > self.need * 3:                  # penumpukan (model lambat): buang yang terlama, jangan menggelembung
            joined = np.concatenate(self.parts)[-self.need * 2:]
            self.parts, self.n = [joined], len(joined)

    def ready(self):
        return self.n >= self.need

    def take(self):
        import numpy as np
        if not self.ready():
            return None
        a = np.concatenate(self.parts)
        out, rest = a[:self.need], a[self.need:]
        self.parts, self.n = ([rest], len(rest)) if len(rest) else ([], 0)
        return out

    def clear(self):
        self.parts, self.n = [], 0


# ----- teks
def clean_text(t):
    t = re.sub(r"\s+", " ", (t or "")).strip()
    return t.strip("♪♫🎵🎶 -–—\"'")


def is_hallucination(t):
    t = (t or "").strip()
    if len(t) < 2:
        return True
    if _HALLU_RE.search(t):
        return True
    words = t.lower().split()
    if len(words) >= 6 and len(set(words)) <= 2:     # "la la la la la la" berulang tanpa henti
        return True
    return False


def _norm(t):
    return re.sub(r"[^\w]+", " ", (t or "").lower()).strip()


class Dedupe:
    """Membuang baris yang sama/hampir sama dengan beberapa baris terakhir (potongan yang beririsan)."""

    def __init__(self, keep=4):
        self.keep, self.recent = keep, []

    def accept(self, text):
        n = _norm(text)
        if not n:
            return False
        for r in self.recent:
            if n == r or (len(n) > 8 and (n in r or r in n)):
                return False
        self.recent.append(n)
        self.recent = self.recent[-self.keep:]
        return True

    def reset(self):
        self.recent = []


def segments_to_lines(segments, dedupe=None):
    """segments: [(start, end, text)] -> [(text, dur, tunda)] sudah bersih. Durasi tampil mengikuti panjang segmen (2.5–6 dtk);
    tunda = jeda (detik) dari baris pertama agar baris-baris dalam satu potongan muncul sesuai urutan waktunya."""
    out, first = [], None
    for seg in segments or []:
        try:
            s, e, txt = float(seg[0]), float(seg[1]), seg[2]
        except Exception:
            continue
        txt = clean_text(txt)
        if not txt or is_hallucination(txt):
            continue
        if dedupe is not None and not dedupe.accept(txt):
            continue
        first = s if first is None else first
        out.append((txt, max(2.5, min(6.0, (e - s) + 1.5)), max(0.0, min(CHUNK_SEC, s - first))))
    return out


# ----- aturan jalan/berhenti
def should_run(enabled, consent, playing, lyrics_state, always=False, has_title=True):
    """Fitur hanya aktif bila: diaktifkan + disetujui + ada lagu yang SEDANG diputar + (lirik tidak ada atau mode 'selalu')."""
    if not (enabled and consent and playing and has_title):
        return False
    if always:
        return lyrics_state not in ("mencari",)
    return lyrics_state in ("kosong", "galat")


def clean_model(m):
    return m if m in MODELS else DEFAULT_MODEL


def clean_lang(l):
    return l if l in LANGS else "auto"


def lang_from_text(clean):
    for code, aliases in LANG_ALIAS.items():
        if any(re.search(r"\b" + a + r"\b", clean) for a in aliases):
            return code
    return None
