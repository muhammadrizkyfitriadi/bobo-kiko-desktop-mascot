"""Daftar putar (murni Python): pindai folder, urutan, acak, ulang."""
import os
import random

EXTENSIONS = (".mp3", ".wav", ".ogg", ".flac", ".m4a", ".wma", ".aac", ".opus")


def scan_folder(folder, limit=2000):
    files = []
    try:
        for root, _dirs, names in os.walk(folder):
            for n in names:
                if n.lower().endswith(EXTENSIONS):
                    files.append(os.path.join(root, n))
                    if len(files) >= limit:
                        return sorted(files, key=str.lower)
    except OSError:
        pass
    return sorted(files, key=str.lower)


def title_of(path):
    return os.path.splitext(os.path.basename(path))[0].replace("_", " ")


class Playlist:
    def __init__(self, files=None):
        self.files = list(files or [])
        self.index = 0
        self.shuffle = False
        self.loop = True
        self._order = []
        self._pos = 0
        self._rebuild()

    def _rebuild(self):
        self._order = list(range(len(self.files)))
        if self.shuffle:
            random.shuffle(self._order)
        self._pos = self._order.index(self.index) if self.index in self._order else 0

    def set_shuffle(self, on):
        self.shuffle = on
        self._rebuild()

    def __len__(self):
        return len(self.files)

    def current(self):
        return self.files[self.index] if self.files else None

    def _go(self, step):
        if not self.files:
            return None
        pos = self._pos + step
        if not 0 <= pos < len(self._order):
            if not self.loop and step > 0:
                return None
            pos %= len(self._order)
        self._pos = pos
        self.index = self._order[pos]
        return self.current()

    def next(self):
        return self._go(1)

    def prev(self):
        return self._go(-1)
