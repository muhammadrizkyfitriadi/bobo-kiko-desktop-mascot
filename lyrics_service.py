"""Layanan lirik (Qt): memantau lagu yang diputar, mengambil lirik, dan menampilkannya sebagai lirik melayang."""
import os
import threading
import time

from PySide6.QtCore import QObject, QPoint, QTimer, Signal

import asr_logic
import asr_worker
import lyrics_control
import lyrics_engine
import lyrics_fx as fx
import lyrics_logic as ll
import lyrics_manual as lm
import media_control
import yt_source
import theme


class LyricsService(QObject):
    media_info = Signal(object)
    post_ui = Signal(object)

    def __init__(self, base, settings, mascots, mgr=None):
        super().__init__()
        self.settings, self.mascots, self.mgr = settings, mascots, mgr
        self.base = base
        self.auto_cache = ll.LyricsCache(os.path.join(base, "lyrics_cache"))
        self.manual = ll.LyricsCache(os.path.join(base, "manual_lyrics"))
        self.cache = lm.LayeredCache(self.manual, self.auto_cache)
        self.engine = lyrics_engine.LyricsEngine(self.cache, self._emit, fetch=self._fetch, post=self.post_ui.emit)
        self.control = lyrics_control.LyricsControl(settings, apply=self.apply, status=self.status_text,
                                                    test=self.test_line, clear_cache=self.cache.clear,
                                                    install=self.install_winsdk, asr_install=self.install_asr,
                                                    asr_status=self.asr_status_text, yt_install=self.install_yt, manual=self)
        self.overlay = None
        self.engine.on_track = self._on_track
        self.engine.on_state = lambda _s: self._asr_gate()
        self.asr = None                    # dibuat saat pertama dibutuhkan (impor ringan; paket berat baru dimuat saat jalan)
        self.asr_msg = ""
        self.yt_installing = False
        self.yt_install_msg = ""
        self.yt_install_until = 0.0
        self.asr_installing = False
        self.asr_install_msg = ""
        self.asr_install_until = 0.0
        self._an = 0
        self._polling = False
        self._n = 0
        self.install_msg = ""
        self.install_until = 0.0
        self.last_error = ""
        self.last_line = ""
        self.installing = False
        self.media_info.connect(self._on_media)
        self.post_ui.connect(lambda fn: fn())
        self.poll_timer = QTimer(self)
        self.poll_timer.timeout.connect(self._poll)
        self.tick_timer = QTimer(self)
        self.tick_timer.timeout.connect(lambda: self.engine.tick(time.monotonic()))
        self.apply()

    # ----- pengaturan -> mesin
    def apply(self):
        c = self.control
        on = c.enabled()
        was = self.engine.enabled
        self.engine.enabled = on
        self.engine.set_offset(c.offset())
        if self.overlay is not None:
            self.overlay.size_pt = c.size()
            self.overlay.look = c.look()
        if on:
            if not self.poll_timer.isActive():
                self.poll_timer.start(2000)
                self.tick_timer.start(200)
                QTimer.singleShot(300, self._poll)
            if not was:
                self.engine.refresh(time.monotonic())
        else:
            self.poll_timer.stop()
            self.tick_timer.stop()
            if self.overlay is not None:
                self.overlay.clear()
            self.engine.state = "idle"
        self._asr_gate()

    # ----- memantau media (thread latar agar UI tidak macet)
    def _poll(self):
        if self._polling:
            return
        self._polling = True
        threading.Thread(target=self._work, daemon=True).start()

    def _work(self):
        try:
            info = media_control.now_playing()
        except Exception:
            info = None
        self._polling = False
        self.media_info.emit(info)

    def _on_media(self, info):
        self.engine.feed(info, time.monotonic())
        self._asr_gate()

    # ----- tampilan
    def _ensure_overlay(self):
        if self.overlay is None:
            from lyrics_overlay import LyricsOverlay
            self.overlay = LyricsOverlay()
            self.overlay.size_pt = self.control.size()
            self.overlay.look = self.control.look()
        return self.overlay

    def _rects(self):
        out, accents = [], []
        for m in self.mascots:
            try:
                if m.isVisible():
                    out.append((m.x(), m.y(), m.width(), m.height()))
                    accents.append(m.cfg.get("accent") or theme.DEFAULT_ACCENT)
            except Exception:
                pass
        return out, accents

    def _widget_rect(self):
        if self.mgr is None:
            return None
        for key in ("music", "media"):
            w = self.mgr.widgets.get(key)
            try:
                if w is not None and w.isVisible():
                    g = w.geometry()
                    return (g.x(), g.y(), g.width(), g.height())
            except Exception:
                pass
        return None

    def _emit(self, text, dur, idx, forced_style=None):
        try:
            ov = self._ensure_overlay()
            rects, accents = self._rects()
            near = QPoint(int(rects[0][0] + rects[0][2] / 2), int(rects[0][1] + rects[0][3] / 2)) if rects else None
            ov.fit_screen(near)
            g = ov.geometry()
            style = fx.effective_style(forced_style or self.control.style(), len(rects))
            ox, oy, side, vdir, align = fx.layout(style, idx, rects, self._widget_rect(), (g.x(), g.y(), g.width(), g.height()),
                                                  self.control.pos(), self.control.margin())
            if style == "mulut":
                color = accents[idx % len(accents)]
            else:
                color = (accents or [theme.DEFAULT_ACCENT])[idx % max(1, len(accents))] if accents else theme.DEFAULT_ACCENT
            ov.add(text, style, dur, (ox, oy), color, idx=idx, side=side, vdir=vdir, align=align, margin=self.control.margin())
            self.last_line = f"{text} ({style})"
        except Exception as e:
            self.last_error = f"{type(e).__name__}: {e}"
            import crashlog
            crashlog.log_current("Lirik")

    def _on_track(self):
        self.last_line = ""
        if self.asr is not None:
            self.asr.new_track()
        if self.overlay is not None:
            self.overlay.clear()

    # ----- pencarian lirik: LRCLIB dulu, lalu subtitle YouTube (jalan di thread latar)
    def _fetch(self, title, artist, duration):
        rec = ll.fetch(title, artist, duration)
        if rec is not None and (rec.get("found") or rec.get("instrumental")):
            return rec
        if not self.control.yt_enabled():
            return rec
        if yt_source.missing_packages_core():
            ll.TRACE.append("YT: paket youtube-transcript-api belum terpasang (Pengaturan → Lirik → Pasang paket subtitle YouTube)")
            return rec
        yt, definitive = yt_source.lookup(title, artist, duration)
        if yt is not None:
            return yt
        return rec if definitive else None

    # ----- lirik manual (untuk lagu yang sedang diputar)
    def manual_current(self):
        key = self.engine.current_key()
        return key, (self.manual.get(key) if key else None)

    def manual_set(self, text):
        key = self.engine.current_key()
        if not key:
            return "Belum ada lagu yang terdeteksi — putar lagunya dulu, lalu coba lagi."
        rec = lm.make_record(text, self.engine.clock.duration or 0)
        if rec is None:
            return "Liriknya kosong atau terlalu pendek."
        self.manual.put(key, rec)
        self.engine.reload()
        return "Dipasang. " + lm.describe(rec)

    def manual_remove(self):
        key = self.engine.current_key()
        if not key:
            return "Belum ada lagu yang terdeteksi."
        if self.manual.get(key) is None:
            return "Lagu ini memang belum punya lirik manual."
        try:
            os.remove(self.manual._path(key))
        except Exception:
            pass
        self.engine.reload()
        return "Lirik manual lagu ini dihapus; pencarian otomatis dipakai lagi."

    def manual_count(self):
        try:
            return len([n for n in os.listdir(self.manual.folder) if n.endswith(".json")])
        except Exception:
            return 0

    def install_yt(self):
        miss = yt_source.missing_packages()
        if not miss:
            return "Paket subtitle YouTube sudah terpasang ✔"
        if self.yt_installing:
            return "Pemasangan sedang berjalan..."
        self.yt_installing = True
        self.yt_install_msg = "Memasang " + ", ".join(miss) + "..."

        def work():
            import importlib
            import pkg_installer
            try:
                ok, msg = pkg_installer.install(miss)
                if ok:
                    msg = "Terpasang: " + ", ".join(miss) + ". Putar ulang lagunya agar subtitle dicari."
            except Exception as e:
                ok, msg = False, str(e)
            importlib.invalidate_caches()
            self.yt_install_msg = ("✔ " if ok else "✖ ") + msg
            self.yt_installing = False
            self.yt_install_until = time.monotonic() + 30
        threading.Thread(target=work, daemon=True).start()
        return self.yt_install_msg

    # ----- pengenalan suara lokal
    def _ensure_asr(self):
        if self.asr is None:
            cap, tr = asr_worker.make_real(self.base)
            self.asr = asr_worker.AsrWorker(cap, tr, lambda text, dur, delay: self.post_ui.emit(lambda: self._asr_line(text, dur, delay)))
        return self.asr

    def _asr_gate(self):
        """Menyalakan/mematikan pengenalan suara sesuai aturan (aman dipanggil berkali-kali; tidak pernah melempar)."""
        try:
            c = self.control
            info = self.engine.info or {}
            want = self.engine.enabled and asr_logic.should_run(
                c.asr_enabled(), c.asr_consented(), bool(self.engine.clock.playing), self.engine.state,
                c.asr_always(), bool(info.get("title")))
            if want:
                miss = asr_worker.missing_packages()
                if miss:
                    self.asr_msg = "Paket belum terpasang: " + ", ".join(miss) + " — klik 'Pasang paket pengenalan suara'."
                    if self.asr is not None:
                        self.asr.stop()
                    return
                self.asr_msg = ""
                w = self._ensure_asr()
                w.lang, w.model = c.asr_lang(), c.asr_model()
                if not w.running():
                    w.start()
            elif self.asr is not None and self.asr.running():
                self.asr.stop()
        except Exception as e:
            self.asr_msg = f"galat: {type(e).__name__}: {e}"

    def _asr_line(self, text, dur, delay):
        if self.asr is None or not self.asr.running() or not self.engine.enabled:
            return
        self._an += 1
        n = self._an
        QTimer.singleShot(max(0, int(delay * 1000)), lambda: self._emit(text, dur, n) if self.asr is not None and self.asr.running() else None)

    def asr_status_text(self):
        c = self.control
        if not c.asr_enabled():
            return "Pengenalan suara: mati."
        parts = ["Pengenalan suara: aktif (" + c.asr_model() + ", bahasa " + asr_logic.LANGS[c.asr_lang()] + ", " +
                 ("selalu" if c.asr_always() else "hanya bila lirik online tidak ada") + ")"]
        if self.asr_msg:
            parts.append(self.asr_msg)
        elif self.asr is not None and self.asr.running():
            parts.append(f"{self.asr.status} · {self.asr.lines_made} baris dikenali")
        else:
            parts.append("menunggu (lagu belum diputar atau lirik online sudah ada)")
        return "\n".join(parts)

    def install_asr(self):
        """Pasang soundcard + faster-whisper di latar belakang."""
        miss = asr_worker.missing_packages()
        if not miss:
            return "Paket pengenalan suara sudah terpasang ✔"
        if self.asr_installing:
            return "Pemasangan sedang berjalan..."
        self.asr_installing = True
        self.asr_install_msg = "Memasang " + ", ".join(miss) + " (bisa beberapa menit)..."

        def work():
            import importlib
            import pkg_installer
            try:
                ok, msg = pkg_installer.install(miss)
                if ok:
                    msg = "Terpasang: " + ", ".join(miss) + ". Model suara diunduh otomatis saat pertama dipakai."
            except Exception as e:
                ok, msg = False, str(e)
            importlib.invalidate_caches()
            self.asr_install_msg = ("✔ " if ok else "✖ ") + msg
            self.asr_installing = False
            self.asr_install_until = time.monotonic() + 30
            self.post_ui.emit(self._asr_gate)
        threading.Thread(target=work, daemon=True).start()
        return self.asr_install_msg

    def status_text(self):
        t = self.engine.status_text()
        _k, _rec = self.manual_current()
        if _rec:
            t += "\n" + lm.describe(_rec)
        if self.control.asr_enabled():
            t += "\n" + self.asr_status_text()
        if self.last_line:
            t += "\nBaris terakhir dikirim ke layar: " + self.last_line
        if self.last_error:
            t += "\n⚠ Galat tampilan: " + self.last_error
        return t

    def test_line(self):
        """Pratinjau sesuai gaya terpilih (dari tombol 'Uji tampilan' atau perintah chat)."""
        self._n += 1
        self._emit(["♪ La la la~ ♪", "Halo! Ini contoh lirik 🎤", "Bobo & Kiko bernyanyi~"][self._n % 3], 3.5, self._n)

    def install_winsdk(self):
        """Pasang dukungan SMTC Windows (posisi lagu akurat) di latar belakang. Utama: paket winrt-* (ada wheel untuk Python baru); cadangan: winsdk."""
        if media_control.smtc_available():
            return "Dukungan posisi lagu sudah terpasang ✔"
        if self.installing:
            return "Pemasangan sedang berjalan..."
        self.installing = True
        self.install_msg = "Memasang dukungan posisi lagu (bisa beberapa menit)..."

        def work():
            import importlib
            import pkg_installer
            try:
                ok, msg = pkg_installer.install(pkg_installer.SMTC_PACKAGES)
                if not ok:
                    ok2, msg2 = pkg_installer.install(["winsdk"])
                    if ok2:
                        ok, msg = ok2, msg2
                    else:
                        msg = msg + " | cadangan winsdk juga gagal (Python-mu mungkin terlalu baru)."
            except Exception as e:
                ok, msg = False, str(e)
            importlib.invalidate_caches()
            self.install_msg = ("✔ " if ok else "✖ ") + msg
            self.installing = False
            self.install_until = time.monotonic() + 20
            self.post_ui.emit(lambda: self.engine.feed(self.engine.info, time.monotonic()))
        threading.Thread(target=work, daemon=True).start()
        return self.install_msg
