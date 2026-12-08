"""Mood & kedekatan maskot (murni Python, tanpa Qt).

- happy  : 0..100, suasana hati sesaat. Naik saat diajak main, turun pelan saat dicuekin; selalu condong ke 55.
- bond   : poin kedekatan, hanya naik (tidak turun). Menentukan level: Baru kenal -> Teman -> Sahabat -> Sahabat karib.
- Tersimpan ke JSON (LifeStore) per karakter, termasuk aksesori yang dipakai.
"""
import json
import os
import time

BASELINE = 55.0
DECAY_GRACE = 10 * 60          # detik tanpa interaksi sebelum mood mulai turun
DECAY_PER_MIN = 1.0            # poin per menit sesudah masa tenggang
OFFLINE_FLOOR = 35.0           # mood tidak jatuh di bawah ini hanya karena aplikasi lama mati
LEVELS = [(0, "Baru kenal"), (40, "Teman"), (150, "Sahabat"), (400, "Sahabat karib")]

# event -> (delta mood, delta bond)
EVENTS = {
    "click": (1.5, 0.2),
    "chat": (3.0, 1.0),
    "feed": (14.0, 3.0),
    "game": (10.0, 3.0),
    "game_win": (6.0, 2.0),
    "dress": (6.0, 1.0),
    "pet": (4.0, 0.5),
    "poke": (-4.0, 0.0),        # dicolek terus-menerus sampai ngambek
    "friend": (2.0, 0.0),
}


# ----- "ngambek": kemarahan (anger 0..100) naik saat pengguna aktif di PC tapi mencuekin maskot
TEMPER_GRACE = 8 * 60          # detik dicuekin (pengguna aktif) sebelum mulai kesal
ANGER_PER_MIN = 2.0            # poin/menit setelah masa tenggang (dikali tingkat "baper")
ANGER_COOL_PER_MIN = 0.6       # reda sendiri bila pengguna diam/pergi
ANGER_EVENTS = {"click": -3.0, "chat": -10.0, "feed": -25.0, "game": -30.0, "game_win": -5.0,
                "dress": -10.0, "pet": -12.0, "poke": 8.0, "sorry": -18.0}
TEMPER_STAGES = [(75, 3, "ngamuk"), (45, 2, "marah"), (20, 1, "kesal")]
TEMPER_ICON = {"kesal": "😒", "marah": "😠", "ngamuk": "🤬"}
CHAOS_MULT = {0: 1.0, 1: 1.4, 2: 2.0, 3: 2.5}      # pengali kecepatan jadwal mode mengacau (bila sudah diizinkan pengguna)
REFUSE_CHANCE = {0: 0.0, 1: 0.0, 2: 0.3, 3: 0.5}
TEMPER_RATE = {1: 0.6, 2: 1.0, 3: 1.7}              # Sabar / Normal / Baperan


def temper_stage(anger):
    for need, stage, _ in TEMPER_STAGES:
        if anger >= need:
            return stage
    return 0


def temper_name(anger):
    for need, _, name in TEMPER_STAGES:
        if anger >= need:
            return name
    return "tenang"


# pengali bobot aksi menurut tingkat kemarahan (marah = lebih "heboh", bukan lesu)
_TEMPER_BOOST = {
    1: {"look": 1.5, "wave": 1.3, "dance": 0.6},
    2: {"jump": 2.0, "run": 2.0, "roll": 1.4, "sit": 0.6, "dance": 0.2, "wave": 0.3, "sleep": 0.4},
    3: {"jump": 2.8, "run": 2.8, "roll": 1.8, "flip": 1.6, "sit": 0.4, "dance": 0.1, "wave": 0.2, "sleep": 0.2, "yawn": 0.3},
}

DEFAULT_TEMPER_LINES = {
    "kesal": ["Hmm... kamu sibuk banget ya.", "Aku di sini lho...", "Kok aku dicuekin?"],
    "marah": ["Hmph! Dari tadi nggak dilirik!", "Aku kesal, tahu!", "Kamu lebih sayang laptopmu ya?!"],
    "ngamuk": ["AKU NGAMBEK!!", "CUEK TERUS! Hmph!!", "Main sama aku sekarang atau aku iseng!"],
    "cemburu": ["Kok {other} terus yang diajak?", "{other} terus... aku kapan?"],
    "damai": ["Hmph... oke, aku maafin. Tapi jangan cuekin lagi ya!", "Iya deh iya... aku nggak marah lagi."],
    "ogah": ["Ogah! Kamu cuekin aku dari tadi!", "Nggak mau! Main sama aku dulu!"],
    "maaf_ok": ["Hmph... iya, kumaafin.", "Yaudah, tapi ajak main ya!"],
    "maaf_santai": ["Minta maaf buat apa? Aku nggak marah kok~", "Hehe, aku baik-baik saja!"],
}


