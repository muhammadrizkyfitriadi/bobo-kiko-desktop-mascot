"""Pengenal perintah untuk mascot (murni Python, tanpa Qt).

Dua jalur:
  1. parse_commands(): kalimat pendek berbentuk perintah ("lari", "lompat dong", "lari ke kanan lalu lompat")
     dikenali lokal -> instan, gratis, dan jalan tanpa API key.
  2. extract_tags(): AI menyisipkan tag [aksi:nama] di akhir balasan untuk kalimat bebas; tag dibuang dari teks.

Perintah = (aksi, sisi) dengan sisi "kiri" / "kanan" / None.
"""
import re

# Aksi yang dimiliki semua karakter (selain yang ada di action_weights masing-masing).
UNIVERSAL = {"walk", "run", "fly", "down", "sleep", "idle", "follow"}

# Nama aksi -> deskripsi untuk prompt AI
ACTION_DESC = {
    "run": "berlari", "walk": "berjalan", "jump": "melompat", "flip": "salto di udara",
    "roll": "berguling seperti bola", "dance": "menari", "sit": "duduk", "wave": "melambai",
    "eat": "makan bambu", "yawn": "menguap", "look": "celingak-celinguk",
    "fly": "terbang melayang ke tengah layar", "down": "turun ke tanah", "sleep": "tidur",
    "idle": "diam / berhenti", "follow": "mengikuti kursor",
    "greet": "menyapa temanmu (maskot lain)", "chase": "mengejar temanmu (maskot lain)",
    "dance_with": "mengajak temanmu menari bersama", "sit_with": "duduk bersama temanmu",
    "wake_friend": "membangunkan temanmu yang sedang tidur",
}

# Aksi sosial: hanya tersedia bila ada maskot lain di layar. "sisi" pada perintah ini berisi NAMA teman (huruf kecil) atau None.
SOCIAL = {"greet", "chase", "dance_with", "sit_with", "wake_friend"}

# (aksi, pola). Urutan kemunculan di kalimat menentukan urutan eksekusi.
_PATTERNS = [
    ("run", r"\b(?:ber)?lari\w*|\bngebut\w*|\bkebut\w*"),
    ("jump", r"\b(?:me)?lompat\w*|\b(?:me)?loncat\w*"),
    ("flip", r"\bsalto\w*|\bjungkir\w*"),
    ("roll", r"\b(?:ber)?guling\w*|\b(?:meng)?gelinding\w*"),
    ("dance", r"\b(?:me)?nari\w*|\bjoget\w*|\bgoyang\w*|\bdansa\w*"),
    ("sit", r"\bduduk\w*"),
    ("wave", r"\b(?:me)?lambai\w*|\bsalam\b"),
    ("eat", r"\bmakan\w*|\bngemil\w*"),
    ("yawn", r"\b(?:meng|ng)?uap\w*"),
    ("sleep", r"\btidur\w*|\bistirahat\w*"),
    ("look", r"\bcelingak\w*|\btengok\w*"),
    ("fly", r"\bterbang\w*|\bmelayang\w*|\bnaik\b"),
    ("down", r"\bturun\w*|\bmendarat\w*"),
    ("walk", r"\b(?:ber)?jalan\w*"),
    ("follow", r"\bikuti\w*|\bmengikuti\w*|\bkejar\w*|\bmengejar\w*"),
    ("idle", r"\bdiam\w*|\bberhenti\w*|\bstop\b|\bhenti\w*|\bbangun\w*"),
]
_COMPILED = [(a, re.compile(p, re.IGNORECASE)) for a, p in _PATTERNS]

