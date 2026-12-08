"""Otak layanan lirik (murni Python, tanpa Qt): menggabungkan info media -> jam -> lirik (cache/LRCLIB) -> baris yang harus tampil.
Qt hanya memanggil feed() saat info media datang, tick() berkala, dan menyediakan emit()/spawn()."""
import threading

import lyrics_logic as ll


class LyricsEngine:
    def __init__(self, cache, emit, fetch=None, spawn=None, offset_ms=0, post=None):
        """emit(text, dur, idx) dipanggil saat baris baru harus tampil.
        fetch(title, artist, duration) -> rekaman|None (default: LRCLIB). spawn(fn): menjalankan fn di thread latar."""
        self.cache, self.emit = cache, emit
        self.fetch = fetch or ll.fetch
        self.spawn = spawn or (lambda fn: threading.Thread(target=fn, daemon=True).start())
        self.post = post or (lambda fn: fn())          # mengantar fn ke thread GUI (Qt) setelah fetch selesai di thread latar
        self.offset = offset_ms / 1000.0
        self.clock, self.sched = ll.Clock(), ll.Scheduler()
        self.enabled = True
        self.info = None
        self.state = "idle"            # idle | mencari | sinkron | perkiraan | kosong | instrumental | galat
        self.approx_clock = True
        self.source = ""
        self.pending = None
        self.on_track = None           # dipanggil saat lagu berganti (membersihkan lirik lama di layar)
        self.on_state = None           # dipanggil saat state berubah (untuk status di pengaturan)

    # ----- masukan
    def set_offset(self, ms):
        self.offset = max(-5.0, min(5.0, ms / 1000.0))

    def _set_state(self, s):
        if s != self.state:
            self.state = s
            if self.on_state:
                self.on_state(s)

    def feed(self, info, now):
        """info: hasil media_control.now_playing() atau None."""
        self.info = info
        if not info or not info.get("title"):
            self.clock.playing = False
            return
        changed = self.clock.update(info, now)
        if changed:
            if self.on_track:
                self.on_track()
            self.sched.set_lines([])
            self.approx_clock = self.clock.approx
            self._load(info)
        elif info.get("position") is not None and self.clock.approx is False:
            self.approx_clock = False

    def _load(self, info):
        title, artist = info.get("title", ""), info.get("artist", "")
        key = ll.norm_key(title, artist)
        if not self.enabled:
            self._set_state("idle")
            return
        rec = self.cache.get(key)
        if rec is not None:
            self._apply(key, rec)
            return
        self._set_state("mencari")
        self.pending = key
        dur = info.get("duration") or self.clock.duration

        def work():
            r = self.fetch(title, artist, dur)
            self.post(lambda: self.result(key, r))
        self.spawn(work)

    def result(self, key, rec):
        """Hasil pencarian (boleh dari thread lain; pemanggil di Qt mengantar ke thread GUI)."""
        if key != ll.norm_key((self.info or {}).get("title"), (self.info or {}).get("artist")):
            return                                   # lagu sudah berganti
        if rec is None:
            self._set_state("galat")
            return
        self.cache.put(key, rec)
        self._apply(key, rec)

    def _apply(self, key, rec):
        if rec.get("instrumental"):
            self.sched.set_lines([])
            self._set_state("instrumental")
            return
        self.source = rec.get("source") or ""
        lines, approx = ll.lines_from(rec, self.clock.duration)
        self.sched.set_lines(lines)
        if not lines:
            self._set_state("kosong")
        else:
            self._set_state("perkiraan" if (approx or self.clock.approx) else "sinkron")

    def reload(self):
        """Muat ulang lirik lagu yang sedang diputar (mis. setelah lirik manual dipasang/dihapus); posisi putar tidak diubah."""
        if self.info and self.info.get("title") and self.enabled:
            self.sched.set_lines([])
            self._load(self.info)

    def current_key(self):
        i = self.info or {}
        return ll.norm_key(i.get("title"), i.get("artist")) if i.get("title") else None

    def refresh(self, now):
        """Dipanggil saat pengaturan berubah (mis. diaktifkan lagi di tengah lagu)."""
        if self.info and self.info.get("title") and self.enabled and self.state in ("idle", "galat"):
            self._load(self.info)

    # ----- penjadwalan
    def tick(self, now):
        if not self.enabled or not self.info or not self.clock.playing or not self.sched.lines:
            return []
        pos = self.clock.at(now) + self.offset
        cues = self.sched.poll(pos)
        for idx, text, dur in cues:
            self.emit(text, dur, idx)
        return cues

    def status_text(self):
        t = (self.info or {}).get("title")
        if not t:
            return "Belum ada lagu terdeteksi."
        base = {"idle": "Menunggu.", "mencari": "Mencari lirik...", "sinkron": "Lirik ditemukan (tersinkron ✔).",
                "perkiraan": "Lirik ditemukan, waktunya perkiraan (pasang dukungan posisi lagu di Pengaturan → Lirik).",
                "kosong": "Lirik tidak ditemukan.", "instrumental": "Lagu instrumental 🎶",
                "galat": "Tidak bisa menghubungi layanan lirik (cek internet)."}[self.state]
        info = self.info or {}
        out = f"“{t}” — {base}"
        if self.source and self.state in ("sinkron", "perkiraan"):
            out += f"\nSumber: {self.source}"
        out += f"\nTerbaca: judul “{info.get('title', '')}”, artis “{info.get('artist', '')}” · posisi " + ("akurat" if not self.clock.approx else "perkiraan")
        if self.sched.lines:
            import time
            pos = self.clock.at(time.monotonic()) + self.offset
            out += f" · {len(self.sched.lines)} baris · sekarang di detik {pos:.0f} (baris {max(0, self.sched.idx) + 1})"
        if self.state in ("kosong", "galat") and ll.TRACE:
            out += "\nPercobaan: " + " | ".join(ll.TRACE[-5:])
        return out