def clamp(v, lo=0.0, hi=100.0):
    return max(lo, min(hi, v))


def level_of(bond):
    name = LEVELS[0][1]
    for need, label in LEVELS:
        if bond >= need:
            name = label
    return name


def next_level(bond):
    """(poin_tersisa, nama_level_berikutnya) atau None bila sudah tertinggi."""
    for need, label in LEVELS:
        if bond < need:
            return int(need - bond + 0.999), label
    return None


def mood_name(happy, hour=None):
    if hour is not None and (hour >= 23 or hour < 4) and happy < 80:
        return "mengantuk"
    if happy >= 80:
        return "gembira"
    if happy >= 60:
        return "senang"
    if happy >= 40:
        return "biasa"
    if happy >= 20:
        return "murung"
    return "sedih"


MOOD_ICON = {"gembira": "🤩", "senang": "😊", "biasa": "🙂", "murung": "😔", "sedih": "😢", "mengantuk": "😴"}

# pengali bobot aksi per suasana hati
_BOOST = {
    "gembira": {"dance": 1.8, "jump": 1.8, "flip": 1.8, "run": 1.5, "wave": 1.5, "sleep": 0.4, "sit": 0.6},
    "senang": {"dance": 1.3, "jump": 1.3, "wave": 1.3, "flip": 1.3},
    "biasa": {},
    "murung": {"sit": 2.0, "sleep": 1.8, "yawn": 1.6, "look": 1.6, "dance": 0.4, "jump": 0.4, "flip": 0.4, "run": 0.5},
    "sedih": {"sit": 3.0, "sleep": 2.2, "yawn": 1.8, "look": 2.0, "dance": 0.2, "jump": 0.2, "flip": 0.2, "run": 0.3, "wave": 0.4},
    "mengantuk": {"sleep": 2.5, "yawn": 2.5, "sit": 1.6, "dance": 0.4, "jump": 0.4, "flip": 0.4, "run": 0.5},
}

# ucapan spontan bila karakter tidak punya `mood_lines` sendiri
DEFAULT_LINES = {
    "gembira": ["Hari ini seru banget!", "Aku senang banget bareng kamu!"],
    "senang": ["Hehe, enak ya hari ini.", "Terima kasih sudah main bareng~"],
    "murung": ["Sepi ya... main yuk?", "Kamu sibuk ya?"],
    "sedih": ["Aku kangen diajak main...", "Jangan lupain aku ya..."],
    "mengantuk": ["Hoaam... sudah malam...", "Mataku berat..."],
}


