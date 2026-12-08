"""Bagian murni (tanpa Qt) dari sistem widget: penyimpanan status dan penempatan otomatis."""
import json
import os
import tempfile


class StateStore:
    """Status widget (posisi, terlihat, catatan, pengaturan) disimpan di satu file JSON."""

    def __init__(self, path):
        self.path = path
        self.data = {}
        try:
            with open(path, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                self.data = {k: v for k, v in d.items() if isinstance(v, dict)}
        except Exception:
            self.data = {}

    def get(self, key):
        return self.data.setdefault(key, {})

    def update(self, key, **kw):
        self.get(key).update(kw)
        self.save()

    def save(self):
        try:
            d = os.path.dirname(self.path) or "."
            fd, tmp = tempfile.mkstemp(dir=d, suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.path)
        except Exception:
            pass   # gagal menyimpan tidak boleh merusak program


def _overlap(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def find_slot(size, others, area, margin=16, gap=12, step=8):
    """Cari posisi (x, y) yang tidak menimpa widget lain. Mulai dari pojok kanan atas, kolom ke kiri.
    size=(w,h); others=[(x,y,w,h)]; area=(left, top, width, height)."""
    w, h = size
    left, top, aw, ah = area
    col = 0
    while True:
        x = left + aw - w - margin - col * (w + gap)
        if x < left + margin:
            break
        y = top + margin
        while y + h <= top + ah - margin:
            if not any(_overlap((x, y, w, h), o) for o in others):
                return int(x), int(y)
            y += step
        col += 1
    return int(left + margin), int(top + margin)


def clamp_pos(x, y, size, area, keep=40):
    """Pastikan widget tetap terlihat (minimal `keep` px) di dalam area layar."""
    w, h = size
    left, top, aw, ah = area
    x = max(left - w + keep, min(x, left + aw - keep))
    y = max(top, min(y, top + ah - keep))
    return int(x), int(y)
