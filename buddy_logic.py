"""Bobo/Kiko kecil di pojok video yang bereaksi pada gestur (murni Python)."""
import math

REACT = {"telunjuk": "curious", "jempol": "jump", "damai": "dance", "telapak": "wave", "ok": "jump", "rock": "dance", "kepal": "pout"}
FPS = {"idle": 3.0, "wave": 6.0, "dance": 6.0, "jump": 6.0, "curious": 3.0, "pout": 3.0, "sleep": 1.5}
DURATION = {"wave": 3.0, "dance": 2.8, "jump": 1.6, "curious": 2.2, "pout": 2.2}
SLEEP_AFTER = 25.0
PREFIXES = list(FPS)


class Buddy:
    """update(now, hand_present, counts) -> (prefix, frame_index, dy) ; dy = geser vertikal (pecahan tinggi sprite, negatif = naik)."""

    def __init__(self, delay=0.0):
        self.delay = delay
        self.pending = []
        self.state, self.since = "idle", 0.0
        self.last_activity = None

    def event(self, now, gesture):
        r = REACT.get(gesture)
        if r:
            self.pending.append((now + self.delay, r))

    def update(self, now, hand_present, counts):
        if self.last_activity is None:
            self.last_activity, self.since = now, now
        if hand_present:
            self.last_activity = now
        due = [p for p in self.pending if p[0] <= now]
        self.pending = [p for p in self.pending if p[0] > now]
        if due:
            self.last_activity = now
            self.state, self.since = due[-1][1], now
        elif self.state == "sleep":
            if now - self.last_activity < 1.0:           # tangan muncul -> bangun dengan melompat
                self.state, self.since = "jump", now
        elif self.state in DURATION:
            if now - self.since >= DURATION[self.state]:
                self.state, self.since = "idle", now
        elif self.state == "idle" and now - self.last_activity >= SLEEP_AFTER:
            self.state, self.since = "sleep", now
        prefix = self.state if counts.get(self.state) else "idle"
        n = max(1, counts.get(prefix, 1))
        t = now - self.since
        frame = int(t * FPS.get(prefix, 3.0)) % n
        dy = 0.0
        if prefix == "jump":
            dy = -0.28 * abs(math.sin(t * math.pi / 0.8))
        elif prefix == "dance":
            dy = -0.06 * abs(math.sin(t * math.pi * 2))
        elif prefix == "idle":
            dy = -0.015 * math.sin(t * 2.0)
        return prefix, frame, dy


def corner_positions(corner, W, H, size, n):
    """Pusat tiap maskot (n buah) di pojok; maskot ke-2 bergeser ke arah dalam. size = sisi sprite (px)."""
    m = int(size * 0.12) + 6
    cx = m + size / 2 if "kiri" in corner else W - m - size / 2
    cy = m + size / 2 if "atas" in corner else H - m - size / 2
    step = size * 0.85 * (1 if "kiri" in corner else -1)
    return [(cx + i * step, cy) for i in range(n)]
