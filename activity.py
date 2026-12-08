"""Membaca kebiasaan pemakaian komputer dengan ringan (murni Python, kecuali idle_seconds di Windows).

PRIVASI: yang dibaca HANYA "sudah berapa detik sejak masukan terakhir (mouse/keyboard)" dan jam sekarang.
Tidak ada tombol yang direkam, tidak ada isi layar, tidak ada yang dikirim ke mana pun.

Peristiwa yang dihasilkan Activity.update(): "morning", "late_night", "long_work", "away", "back".
"""
import sys

IS_WIN = sys.platform.startswith("win")

AWAY_AFTER = 5 * 60          # tidak ada masukan selama ini -> "away"
BREAK_RESETS = 3 * 60        # jeda sependek ini dianggap masih satu sesi kerja
WORK_LIMIT = 50 * 60         # sesi kerja tanpa jeda >= ini -> "long_work"
WORK_REPEAT = 40 * 60        # ulangi saran istirahat setiap sekian detik
NIGHT_REPEAT = 45 * 60
NIGHT_HOURS = (0, 1, 2, 3, 4)


def idle_seconds():
    """Detik sejak masukan terakhir; None bila tidak bisa dibaca (bukan Windows / galat)."""
    if not IS_WIN:
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class LASTINPUTINFO(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]

        info = LASTINPUTINFO()
        info.cbSize = ctypes.sizeof(info)
        if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
            return None
        tick = ctypes.windll.kernel32.GetTickCount() & 0xFFFFFFFF
        return ((tick - info.dwTime) & 0xFFFFFFFF) / 1000.0
    except Exception:
        return None


class Activity:
    def __init__(self):
        self.work = 0.0            # detik kerja berturut-turut
        self.since_work_msg = 1e9
        self.since_night_msg = 1e9
        self.is_away = False
        self.last_day = None
        self.t = 0.0

    def update(self, dt, idle, hour, day):
        """dt: detik sejak panggilan terakhir; idle: detik sejak masukan terakhir (None = tak diketahui);
        hour: 0-23; day: penanda hari (mis. date). Mengembalikan daftar peristiwa (bisa kosong)."""
        ev = []
        self.t += dt
        self.since_work_msg += dt
        self.since_night_msg += dt
        if idle is None:
            return ev
        if idle >= AWAY_AFTER:
            if not self.is_away:
                self.is_away = True
                ev.append("away")
            self.work = 0.0
            return ev
        if self.is_away:
            self.is_away = False
            ev.append("back")
        if idle > BREAK_RESETS:
            self.work = 0.0
        else:
            self.work += dt
        if self.last_day != day:
            first = self.last_day is None
            self.last_day = day
            if 4 <= hour < 11 and not first:
                ev.append("morning")
        if self.work >= WORK_LIMIT and self.since_work_msg >= WORK_REPEAT:
            self.since_work_msg = 0.0
            ev.append("long_work")
        if hour in NIGHT_HOURS and self.since_night_msg >= NIGHT_REPEAT and not self.is_away:
            self.since_night_msg = 0.0
            ev.append("late_night")
        return ev


DEFAULT_ACTIVITY_LINES = {
    "morning": ["Selamat pagi! Semangat hari ini!"],
    "late_night": ["Sudah larut malam... tidur yuk?"],
    "long_work": ["Sudah lama di depan layar. Istirahat dulu yuk!"],
    "away": [],
    "back": ["Eh, kamu kembali!"],
}
