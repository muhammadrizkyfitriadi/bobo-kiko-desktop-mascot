"""Logika jendela pengaturan (murni Python, tanpa Qt) agar bisa diuji. Jendela Qt hanya memanggil metode di sini."""
import accessories
import autostart
import float_mode
import mood_logic as ml


class SettingsController:
    def __init__(self, ctx):
        self.ctx = ctx
        self.mascots = ctx.get("mascots") or []
        self.mgr = ctx.get("mgr")
        self.life = ctx.get("life")
        self.chaos = ctx.get("chaos")
        self.client = ctx.get("client")
        self.settings = ctx.get("settings")
        self.base = ctx.get("base", "")
        self.autostart = ctx.get("autostart", autostart)
        self.ui = ctx.get("ui")                     # UiControl (tema tampilan)
        self.lyrics = ctx.get("lyrics")             # LyricsService (punya .control)

    # ----- Umum
    def autostart_on(self):
        return self.autostart.is_enabled()

    def set_autostart(self, on):
        ok = self.autostart.enable() if on else self.autostart.disable()
        return ok, ("Maskot akan jalan otomatis saat Windows menyala." if on else "Jalan otomatis dimatikan.") if ok else \
            "Gagal mengubah pengaturan startup (hanya bekerja di Windows)."

    def pref(self, key):
        return bool(self.settings.get(key)) if self.settings else True

    def set_pref(self, key, on):
        return bool(self.settings and self.settings.set(key, bool(on)))

    def float_on(self):
        return float_mode.is_on(self.settings)

    def set_float(self, on):
        return float_mode.set_on(self.settings, self.mascots, on)

    def temper_level(self):
        return min(3, max(1, int(self.settings.get("temper_level")))) if self.settings else 2

    def set_temper_level(self, n):
        return bool(self.settings and self.settings.set("temper_level", min(3, max(1, int(n)))))

    # ----- Maskot
    def mascot_rows(self):
        hour = self.life.hour() if self.life else None
        rows = []
        for m in self.mascots:
            mood = getattr(m, "mood", None)
            rows.append({"name": m.cfg["name"], "visible": m.isVisible(),
                         "status": mood.status_text(m.cfg["name"], hour) if mood else "",
                         "worn": list(mood.worn) if mood else []})
        return rows

    def _find(self, name):
        for m in self.mascots:
            if m.cfg["name"] == name:
                return m
        return None

    def set_visible(self, name, on):
        m = self._find(name)
        if m is None:
            return False
        m.setVisible(bool(on))
        if not on:
            try:
                m.bubble.hide()
            except Exception:
                pass
        return True

    def toggle_item(self, name, item, on):
        m = self._find(name)
        if m is None or self.life is None:
            return ""
        return self.life.dress(m, item, bool(on))

    def reset_mood(self, name):
        m = self._find(name)
        mood = getattr(m, "mood", None) if m else None
        if mood is None:
            return False
        mood.happy = ml.BASELINE
        mood.bond = 0.0
        mood.anger = 0.0
        mood.worn = []
        mood.dirty = True
        try:
            m.refresh_look()
        except Exception:
            pass
        return True

    # ----- Chat
    def has_key(self):
        return bool(self.client and self.client.has_key())

    def choose_key(self):
        fn = self.ctx.get("ask_key")
        return bool(fn and fn(self.client))

    # ----- Mode mengacau
    def chaos_available(self):
        return self.chaos is not None

    def chaos_enabled(self):
        return bool(self.chaos and self.chaos.enabled)

    def set_chaos_enabled(self, on):
        """Mengembalikan (status_akhir, pesan). Bila izin ditolak, status tetap mati."""
        if self.chaos is None:
            return False, "Mode mengacau tidak tersedia."
        msg = self.chaos.set_enabled(bool(on))
        return self.chaos.enabled, msg

    def chaos_modes(self):
        import desk_rules as dr
        return [(k, dr.MODE_LABEL[k], bool(self.chaos.state["modes"].get(k))) for k in dr.MODES] if self.chaos else []

    def set_chaos_mode(self, mode, on):
        if self.chaos:
            self.chaos.set_mode(mode, bool(on))

    def chaos_intervals(self):
        s = self.chaos.state if self.chaos else {"interval_min": 40, "interval_max": 110}
        return int(s["interval_min"]), int(s["interval_max"])

    def set_chaos_interval(self, lo, hi):
        if self.chaos:
            self.chaos.set_intervals(lo, hi)

    def stop_chaos(self):
        if self.chaos:
            self.chaos.stop("dihentikan dari pengaturan")

    # ----- Pengamat layar & ingatan
    def watch_available(self):
        return self.ctx.get("watcher") is not None and self.ctx.get("memory") is not None

    def watch_enabled(self):
        return bool(self.pref("watch_enabled") and self.pref("watch_consent"))

    def watch_consented(self):
        return bool(self.settings and self.settings.get("watch_consent"))

    def consent_text(self):
        import memory_logic as mlg
        return mlg.WATCH_CONSENT.format(names=" & ".join(m.cfg["name"] for m in self.mascots) or "maskot")

    def set_watch_enabled(self, on, consent=False):
        """on=True butuh consent (sudah disetujui di dialog) atau persetujuan lama. -> (status_akhir, pesan)"""
        if not self.settings or not self.watch_available():
            return False, "Pengamat layar tidak tersedia."
        if not on:
            self.settings.set("watch_enabled", False)
            return False, "Pengamat layar dimatikan."
        if not self.has_key():
            return False, "Isi API key dulu di tab Chat."
        if not (consent or self.watch_consented()):
            return False, "Perlu persetujuan."
        self.settings.set("watch_consent", True)
        self.settings.set("watch_enabled", True)
        self.ctx["watcher"].reschedule(0.5)
        return True, "Pengamat layar AKTIF. Lirikan pertama sebentar lagi. 👀"

    def watch_minutes(self):
        return int(self.settings.get("watch_minutes")) if self.settings else 15

    def watch_cap(self):
        return int(self.settings.get("watch_daily_cap")) if self.settings else 24

    def set_watch_numbers(self, minutes, cap):
        if self.settings:
            self.settings.set("watch_minutes", max(3, int(minutes)))
            self.settings.set("watch_daily_cap", max(1, int(cap)))
            w = self.ctx.get("watcher")
            if w:
                w.reschedule(0.5)

    def watch_now(self):
        w = self.ctx.get("watcher")
        if not w or not self.has_key():
            return "Isi API key dulu di tab Chat."
        if not self.watch_consented():
            return "Setujui pengamat layar dulu."
        m = w.free_mascot() or (self.mascots[0] if self.mascots else None)
        return w.look(m, forced=True) if m else "Tidak ada maskot."

    def memory_rows(self):
        mem = self.ctx.get("memory")
        return mem.rows() if mem else []

    def forget_index(self, index):
        mem = self.ctx.get("memory")
        return bool(mem and mem.remove(index))

    def forget_all(self):
        mem = self.ctx.get("memory")
        if mem:
            mem.clear()

    # ----- Widget
    def widget_rows(self):
        if self.mgr is None:
            return []
        return [(k, label, self.mgr.is_open(k)) for k, label in self.mgr.entries()]

    def toggle_widget(self, key, on):
        if self.mgr is None:
            return
        if bool(on) != self.mgr.is_open(key):
            self.mgr.toggle(key)

    def widgets_all(self, what):
        if self.mgr is None:
            return
        {"collapse": self.mgr.collapse_all, "expand": self.mgr.expand_all, "close": self.mgr.close_all}[what]()