class Mood:
    def __init__(self, happy=BASELINE, bond=0.0, worn=None, last_seen=None, now=None, anger=0.0):
        self.anger = clamp(float(anger))
        self.reconciled = False       # True sesaat setelah amarah reda berkat interaksi (dibaca & dihapus oleh LifeSystem)
        self.happy = clamp(float(happy))
        self.bond = max(0.0, float(bond))
        self.worn = list(worn or [])
        self.quiet = 0.0              # detik sejak interaksi terakhir (sesi ini)
        self.dirty = False
        if last_seen is not None:
            self._offline_decay((now if now is not None else time.time()) - float(last_seen))

    # ----- waktu
    def _offline_decay(self, away_seconds):
        if away_seconds > 0:
            self.anger = max(0.0, self.anger - away_seconds / 60.0 * ANGER_COOL_PER_MIN * 2.0)   # tidur/mati: amarah reda
        if away_seconds <= DECAY_GRACE:
            return
        lost = (away_seconds - DECAY_GRACE) / 60.0 * DECAY_PER_MIN * 0.3     # mati != dicuekin: lebih ringan
        if self.happy > OFFLINE_FLOOR:
            self.happy = max(OFFLINE_FLOOR, self.happy - lost)
        elif self.happy < BASELINE:
            pass

    def tick(self, dt):
        """Panggil tiap frame dengan dt detik."""
        self.quiet += dt
        if self.quiet > DECAY_GRACE and self.happy > 10:
            self.happy = max(10.0, self.happy - DECAY_PER_MIN * dt / 60.0)
            self.dirty = True

    def tick_temper(self, dt, active, rate=1.0, enabled=True):
        """active: pengguna sedang memakai PC. Amarah naik hanya saat pengguna aktif tapi mencuekin maskot."""
        before = self.anger
        if enabled and active and self.quiet > TEMPER_GRACE:
            self.anger = clamp(self.anger + ANGER_PER_MIN * rate * dt / 60.0)
        elif self.anger > 0:
            self.anger = max(0.0, self.anger - (ANGER_COOL_PER_MIN * (4.0 if not enabled else 1.0)) * dt / 60.0)
        if self.anger != before:
            self.dirty = True

    def temper(self):
        return temper_stage(self.anger)

    # ----- peristiwa
    def event(self, name):
        dm, db = EVENTS.get(name, (0.0, 0.0))
        da = ANGER_EVENTS.get(name, 0.0)
        if da:
            before = self.temper()
            self.anger = clamp(self.anger + da)
            if before >= 1 and self.temper() == 0:
                self.reconciled = True
        if name != "poke":
            self.quiet = 0.0
        self.happy = clamp(self.happy + dm)
        self.bond += db
        self.dirty = True

    # ----- efek
    def name(self, hour=None):
        return mood_name(self.happy, hour)

    def level(self):
        return level_of(self.bond)

    def adjust(self, weights, hour=None):
        """Salinan bobot aksi yang sudah dikalikan sesuai suasana hati."""
        boost = _BOOST.get(self.name(hour), {})
        tb = _TEMPER_BOOST.get(self.temper(), {})
        return {k: v * boost.get(k, 1.0) * tb.get(k, 1.0) for k, v in weights.items()}

    def persona_note(self, hour=None):
        n = self.name(hour)
        lv = self.level()
        note = (f"Suasana hatimu sekarang: {n}. Kedekatanmu dengan pengguna: {lv}. "
                f"Biarkan suasana hati dan kedekatan itu terasa halus dalam gaya bicaramu "
                f"(mis. lebih ceria bila gembira, lebih pelan bila murung, lebih akrab bila sahabat), "
                f"tanpa menyebut angka atau menjelaskannya.")
        t = temper_name(self.anger)
        if t != "tenang":
            note += (f" Kamu sedang {t} karena sudah lama dicuekin pengguna. Tunjukkan dengan gaya lucu dan manja (merajuk, "
                     f"pura-pura cuek, minta diajak main), tidak kasar dan tidak menyakiti. Kamu langsung luluh kalau diajak main, "
                     f"disapa baik-baik, atau dimintai maaf.")
        return note

    def status_text(self, name, hour=None):
        n = self.name(hour)
        nxt = next_level(self.bond)
        extra = f" · {nxt[0]} poin lagi jadi {nxt[1]}" if nxt else " · level tertinggi!"
        t = temper_name(self.anger)
        if t != "tenang":
            extra += f" · {TEMPER_ICON[t]} {t}"
        acc = ""
        if self.worn:
            acc = " · memakai " + ", ".join(self.worn)
        return f"{name}: {MOOD_ICON.get(n, '')} {n} · {self.level()}{extra}{acc}"

    # ----- simpan
    def to_dict(self, now=None):
        return {"happy": round(self.happy, 1), "bond": round(self.bond, 1), "worn": self.worn, "anger": round(self.anger, 1),
                "last_seen": now if now is not None else time.time()}


class LifeStore:
    """JSON sederhana: {nama_karakter: Mood.to_dict()}. Gagal baca/tulis tidak pernah membuat aplikasi error."""

    def __init__(self, path):
        self.path = path
        self.data = {}
        try:
            with open(path, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                self.data = d
        except Exception:
            pass

    def load(self, name, now=None):
        d = self.data.get(name) or {}
        try:
            return Mood(d.get("happy", BASELINE), d.get("bond", 0.0), d.get("worn"), d.get("last_seen"), now, d.get("anger", 0.0))
        except Exception:
            return Mood()

    def save(self, moods, now=None):
        """moods: {nama: Mood}"""
        for name, m in moods.items():
            self.data[name] = m.to_dict(now)
            m.dirty = False
        try:
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.path)
            return True
        except Exception:
            return False
