"""Pencatat minum air (murni Python)."""
import datetime

QUIET = (22, 7)     # jam tenang: tidak ada pengingat dari 22:00 sampai 07:00


class WaterTracker:
    KEEP_DAYS = 30

    def __init__(self, state):
        self.s = state
        self.s.setdefault("goal", 8)
        self.s.setdefault("count", 0)
        self.s.setdefault("history", {})
        self.s.setdefault("remind", True)
        self.s.setdefault("interval", 60)

    @property
    def goal(self):
        return max(1, int(self.s["goal"]))

    @property
    def count(self):
        return int(self.s["count"])

    def rollover(self, today):
        """Pindahkan hitungan hari lalu ke riwayat bila hari sudah berganti."""
        day = self.s.get("day")
        if day != str(today):
            if day:
                self.s["history"][day] = self.count
                for k in sorted(self.s["history"])[:-self.KEEP_DAYS]:
                    del self.s["history"][k]
            self.s["day"] = str(today)
            self.s["count"] = 0

    def add(self, n, today):
        self.rollover(today)
        self.s["count"] = max(0, min(99, self.count + int(n)))
        return self.count

    def reached(self):
        return self.count >= self.goal

    def history(self, today, days=7):
        """[(tanggal, jumlah)] untuk `days` hari terakhir sebelum hari ini (terbaru di akhir)."""
        out = []
        for i in range(days, 0, -1):
            d = today - datetime.timedelta(days=i)
            out.append((d, int(self.s["history"].get(str(d), 0))))
        return out

    def average(self, today, days=7):
        vals = [c for _, c in self.history(today, days)]
        return sum(vals) / len(vals) if vals else 0.0


def in_quiet_hours(now, quiet=QUIET):
    h = now.hour
    start, end = quiet
    return h >= start or h < end if start > end else start <= h < end


def reminder_due(now, last_event, interval_min, enabled=True, reached=False):
    """Perlu mengingatkan minum? last_event = waktu terakhir minum / pengingat / program dibuka."""
    if not enabled or reached or in_quiet_hours(now):
        return False
    return last_event is None or (now - last_event).total_seconds() >= interval_min * 60
