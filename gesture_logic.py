"""Pengenalan gestur tangan dari 21 titik landmark MediaPipe + penstabil (murni Python, tanpa cv2/mediapipe).

Landmark: 0 pergelangan; jempol 1-4; telunjuk 5-8; tengah 9-12; manis 13-16; kelingking 17-20.
Koordinat ternormalisasi (x ke kanan, y ke bawah). Klasifikasi memakai jarak sehingga tahan terhadap rotasi tangan.
"""
import math

GESTURES = ["telunjuk", "jempol", "damai", "telapak", "ok", "rock", "kepal"]
LABEL = {"telunjuk": "Telunjuk ☝", "jempol": "Jempol 👍", "damai": "Damai ✌", "telapak": "Telapak terbuka ✋",
         "ok": "OK 👌", "rock": "Rock 🤘", "kepal": "Kepalan ✊"}

_FINGERS = {"index": (5, 6, 8), "middle": (9, 10, 12), "ring": (13, 14, 16), "pinky": (17, 18, 20)}


def _d(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def scale_of(lm):
    return max(1e-6, _d(lm[0], lm[9]))


def finger_extended(lm, name):
    mcp, pip, tip = _FINGERS[name]
    return _d(lm[tip], lm[0]) > _d(lm[pip], lm[0]) * 1.12


def finger_open(lm, name):
    """Versi lebih longgar untuk telapak terbuka: tahan tangan yang miring/menghadap kamera (jari terlihat memendek)."""
    mcp, pip, tip = _FINGERS[name]
    return _d(lm[tip], lm[0]) > _d(lm[pip], lm[0]) * 1.0 and _d(lm[tip], lm[mcp]) > scale_of(lm) * 0.55


def thumb_extended(lm):
    return _d(lm[4], lm[17]) > _d(lm[3], lm[17]) * 1.06 and _d(lm[4], lm[5]) > scale_of(lm) * 0.55


def classify(lm):
    """lm: 21 titik (x, y). Mengembalikan nama gestur atau None."""
    if not lm or len(lm) < 21:
        return None
    s = scale_of(lm)
    ext = {n: finger_extended(lm, n) for n in _FINGERS}
    th = thumb_extended(lm)
    n_ext = sum(ext.values())
    if _d(lm[4], lm[8]) < 0.35 * s and ext["middle"] and ext["ring"] and ext["pinky"]:
        return "ok"
    if n_ext == 4 or all(finger_open(lm, n) for n in _FINGERS):      # 4 jari terbuka = telapak (jempol bebas)
        return "telapak"
    if ext["index"] and ext["pinky"] and not ext["middle"] and not ext["ring"]:
        return "rock"
    if ext["index"] and ext["middle"] and not ext["ring"] and not ext["pinky"]:
        return "damai"
    if ext["index"] and not ext["middle"] and not ext["ring"] and not ext["pinky"] and lm[8][1] < lm[5][1] - 0.4 * s:
        return "telunjuk"
    if th and n_ext == 0 and lm[4][1] < lm[5][1] - 0.35 * s and lm[4][1] < lm[0][1] - 0.5 * s:
        return "jempol"
    if n_ext == 0 and not th:
        return "kepal"
    return None


def describe(lm):
    """Teks bantu untuk pratinjau: apa yang 'dilihat' pengenal pada tangan ini."""
    ext = [n for n in _FINGERS if finger_extended(lm, n)]
    return f"jari {len(ext)}/4{' +jempol' if thumb_extended(lm) else ''}"


def hand_info(lm):
    """-> ((px, py) pusat telapak, (x0, y0, x1, y1) kotak tangan), semua ternormalisasi."""
    palm = [lm[i] for i in (0, 5, 9, 13, 17)]
    px = sum(p[0] for p in palm) / 5.0
    py = sum(p[1] for p in palm) / 5.0
    xs = [p[0] for p in lm]
    ys = [p[1] for p in lm]
    return (px, py), (min(xs), min(ys), max(xs), max(ys))


class Event:
    __slots__ = ("gesture", "pos", "box", "slot")

    def __init__(self, gesture, pos, box, slot):
        self.gesture, self.pos, self.box, self.slot = gesture, pos, box, slot

    def __repr__(self):
        return f"Event({self.gesture}, slot={self.slot})"


_UNSET = object()


class _Slot:
    def __init__(self):
        self.cur = None            # gestur yang sudah dianggap stabil
        self.cur_since = 0.0
        self.cand = _UNSET         # kandidat berbeda yang sedang diamati
        self.cand_since = 0.0
        self.fired = False
        self.lost = None
        self.hist = []             # (waktu, cocok?) selama jendela penahanan
        self.pos = None
        self.box = None


class GestureTracker:
    """Memicu SATU kali per gestur setelah ditahan `hold` detik. Pemicu ulang butuh: gestur dilepas/berganti
    (`release` detik) DAN jeda `cooldown` detik per gestur, sehingga menggaruk hidung / kedipan deteksi tidak memunculkan stiker."""

    def __init__(self, hold=0.45, cooldown=2.5, release=0.25, enabled=None):
        self.hold, self.cooldown, self.release = hold, cooldown, release
        self.enabled = set(GESTURES) if enabled is None else set(enabled)
        self.slots = {}
        self.last_fire = {}

    def reset(self):
        self.slots.clear()

    def update(self, now, hands):
        """hands: daftar (gestur | None, pos, box) untuk tiap tangan terdeteksi. Mengembalikan daftar Event."""
        order = sorted(range(len(hands)), key=lambda i: hands[i][1][0])        # slot stabil menurut posisi x
        seen = set()
        out = []
        for slot_id, i in enumerate(order):
            g, pos, box = hands[i]
            if g not in self.enabled:
                g = None
            st = self.slots.setdefault(slot_id, _Slot())
            seen.add(slot_id)
            st.lost = None
            st.pos, st.box = pos, box
            if g == st.cur:
                st.cand = _UNSET
            elif st.cur is None:                      # belum ada gestur stabil: langsung dipakai, penahanan mulai dihitung
                st.cur, st.cur_since, st.fired, st.cand = g, now, False, _UNSET
                st.hist = []
            elif g != st.cand:                        # kandidat baru: harus bertahan `release` detik agar tidak kedip
                st.cand, st.cand_since = g, now
            elif now - st.cand_since >= self.release:
                st.cur, st.cur_since, st.fired, st.cand = g, now, False, _UNSET
                st.hist = []
            st.hist.append((now, g == st.cur))
            while st.hist and now - st.hist[0][0] > self.hold:
                st.hist.pop(0)
            stable = len(st.hist) >= 3 and sum(1 for _, m in st.hist if not m) <= 0.25 * len(st.hist)
            if st.cur is not None and not st.fired and now - st.cur_since >= self.hold and stable:
                if now - self.last_fire.get(st.cur, -1e9) >= self.cooldown:
                    st.fired = True
                    self.last_fire[st.cur] = now
                    out.append(Event(st.cur, pos, box, slot_id))
        for sid, st in self.slots.items():
            if sid in seen:
                continue
            st.pos = st.box = None
            if st.lost is None:
                st.lost = now
            elif now - st.lost >= self.release:       # tangan hilang cukup lama: lepas gestur
                st.cur, st.cand, st.fired = None, _UNSET, False
        return out

    def hand_pos(self, slot):
        st = self.slots.get(slot)
        return (st.pos, st.box) if st and st.pos is not None else (None, None)