# Kalimat berikut dianggap bukan perintah (pertanyaan / larangan / cerita tentang diri pengguna)
_NOT_COMMAND_WORDS = {
    "bisa", "apakah", "apa", "kenapa", "mengapa", "bagaimana", "gimana", "kapan", "siapa", "dimana",
    "jangan", "tidak", "gak", "nggak", "ga", "bukan", "belum", "pernah", "kah", "suka",
    "aku", "saya", "gue", "gw", "kemarin", "tadi", "besok",
    "adalah", "yang", "karena", "kalau", "jika", "supaya", "agar", "sebab", "merupakan",  # kalimat pernyataan
}
_SIDE = re.compile(r"\b(kiri|kanan)\b", re.IGNORECASE)
_MAX_WORDS = 10
_MAX_COMMANDS = 3
_SIDE_ACTIONS = {"walk", "run", "roll"}


def available_actions(action_weights, has_friends=False):
    """Aksi yang boleh dilakukan sebuah karakter."""
    acts = UNIVERSAL | {k for k, v in (action_weights or {}).items()
                        if v and v > 0 and k in ACTION_DESC and k not in SOCIAL}
    return acts | SOCIAL if has_friends else acts


def _find(text, available):
    """[(posisi, aksi)] untuk semua pola yang cocok, tiap aksi sekali."""
    found = {}
    for action, rx in _COMPILED:
        if action not in available:
            continue
        m = rx.search(text)
        if m:
            found[action] = m.start()
    return sorted((pos, a) for a, pos in found.items())


# (aksi sosial, pola kata kerja, kata penyerta yang wajib ada atau None, aksi biasa yang digantikan)
_WITH = r"\bajak\w*|\bbareng\b|\bsama\b|\bdengan\b|\btemani\w*"
_SOCIAL_RULES = [
    ("chase", r"\bkejar\w*|\bmengejar\w*", None, "follow"),
    ("greet", r"\bsapa\w*|\bmenyapa\w*", None, None),
    ("dance_with", r"\b(?:me)?nari\w*|\bjoget\w*|\bgoyang\w*|\bdansa\w*", _WITH, "dance"),
    ("sit_with", r"\bduduk\w*", _WITH, "sit"),
    ("wake_friend", r"\bbangunk\w*|\bbanguni\w*|\bbangunin\w*|\bbangunkan\w*", None, "idle"),
]
_SOCIAL_COMPILED = [(a, re.compile(p, re.I), re.compile(w, re.I) if w else None, r)
                    for a, p, w, r in _SOCIAL_RULES]
_GROUP_WORDS = {"teman", "temanmu", "temannya", "kawan", "sahabat"}


def _social_hits(clean, words, available, friend_names, found):
    """Ubah `found` ({aksi: posisi}) bila kalimat menyebut teman (nama / 'teman') bersama kata kerja sosial."""
    names = [n.lower() for n in friend_names]
    mention = [n for n in names if n in words]
    if not mention and not _GROUP_WORDS.intersection(words):
        return None
    target = mention[0] if mention else None
    for action, rx, with_rx, replaces in _SOCIAL_COMPILED:
        if action not in available:
            continue
        m = rx.search(clean)
        if m and (with_rx is None or with_rx.search(clean)):
            found[action] = m.start()
            if replaces:
                found.pop(replaces, None)
    return target


def parse_commands(text, available, friend_names=()):
    """Kalimat -> [(aksi, sisi)]. Kosong bila bukan perintah yang jelas."""
    raw = (text or "").strip()
    if not raw or raw.endswith("?"):
        return []
    clean = re.sub(r"[^\w\s]", " ", raw.lower())
    words = clean.split()
    if not words or len(words) > _MAX_WORDS or _NOT_COMMAND_WORDS.intersection(words):
        return []
    found = {a: pos for pos, a in _find(clean, available)}
    target = _social_hits(clean, words, available, friend_names, found)
    hits = sorted((pos, a) for a, pos in found.items())
    if not hits:
        return []
    side_m = _SIDE.search(clean)
    side = side_m.group(1).lower() if side_m else None
    cmds = []
    for _, action in hits[:_MAX_COMMANDS]:
        if action in SOCIAL:
            cmds.append((action, target))
        else:
            cmds.append((action, side if action in _SIDE_ACTIONS else None))
    return cmds


