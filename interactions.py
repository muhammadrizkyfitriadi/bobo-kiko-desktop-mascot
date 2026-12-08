"""Interaksi antar-mascot (murni Python, tidak bergantung pada Qt).

Satu objek Interaction menggerakkan DUA mascot (a = pemrakarsa, b = teman) lewat dict `social` milik tiap mascot:
    {"pose": nama_pose, "target": (x, y) | None, "speed": px/detik, "face": mascot_lain | None}
Mascot sendiri hanya menjalankan perintah itu pada state "social" (lihat Mascot.social_step).

Jenis interaksi:
    greet  - a menghampiri b, keduanya melambai dan saling menyapa (kadang lanjut menari bareng)
    dance  - menari berdua
    sit    - duduk berdua
    wake   - a membangunkan b yang sedang tidur
    join   - a ikut makan bersama b yang sedang makan
    chase  - a mengejar b; berakhir tertangkap atau sama-sama kelelahan
"""
import random

# (durasi detik, pose a, pose b) per langkah, setelah a tiba di samping b
STEPS = {
    "greet": [(2.8, "wave", "wave")],
    "dance": [(4.8, "dance", "dance")],
    "sit": [(6.0, "sit", "sit")],
    "wake": [(1.8, "wave", "sleep"), (2.6, "idle", "yawn")],
    "join": [(4.8, "eat", "eat")],
}

_CALM = ("idle", "sit", "look", "yawn")
PARTNER_STATES = {
    "greet": _CALM, "dance": _CALM, "sit": _CALM, "chase": _CALM,
    "wake": ("sleep",), "join": ("eat",),
}
KINDS = tuple(PARTNER_STATES)


def feasible(kind, a, b, forced=False):
    """Bolehkah a melakukan `kind` terhadap b sekarang?"""
    if a is b or a.inter is not None or b.inter is not None:
        return False
    if not (a.on_ground() and b.on_ground()):
        return False
    if b.state not in PARTNER_STATES[kind]:
        return False
    if not forced and (b.chatting or a.chatting):
        return False
    return True


def _say(m, key, other, ms=2600):
    lines = (m.cfg.get("social_lines") or {}).get(key)
    if lines:
        m.say(random.choice(lines).replace("{friend}", other.cfg["name"]), ms)


