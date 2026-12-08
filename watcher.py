"""Pengamat layar: sesekali melirik layar (hanya bila diizinkan), berkomentar, dan mencatat apa yang dikerjakan pengguna.
Semua keputusan ada di memory_logic (murni); file ini hanya merangkai Qt + jaringan."""
import datetime
import random
import threading
import time

from PySide6.QtCore import QObject, QTimer, Signal

import memory_logic as ml
import screen_capture

CALM = ("idle", "hover", "sit", "look")


class Watcher(QObject):
    result = Signal(str, str, bool)          # nama maskot, balasan mentah, galat?

    def __init__(self, mascots, settings, memory, client, idle_fn=None, fg_fn=None):
        super().__init__()
        self.mascots = mascots
        self.settings = settings
        self.memory = memory
        self.client = client
        self.idle_fn = idle_fn
        self.fg_fn = fg_fn
        self.extra_hide = None          # callable -> daftar widget tambahan yang disembunyikan saat foto (mis. jendela Pengaturan)
        self.working = False
        self.errors = 0
        self.next_at = time.time() + self.interval() * random.uniform(0.6, 1.0)
        self.last_reason = ""
        self.result.connect(self.on_result)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(5000)

    # ----- pengaturan
    def interval(self):
        return max(3, int(self.settings.get("watch_minutes"))) * 60.0

    def enabled(self):
        return bool(self.settings.get("watch_enabled") and self.settings.get("watch_consent"))

    def reschedule(self, factor=1.0):
        self.next_at = time.time() + self.interval() * factor * random.uniform(0.7, 1.3)

    # ----- pemilihan maskot
    def free_mascot(self):
        life = getattr(self.mascots[0], "life", None) if self.mascots else None
        if life is not None and life.game:
            return None
        ch = getattr(self.mascots[0], "chaos", None) if self.mascots else None
        if ch is not None and ch.busy():
            return None
        if any(m.chatting for m in self.mascots):
            return None
        free = [m for m in self.mascots if m.state in CALM and m.isVisible()]
        return random.choice(free) if free else None

    # ----- siklus
    def tick(self):
        if self.working or not self.enabled():
            return
        idle = self.idle_fn() if self.idle_fn else None
        m = self.free_mascot()
        ok, why = ml.should_look(time.time(), self.next_at, True, True, self.client.has_key(), idle, m is None,
                                 self.memory.today_count(), int(self.settings.get("watch_daily_cap")))
        self.last_reason = why
        if ok:
            self.look(m)

    def look(self, m, forced=False):
        """Ambil satu tangkapan layar. forced=True (tombol 'lihat sekarang') melewati jadwal & batas harian."""
        if self.working:
            return "Sedang melirik..."
        fg = self.fg_fn() if self.fg_fn else None
        allowed, why = ml.screen_allowed(fg)
        if not allowed:
            self.next_at = time.time() + 60
            return f"Dilewati ({why})."
        self.working = True
        self.memory.days = int(self.settings.get("memory_days"))
        m.say("👀", 1200)

        def done(b64):
            if not b64:
                self.working = False
                return
            self.memory.count_look()
            messages = self.build_messages(m, b64)
            threading.Thread(target=self._worker, args=(m.cfg["name"], messages), daemon=True).start()

        hide = list(m.look_widgets())
        try:
            hide += list(self.extra_hide() or []) if self.extra_hide else []
        except Exception:
            pass
        screen_capture.grab_async(m.screen_obj(), hide, done)
        return "Melirik layar..."

    def build_messages(self, m, b64):
        persona = m.cfg.get("persona") or "Kamu adalah maskot kecil yang ramah dan ceria."
        mood = getattr(m, "mood", None)
        if mood is not None:
            persona += "\n\n" + mood.persona_note(datetime.datetime.now().hour)
        system = persona + "\n\nBalas dalam bahasa Indonesia.\n\n" + ml.WATCH_RULES
        block = self.memory.prompt_block(False)
        if block:
            system += "\n\n" + block
        user = [{"type": "text", "text": "[Lirikan spontan ke layar pengguna]"},
                {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b64}}]
        return [{"role": "system", "content": system}, {"role": "user", "content": user}]

    def _worker(self, name, messages):
        try:
            self.client.reload()
            self.result.emit(name, self.client.chat(messages), False)
        except Exception as e:
            self.result.emit(name, str(e), True)

    def on_result(self, name, text, err):
        self.working = False
        if err:
            self.errors += 1
            self.reschedule(2.0 if self.errors < 3 else 6.0)      # galat berulang: jangan terus mencoba
            return
        self.errors = 0
        self.reschedule()
        com, note = ml.parse_reply(text)
        m = next((x for x in self.mascots if x.cfg["name"] == name), None)
        if note:
            self.memory.days = int(self.settings.get("memory_days"))
            self.memory.add(note, name)
        if com and m is not None and m.state in CALM + ("react",) and not m.chatting:
            m.say(com, min(9000, 3500 + 45 * len(com)))
            getattr(m, "mood_event", lambda n: None)("chat")
