"""Pengendali mode asisten (murni Python): dipakai jendela Pengaturan DAN perintah chat agar selalu sama."""
import assistant_logic as al


class AssistantControl:
    def __init__(self, settings):
        self.settings = settings

    def _get(self, k, d=False):
        return self.settings.get(k) if self.settings else d

    def enabled(self):
        return bool(self._get("assistant_enabled")) and bool(self._get("assistant_consent"))

    def consented(self):
        return bool(self._get("assistant_consent"))

    def confirm_open(self):
        v = self._get("assistant_confirm_open", True)
        return True if v is None else bool(v)

    def set_enabled(self, on, consent=False):
        """-> (berhasil, pesan)"""
        if not self.settings:
            return False, "Pengaturan tidak tersedia."
        if not on:
            self.settings.set("assistant_enabled", False)
            return True, "Mode asisten dimatikan."
        if not (consent or self.consented()):
            return False, "Perlu persetujuan."
        self.settings.set("assistant_consent", True)
        self.settings.set("assistant_enabled", True)
        return True, ("Mode asisten AKTIF 🧑‍💼 — coba: \"rangkum layarku\", \"buatkan email ...\", \"catat beli susu\", "
                      "\"tanya berkas\", \"buka youtube\", \"salin\".")

    def set_confirm_open(self, on):
        if not self.settings:
            return "Pengaturan tidak tersedia."
        self.settings.set("assistant_confirm_open", bool(on))
        return "Maskot akan " + ("bertanya dulu" if on else "langsung membuka (tanpa bertanya)") + " sebelum membuka aplikasi/situs."

    def status(self):
        return ("Mode asisten: " + ("AKTIF" if self.enabled() else "mati") + " · konfirmasi sebelum membuka aplikasi/situs: "
                + ("ya" if self.confirm_open() else "tidak"))