# ----- permintaan "lihat layar" -----
_SCREEN_OBJ = re.compile(r"\b(?:layar\w*|desktop\w*|screen\w*|monitor\w*)\b")
_SCREEN_VERB = re.compile(
    r"\b(?:lihat\w*|liat\w*|baca\w*|cek\w*|intip\w*|perhatikan\w*|pahami\w*|mengerti|ngerti|jelaskan\w*|"
    r"tebak\w*|nonton\w*|apa)\b")
_SCREEN_BLOCK = {"jangan", "kenapa", "mengapa", "cara", "bagaimana", "gimana", "rusak", "gelap", "pecah", "mati",
                 "resolusi", "tidak", "nggak", "gak", "ga", "enggan", "bukan"}


_SCREEN_IMPLICIT = re.compile(r"\bapa yang (?:kamu |kau |lu )?(?:lihat|liat)\b")


def is_screen_request(text):
    """True bila pengguna meminta mascot melihat/memahami layar desktopnya ("lihat layarku", "apa yang ada di layar?")."""
    clean = re.sub(r"[^\w\s]", " ", (text or "").lower())
    words = clean.split()
    if not words or len(words) > 25 or _SCREEN_BLOCK.intersection(words):
        return False
    if _SCREEN_IMPLICIT.search(clean):
        return True
    return bool(_SCREEN_OBJ.search(clean) and _SCREEN_VERB.search(clean))


# ----- jalur AI -----
_TAG = re.compile(r"\[\s*aksi\s*:\s*([A-Za-z_]+)\s*(?:[,;]\s*([A-Za-z]+)\s*)?\]", re.IGNORECASE)


def _resolve(name, available):
    n = name.strip().lower()
    if n in ACTION_DESC:
        return n if n in available else None
    hits = _find(n, available)   # AI menulis kata Indonesia, mis. [aksi:lari]
    return hits[0][1] if hits else None


def extract_tags(reply, available):
    """(teks_bersih, [(aksi, sisi)]). Tag tak dikenal/di luar kemampuan dibuang tanpa dijalankan."""
    cmds = []
    for m in _TAG.finditer(reply or ""):
        action = _resolve(m.group(1), available)
        if action and len(cmds) < _MAX_COMMANDS:
            arg = m.group(2).lower() if m.group(2) else None
            if action in _SIDE_ACTIONS:
                side = arg if arg in ("kiri", "kanan") else None
            else:
                side = arg if action in SOCIAL else None    # nama teman
            cmds.append((action, side))
    clean = _TAG.sub("", reply or "")
    clean = re.sub(r"[ \t]+\n", "\n", clean).strip()
    return clean, cmds


def actions_prompt(available, friend_names=()):
    """Bagian system prompt yang mengajarkan AI memakai tag aksi."""
    lines = ", ".join(f"{k} ({ACTION_DESC[k]})" for k in sorted(available) if k in ACTION_DESC)
    friends = ""
    if friend_names and SOCIAL & set(available):
        friends = (" Temanmu di layar: " + ", ".join(friend_names) + ". Untuk aksi bersama teman, tulis nama teman di tag, "
                   "mis. [aksi:chase," + friend_names[0] + "] atau [aksi:dance_with," + friend_names[0] + "].")
    return (
        "Kamu bisa melakukan aksi fisik di layar. Aksi yang kamu punya: " + lines + ". "
        "Jika pengguna MENYURUH kamu melakukan salah satu aksi itu, balas singkat sesuai karakter lalu tambahkan "
        "tag [aksi:nama] di akhir balasan (nama persis seperti di daftar; boleh beberapa tag berurutan; "
        "untuk berlari/berjalan/berguling ke samping tulis [aksi:run,kiri] atau [aksi:run,kanan]). "
        "Jangan pakai tag bila pengguna hanya bertanya, bercerita, atau melarang. "
        "Jika diminta aksi yang tidak ada di daftar, tolak dengan ramah sesuai karakter tanpa tag. "
        "Jangan pernah menjelaskan atau menyebut tag ini." + friends
    )