class Interaction:
    APPROACH_TIMEOUT = 45.0
    CHASE_TIMEOUT = 9.0

    def __init__(self, kind, a, b):
        self.kind, self.a, self.b = kind, a, b
        self.t = 0.0
        self.phase = "chase" if kind == "chase" else "approach"
        self.step = 0
        self.step_t = 0.0
        self.spoke = set()
        self.done = False
        self.chained = False
        a.begin_social(self)
        b.begin_social(self)
        if kind == "chase":
            _say(a, "chase", b)
            _say(b, "flee", a)
        self._poses_for_approach()

    # ----- utilitas
    def _gap(self):
        return 0.85 * (self.a.width() + self.b.width()) / 2 + 8

    def _both(self, pose_a, pose_b):
        self.a.social.update(pose=pose_a, target=None, speed=0.0, face=self.b)
        self.b.social.update(pose=pose_b, target=None, speed=0.0, face=self.a)

    def _speak_once(self, tag, m, key, other, delay=0.0):
        if tag not in self.spoke and self.step_t >= delay:
            self.spoke.add(tag)
            _say(m, key, other)

    def _poses_for_approach(self):
        if self.kind == "chase":
            return
        pose_b = {"wake": "sleep", "join": "eat"}.get(self.kind, "idle")
        self.b.social.update(pose=pose_b, target=None, speed=0.0, face=self.a)

    # ----- loop (dipanggil oleh tick pemrakarsa)
    def update(self, dt):
        if self.done:
            return
        if self.a.inter is not self or self.b.inter is not self:   # salah satu sudah keluar
            self.done = True
            return
        self.t += dt
        if self.kind == "chase":
            self._update_chase(dt)
        elif self.phase == "approach":
            self._approach()
        else:
            self._steps(dt)

    def _approach(self):
        a, b = self.a, self.b
        ar = a.area()
        gap = self._gap()
        side = -1 if a.x < b.x else 1
        tx = b.x + side * gap
        if tx < ar.left() or tx > ar.right() - a.width() + 1:    # b di tepi layar: ambil sisi lain
            side = -side
            tx = b.x + side * gap
        tx = max(ar.left(), min(tx, ar.right() - a.width() + 1))
        a.social.update(pose="walk", target=(tx, a.ground()), speed=a.cfg["walk_speed"] * 1.8, face=None)
        if abs(a.x - tx) < 3:
            self.phase = "steps"
            self.step = 0
            self.step_t = 0.0
            self.spoke.clear()
        elif self.t > self.APPROACH_TIMEOUT:
            self.finish()

    def _steps(self, dt):
        steps = STEPS[self.kind]
        dur, pa, pb = steps[self.step]
        self._both(pa, pb)
        self._speak_once(("a", self.kind, self.step), self.a, self.kind, self.b) if self.step == 0 else None
        if self.kind == "wake":
            self._speak_once(("b", "wake", self.step), self.b, "wake_reply", self.a) if self.step == 1 else None
        else:
            self._speak_once(("b", self.kind), self.b, self.kind + "_reply", self.a, delay=1.2)
        self.step_t += dt
        if self.step_t >= dur:
            self.step += 1
            self.step_t = 0.0
            if self.step >= len(steps):
                if self.kind == "greet" and not self.chained and random.random() < 0.35:
                    self.kind, self.step, self.chained = "dance", 0, True   # lanjut menari bareng
                    self.spoke.clear()
                else:
                    self.finish()

    def _update_chase(self, dt):
        a, b = self.a, self.b
        ar = a.area()
        if self.phase == "chase":
            a.social.update(pose="run", target=(b.x, a.ground()), speed=a.cfg["run_speed"], face=None)
            fx = ar.right() - b.width() + 1 if b.x >= a.x else ar.left()
            if abs(b.x - fx) < 3:
                b.social.update(pose="look", target=None, speed=0.0, face=a)      # terpojok
            else:
                b.social.update(pose="run", target=(fx, b.ground()), speed=b.cfg["run_speed"] * 0.9, face=None)
            if abs(a.x - b.x) < 0.75 * a.width():
                self.phase, self.step_t = "caught", 0.0
                self.spoke.clear()
            elif self.t > self.CHASE_TIMEOUT:
                self.phase, self.step_t = "tired", 0.0
                self.spoke.clear()
        elif self.phase == "caught":
            self._both("click", "pout")
            self._speak_once("a", a, "caught", b)
            self._speak_once("b", b, "caught_reply", a, delay=0.9)
            self.step_t += dt
            if self.step_t > 2.6:
                self.finish()
        else:  # tired
            self._both("sit", "sit")
            self._speak_once("a", a, "tired", b)
            self._speak_once("b", b, "tired_reply", a, delay=1.2)
            self.step_t += dt
            if self.step_t > 3.0:
                self.finish()

    # ----- akhir
    def _release(self, m):
        m.inter = None
        m.social = {"pose": "idle", "target": None, "speed": 0.0, "face": None}
        m.friend_cd = float(m.cfg.get("friend_cooldown", 40))

    def finish(self):
        """Selesai normal: keduanya kembali ke aktivitas biasa."""
        if self.done:
            return
        self.done = True
        for m in (self.a, self.b):
            self._release(m)
            m.set_state(m.idle_state())

    def abort(self, by):
        """Dipanggil Mascot.set_state saat `by` keluar paksa (diseret, diberi perintah, dsb.)."""
        if self.done:
            return
        self.done = True
        self._release(by)
        other = self.b if by is self.a else self.a
        self._release(other)
        other.set_state(other.idle_state())
