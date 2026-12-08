"""Model daftar catatan/to-do (murni Python)."""


class NotesModel:
    MAX_ITEMS = 60
    MAX_LEN = 200

    def __init__(self, items=None):
        self.items = []
        for it in items or []:
            if isinstance(it, dict) and str(it.get("t", "")).strip():
                self.items.append({"t": str(it["t"]).strip()[:self.MAX_LEN], "d": bool(it.get("d"))})

    def add(self, text):
        text = (text or "").strip()
        if not text or len(self.items) >= self.MAX_ITEMS:
            return False
        self.items.append({"t": text[:self.MAX_LEN], "d": False})
        return True

    def toggle(self, i):
        if 0 <= i < len(self.items):
            self.items[i]["d"] = not self.items[i]["d"]
            return self.items[i]["d"]
        return None

    def remove(self, i):
        if 0 <= i < len(self.items):
            del self.items[i]

    def clear_done(self):
        n = len(self.items)
        self.items = [x for x in self.items if not x["d"]]
        return n - len(self.items)

    def counts(self):
        done = sum(1 for x in self.items if x["d"])
        return done, len(self.items)

    def to_list(self):
        return [dict(x) for x in self.items]
