"""Pomodoro (murni Python): fokus -> istirahat, dengan istirahat panjang tiap beberapa siklus."""


class PomodoroTimer:
    def __init__(self, work=25, rest=5, long_rest=15, cycles=4):
        self.work, self.rest, self.long_rest, self.cycles = work, rest, long_rest, cycles
        self.mode = "work"
        self.running = False
        self.completed = 0
        self.remaining = work * 60.0

    def duration(self, mode=None):
        mode = mode or self.mode
        if mode == "work":
            return self.work * 60.0
        if mode == "long":
            return self.long_rest * 60.0
        return self.rest * 60.0

    def set_durations(self, work, rest):
        was_full = self.remaining >= self.duration() - 0.5 and not self.running
        self.work, self.rest = max(1, int(work)), max(1, int(rest))
        if was_full:
            self.remaining = self.duration()

    def start(self):
        self.running = True

    def pause(self):
        self.running = False

    def reset(self):
        self.running = False
        self.mode = "work"
        self.remaining = self.duration()

    def skip(self):
        """Lompat ke fase berikutnya tanpa menghitung siklus selesai."""
        self._advance(count=False)

    def _advance(self, count=True):
        if self.mode == "work":
            if count:
                self.completed += 1
            self.mode = "long" if self.completed and self.completed % self.cycles == 0 else "rest"
            self.running = True            # istirahat langsung jalan
        else:
            self.mode = "work"
            self.running = False           # fokus berikutnya menunggu kamu menekan Mulai
        self.remaining = self.duration()

    def tick(self, dt):
        """Majukan waktu. Mengembalikan 'work_done' / 'rest_done' saat satu fase selesai."""
        if not self.running:
            return None
        self.remaining -= dt
        if self.remaining > 0:
            return None
        was = self.mode
        self._advance()
        return "work_done" if was == "work" else "rest_done"

    def mmss(self):
        s = max(0, int(self.remaining + 0.999))
        return f"{s // 60:02d}:{s % 60:02d}"

    def label(self):
        return {"work": "🍅 Fokus", "rest": "☕ Istirahat", "long": "🌴 Istirahat panjang"}[self.mode]
