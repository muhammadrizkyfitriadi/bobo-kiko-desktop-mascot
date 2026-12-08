"""Aturan keamanan & perencana untuk mode 'mengacau desktop' (murni Python, tanpa Qt/Windows).

ATURAN KERAS (tidak bisa dimatikan lewat pengaturan):
  - Hanya jenis aksi berikut, masing-masing hanya di aplikasi yang diizinkan:
      type    : mengetik teks pendek (hanya karakter tercetak) di editor teks (Notepad, WordPad, Word, OneNote).
      folder  : klik dua kali pada FOLDER (bukan file) di jendela File Explorer.
      draw    : menggambar coretan dengan mouse di dalam kanvas (Paint, Whiteboard, Krita).
      scroll  : memutar roda mouse turun lalu NAIK dengan jumlah sama (posisi halaman kembali seperti semula).
      cursor  : menggerakkan kursor membentuk pola, TANPA klik apa pun.
      shake   : menggoyang jendela maksimal 24 px lalu mengembalikannya ke posisi semula (tanpa mouse/keyboard).
      overlay : coretan transparan milik maskot di atas layar; tidak menyentuh aplikasi apa pun.
  - TIDAK ADA tombol Delete/Backspace/Enter/Esc/Tab, TIDAK ADA tombol kombinasi (Ctrl/Alt/Shift/Win), TIDAK ADA klik kanan.
  - Tidak beraksi di terminal, pengelola kata sandi, pengaturan sistem, pengelola tugas, dll. (BLOCK_EXE).
  - Tidak pernah mengklik di bilah judul / tombol tutup-kecilkan-besarkan: area gerak dibatasi ke dalam badan jendela.
  - Tidak beraksi di jendela berjudul dialog/konfirmasi/hapus/simpan/instal/kata sandi/terminal dsb.
  - Dibatalkan seketika bila: Esc ditekan, mouse digeser oleh pengguna, fokus jendela berpindah.
Semua langkah melewati Guard.check() sebelum dikirim ke backend.
"""
import math
import random
import re

MODES = ("type", "folder", "draw", "scroll", "cursor", "shake", "overlay")
WINDOW_MODES = ("type", "folder", "draw", "scroll", "cursor", "shake")     # butuh jendela sasaran
MODE_LABEL = {"type": "Mengetik", "folder": "Membuka folder", "draw": "Menggambar", "scroll": "Menggulir halaman",
              "cursor": "Menari dengan kursor", "shake": "Menggoyang jendela", "overlay": "Mencoret layar"}
MODE_WEIGHT = {"type": 3, "folder": 3, "draw": 3, "scroll": 2, "cursor": 1, "shake": 1}

# None = aplikasi apa pun (kecuali yang diblokir)
ALLOWED_EXE = {
    "type": ("notepad.exe", "wordpad.exe", "write.exe", "notepad++.exe", "winword.exe", "onenote.exe", "stikynot.exe"),
    "folder": ("explorer.exe",),
    "draw": ("mspaint.exe", "paintstudio.view.exe", "whiteboard.exe", "krita.exe"),
    "scroll": ("explorer.exe", "notepad.exe", "wordpad.exe", "write.exe", "winword.exe", "onenote.exe", "acrord32.exe",
               "acrobat.exe", "sumatrapdf.exe", "foxitpdfreader.exe", "chrome.exe", "msedge.exe", "firefox.exe",
               "brave.exe", "opera.exe", "vivaldi.exe"),
    "cursor": None,
    "shake": None,
}
EXPLORER_CLASS = "CabinetWClass"

# Aplikasi yang TIDAK PERNAH disentuh (terminal, sandi, sistem, aplikasi ini sendiri)
BLOCK_EXE = {
    "cmd.exe", "powershell.exe", "pwsh.exe", "windowsterminal.exe", "wt.exe", "conhost.exe", "regedit.exe", "taskmgr.exe",
    "mmc.exe", "systemsettings.exe", "control.exe", "python.exe", "pythonw.exe", "py.exe", "consent.exe", "lockapp.exe",
    "logonui.exe", "credentialuibroker.exe", "keepass.exe", "keepassxc.exe", "1password.exe", "bitwarden.exe",
    "lastpass.exe", "dashlane.exe", "msiexec.exe", "setup.exe", "winlogon.exe", "securityhealthsystray.exe",
    "windowsdefender.exe", "mpcmdrun.exe", "sdclt.exe", "diskmgmt.msc", "services.msc",
}
# Jendela cangkang Windows (desktop, taskbar, dsb.) tidak pernah dipakai untuk mode "any app"
SHELL_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd", "NotifyIconOverflowWindow",
                 "TrayNotifyWnd", "Windows.UI.Core.CoreWindow", "SysShadow", "#32768", "#32770"}

DANGER_TITLE = re.compile(
    r"hapus|delete|remove|konfirmasi|confirm|peringatan|warning|timpa|replace|overwrite|simpan sebagai|save as|"
    r"instal|install|setup|uac|izin|permission|kata sandi|password|login|sign in|masuk|bayar|payment|bank|"
    r"terminal|powershell|command prompt|cmd\.exe|registry|regedit|task manager|pengelola tugas|properties|properti",
    re.IGNORECASE)
RECYCLE = re.compile(r"recycle|tempat sampah", re.IGNORECASE)

# tombol yang TIDAK PERNAH boleh dikirim
FORBIDDEN_CHARS = set("\r\n\t\b\x1b\x7f")
MAX_TYPE_LEN = 80

DEFAULT_TEXTS = [
    "Halo! Ini aku, {name}.",
    "{name} lewat sini~",
    "Hehe, aku ikut nulis ya!",
    "Bambu, bambu, bambu!",
    "Jangan marah ya, aku cuma iseng.",
]


# ------------------------------------------------------------------ klasifikasi jendela
def exe_base(path_or_name):
    return (path_or_name or "").replace("\\", "/").rsplit("/", 1)[-1].strip().lower()


def eligible(exe, title, wclass, enabled=MODES, allowed=None, zoomed=False):
    """Daftar mode (berurutan menurut MODES) yang boleh dilakukan di jendela ini. Kosong = jangan sentuh."""
    allowed = ALLOWED_EXE if allowed is None else allowed
    name = exe_base(exe)
    title = title or ""
    if not name or name in BLOCK_EXE or DANGER_TITLE.search(title) or RECYCLE.search(title) or not title.strip():
        return []
    out = []
    for mode in WINDOW_MODES:
        if mode not in enabled:
            continue
        lst = allowed.get(mode)
        if lst is not None and name not in [exe_base(x) for x in lst]:
            continue
        if mode == "folder" and (wclass != EXPLORER_CLASS or RECYCLE.search(title)):
            continue
        if mode == "scroll" and name == "explorer.exe" and wclass != EXPLORER_CLASS:
            continue
        if lst is None and (wclass in SHELL_CLASSES or name == "explorer.exe" and wclass != EXPLORER_CLASS):
            continue                                     # mode "app apa pun": bukan desktop/taskbar/dialog
        if mode == "shake" and zoomed:
            continue                                     # jendela maksimal tidak digoyang
        out.append(mode)
    return out


def choose_mode(modes, rng=random):
    """Pilih satu mode dari daftar `eligible` secara berbobot (aksi khas aplikasi lebih sering dari iseng umum)."""
    modes = [m for m in modes if m in MODE_WEIGHT]
    if not modes:
        return None
    return rng.choices(modes, weights=[MODE_WEIGHT[m] for m in modes])[0]


def classify(exe, title, wclass, enabled=MODES, allowed=None):
    """Mode utama (pertama) untuk jendela ini, atau None. (Dipakai untuk pengecekan sederhana.)"""
    m = eligible(exe, title, wclass, enabled, allowed)
    return m[0] if m else None


# ------------------------------------------------------------------ teks
def safe_text(text, max_len=MAX_TYPE_LEN):
    """Hanya karakter tercetak di bidang BMP; tanpa baris baru/tab/kontrol."""
    out = []
    for ch in text or "":
        if ch in FORBIDDEN_CHARS or not ch.isprintable() or ord(ch) > 0xFFFF:
            continue
        out.append(ch)
    return "".join(out).strip()[:max_len]


def pick_text(texts, name, rng=random):
    pool = list(texts or DEFAULT_TEXTS)
    return safe_text(rng.choice(pool).replace("{name}", name))


# ------------------------------------------------------------------ gambar
def draw_rect(win_rect, min_w=420, min_h=320):
    """Area kanvas aman di dalam jendela Paint (menghindari pita menu, panel alat, tepi). None bila terlalu kecil."""
    l, t, r, b = win_rect
    w, h = r - l, b - t
    if w < min_w or h < min_h:
        return None
    return (int(l + 0.24 * w), int(t + 0.46 * h), int(r - 0.24 * w), int(b - 0.18 * h))


def _heart(n=60):
    pts = []
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        x = 16 * math.sin(a) ** 3
        y = 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
        pts.append((x / 17.0, -y / 17.0))
    return [pts]


def _star(n=5):
    order = [(i * 2) % n for i in range(n + 1)]
    return [[(math.sin(2 * math.pi * k / n), -math.cos(2 * math.pi * k / n)) for k in order]]


def _spiral(turns=3, n=90):
    return [[(a / (2 * math.pi * turns) * math.cos(a), a / (2 * math.pi * turns) * math.sin(a))
             for a in (2 * math.pi * turns * i / n for i in range(n + 1))]]


def _smile(n=40):
    face = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
    mouth = [(0.55 * math.cos(math.pi * (0.15 + 0.7 * i / 20)), 0.55 * math.sin(math.pi * (0.15 + 0.7 * i / 20)) + 0.05) for i in range(21)]
    eye1 = [(-0.35 + 0.02 * k, -0.3) for k in range(2)]
    eye2 = [(0.35 + 0.02 * k, -0.3) for k in range(2)]
    return [face, mouth, eye1, eye2]


def _zigzag(n=8):
    return [[(-1 + 2 * i / n, 0.5 if i % 2 else -0.5) for i in range(n + 1)]]


def _scribble(rng, n=26):
    x, y, pts = 0.0, 0.0, []
    for _ in range(n):
        x = max(-1, min(1, x + rng.uniform(-0.6, 0.6)))
        y = max(-1, min(1, y + rng.uniform(-0.6, 0.6)))
        pts.append((x, y))
    return [pts]


DOODLES = ("heart", "star", "spiral", "smile", "zigzag", "scribble")


def doodle(kind, rect, rng=random, step=7.0):
    """Coretan `kind` yang diskalakan ke `rect`; daftar goresan, tiap goresan = daftar titik (px), rapat ~step px."""
    l, t, r, b = rect
    cx, cy = (l + r) / 2.0, (t + b) / 2.0
    half = min(r - l, b - t) / 2.0 * 0.9
    base = {"heart": _heart, "star": _star, "spiral": _spiral, "smile": _smile, "zigzag": _zigzag}.get(kind)
    unit = base() if base else _scribble(rng)
    strokes = []
    for st in unit:
        pts = [(cx + u * half, cy + v * half) for u, v in st]
        dense = [pts[0]]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            d = math.hypot(x1 - x0, y1 - y0)
            k = max(1, int(d / step))
            for j in range(1, k + 1):
                dense.append((x0 + (x1 - x0) * j / k, y0 + (y1 - y0) * j / k))
        strokes.append([(int(round(x)), int(round(y))) for x, y in dense])
    return strokes


def body_rect(win_rect, min_w=300, min_h=240):
    """Persegi di dalam badan jendela (jauh dari bilah judul, tombol tutup, dan tepi). None bila jendela terlalu kecil."""
    l, t, r, b = win_rect
    w, h = r - l, b - t
    if w < min_w or h < min_h:
        return None
    return (int(l + 0.12 * w), int(t + 0.30 * h), int(r - 0.12 * w), int(b - 0.12 * h))


MAX_WHEEL = 240          # |delta| per langkah (120 = 1 takik)
MAX_SHAKE = 24           # px


def plan_scroll(win_rect, rng=random):
    body = body_rect(win_rect)
    if body is None:
        return []
    x = rng.randint(body[0], body[2])
    y = rng.randint(body[1], body[3])
    k = rng.randint(2, 4)
    plan = [("move", x, y), ("wait", 20)]
    plan += [s for _ in range(k) for s in (("wheel", -120), ("wait", 8))]      # turun
    plan.append(("wait", 25))
    plan += [s for _ in range(k) for s in (("wheel", 120), ("wait", 8))]       # naik: kembali ke posisi semula
    return plan


def plan_cursor(win_rect, rng=random):
    body = body_rect(win_rect)
    if body is None:
        return []
    strokes = doodle(rng.choice(("heart", "star", "spiral", "smile", "zigzag")), body, rng, step=9.0)
    plan = []
    for st in strokes:
        if len(st) < 2:
            continue
        plan.append(("move",) + st[0])
        plan.append(("wait", 6))
        plan += [("move", x, y) for x, y in st[1:]]
    return plan


def plan_shake(rng=random, rounds=6):
    plan = []
    sign = rng.choice((-1, 1))
    for i in range(rounds):
        amp = rng.randint(10, MAX_SHAKE)
        plan += [("winpos", sign * amp, rng.randint(-6, 6)), ("wait", 2)]
        sign = -sign
    plan.append(("winpos", 0, 0))                                            # kembali persis ke posisi awal
    return plan


def overlay_strokes(area, rng=random):
    """Coretan untuk overlay milik maskot (koordinat layar). area = (l,t,r,b)."""
    l, t, r, b = area
    size = rng.randint(240, 360)
    cx = rng.randint(l + size // 2 + 20, max(l + size // 2 + 21, r - size // 2 - 20))
    cy = rng.randint(t + size // 2 + 60, max(t + size // 2 + 61, b - size // 2 - 40))
    kind = rng.choice(DOODLES)
    return kind, doodle(kind, (cx - size // 2, cy - size // 2, cx + size // 2, cy + size // 2), rng, step=8.0)


# ------------------------------------------------------------------ pemilih folder
def folder_like(item_type):
    t = (item_type or "").lower()
    return "folder" in t or t.startswith("map")


def pick_folder(items, win_rect, rng=random):
    """items: [(nama, item_type, (l,t,r,b))]. Pilih satu FOLDER yang terlihat penuh di badan jendela. None bila tak ada."""
    wl, wt, wr, wb = win_rect
    body_top = wt + 0.22 * (wb - wt)             # lewati bilah judul, alamat, dan pita
    ok = []
    for name, itype, (l, t, r, b) in items:
        if not folder_like(itype):
            continue
        if l < wl + 8 or r > wr - 8 or t < body_top or b > wb - 8 or r - l < 6 or b - t < 6:
            continue
        ok.append((name, (l, t, r, b)))
    return rng.choice(ok) if ok else None


# ------------------------------------------------------------------ rencana
def plan_type(text):
    return [("char", ch) for ch in safe_text(text)]


def plan_draw(strokes):
    plan = []
    for st in strokes:
        if len(st) < 2:
            continue
        plan.append(("move",) + st[0])
        plan.append(("wait", 3))
        plan.append(("down",))
        plan += [("move", x, y) for x, y in st[1:]]
        plan.append(("up",))
        plan.append(("wait", 8))
    return plan


def plan_folder(rect):
    l, t, r, b = rect
    cx, cy = (l + r) // 2, (t + b) // 2
    return [("move", cx, cy), ("wait", 25), ("dblclick",)]


def build_plan(mode, *, text="", win_rect=None, folder_rect=None, rng=random):
    if mode == "type":
        return plan_type(text)
    if mode == "draw":
        rect = draw_rect(win_rect) if win_rect else None
        if rect is None:
            return []
        return plan_draw(doodle(rng.choice(DOODLES), rect, rng))
    if mode == "folder":
        return plan_folder(folder_rect) if folder_rect else []
    if mode == "scroll":
        return plan_scroll(win_rect, rng) if win_rect else []
    if mode == "cursor":
        return plan_cursor(win_rect, rng) if win_rect else []
    if mode == "shake":
        return plan_shake(rng)
    return []


def target_point(mode, plan):
    """Titik layar tempat maskot sebaiknya 'bekerja' (untuk mode mouse: titik gerak pertama)."""
    for s in plan:
        if s[0] == "move":
            return (s[1], s[2])
    return None


def guard_for(mode, win_rect=None, folder_rect=None):
    """Penjaga yang sesuai untuk `mode` (satu tempat agar aturan tidak tercecer)."""
    if mode == "draw":
        return Guard("draw", rect=draw_rect(win_rect))
    if mode == "folder":
        return Guard("folder", item_rect=folder_rect)
    if mode in ("scroll", "cursor"):
        return Guard(mode, rect=body_rect(win_rect))
    return Guard(mode)


# ------------------------------------------------------------------ penjaga langkah
class Guard:
    """Satu-satunya pintu: setiap langkah diperiksa terhadap aturan keras sebelum dieksekusi."""

    def __init__(self, mode, rect=None, item_rect=None):
        self.mode = mode
        self.rect = rect              # persegi gerak mouse yang diizinkan (draw: kanvas, folder: item)
        self.item_rect = item_rect

    def _inside(self, x, y, rect, pad=0):
        if rect is None:
            return False
        l, t, r, b = rect
        return l - pad <= x <= r + pad and t - pad <= y <= b + pad

    def check(self, step, cursor=None):
        """None bila boleh, kalau tidak alasan penolakan."""
        kind = step[0]
        if kind == "wait":
            return None
        if kind == "char":
            if self.mode != "type":
                return "karakter hanya untuk mode mengetik"
            ch = step[1]
            if len(ch) != 1 or ch in FORBIDDEN_CHARS or not ch.isprintable() or ord(ch) > 0xFFFF:
                return "karakter terlarang"
            return None
        if kind == "move":
            if self.mode not in ("draw", "folder", "scroll", "cursor"):
                return "mouse tidak boleh di mode ini"
            area = self.item_rect if self.mode == "folder" else self.rect
            if not self._inside(step[1], step[2], area):
                return "di luar area aman"
            return None
        if kind == "wheel":
            if self.mode != "scroll":
                return "roda mouse hanya untuk mode menggulir"
            if abs(step[1]) > MAX_WHEEL or step[1] == 0:
                return "roda mouse terlalu besar"
            if not (cursor and self._inside(cursor[0], cursor[1], self.rect, pad=2)):
                return "roda mouse di luar badan jendela"
            return None
        if kind == "winpos":
            if self.mode != "shake":
                return "geser jendela hanya untuk mode menggoyang"
            if abs(step[1]) > MAX_SHAKE or abs(step[2]) > MAX_SHAKE:
                return "goyangan terlalu jauh"
            return None
        if kind in ("down", "up"):
            if self.mode != "draw":
                return "tekan mouse hanya di mode menggambar"
            if kind == "down" and not (cursor and self._inside(cursor[0], cursor[1], self.rect, pad=2)):
                return "tekan di luar kanvas"
            return None
        if kind == "dblclick":
            if self.mode != "folder":
                return "klik dua kali hanya untuk folder"
            if not (cursor and self._inside(cursor[0], cursor[1], self.item_rect, pad=2)):
                return "klik di luar item folder"
            return None
        return "jenis langkah tidak dikenal"


# ------------------------------------------------------------------ eksekutor
DRIFT_PX = 14
MAX_STEPS = 3000


class Executor:
    """Menjalankan rencana langkah demi langkah (dipanggil dari timer). Backend (nyata atau palsu) harus punya:
    move(x,y) down() up() dblclick() char(c) cursor()->(x,y) esc_pressed()->bool foreground()->hwnd"""

    def __init__(self, plan, backend, guard, hwnd, steps_per_tick=3):
        self.plan = list(plan)
        self.i = 0
        self.b = backend
        self.guard = guard
        self.hwnd = hwnd
        self.n = steps_per_tick
        self.wait = 0
        self.pressed = False
        self.expect = None
        self.status = "running"
        self.reason = ""
        self.executed = 0
        self.shaking = False
        if guard.mode == "shake" and hasattr(backend, "begin_window"):
            try:
                backend.begin_window(hwnd)
                self.shaking = True
            except Exception:
                self.status, self.reason = "aborted", "tak bisa membaca posisi jendela"

    def _restore_window(self):
        if self.shaking:
            self.shaking = False
            try:
                self.b.winpos(0, 0)
            except Exception:
                pass

    def _abort(self, reason):
        if self.pressed:
            try:
                self.b.up()
            except Exception:
                pass
            self.pressed = False
        self._restore_window()
        self.status, self.reason = "aborted", reason
        return self.status

    def _finish(self):
        if self.pressed:
            self.b.up()
            self.pressed = False
        self._restore_window()
        self.status = "done"
        return self.status

    def tick(self):
        if self.status != "running":
            return self.status
        try:
            if self.b.esc_pressed():
                return self._abort("Esc ditekan")
            if self.b.foreground() != self.hwnd:
                return self._abort("fokus jendela berpindah")
            cur = self.b.cursor()
            if self.expect is not None and cur is not None and math.hypot(cur[0] - self.expect[0], cur[1] - self.expect[1]) > DRIFT_PX:
                return self._abort("mouse digeser pengguna")
            if self.wait > 0:
                self.wait -= 1
                return self.status
            budget = self.n
            while budget > 0 and self.i < len(self.plan):
                step = self.plan[self.i]
                if self.executed >= MAX_STEPS:
                    return self._abort("terlalu banyak langkah")
                why = self.guard.check(step, cur if cur is not None else self.expect)
                if why:
                    return self._abort("ditolak penjaga: " + why)
                kind = step[0]
                if kind == "wait":
                    self.wait = int(step[1])
                elif kind == "move":
                    self.b.move(step[1], step[2])
                    self.expect = (step[1], step[2])
                    cur = self.expect
                elif kind == "down":
                    self.b.down()
                    self.pressed = True
                elif kind == "up":
                    if self.pressed:
                        self.b.up()
                        self.pressed = False
                elif kind == "dblclick":
                    self.b.dblclick()
                elif kind == "char":
                    self.b.char(step[1])
                elif kind == "wheel":
                    self.b.wheel(step[1])
                elif kind == "winpos":
                    self.b.winpos(step[1], step[2])
                self.i += 1
                self.executed += 1
                budget -= 1
                if kind in ("char", "dblclick", "wait", "wheel", "winpos"):
                    break                                  # satu karakter / klik per tick: terlihat natural; wait = jeda
            if self.i >= len(self.plan) and self.wait <= 0:
                return self._finish()
        except Exception as e:
            return self._abort(f"galat: {type(e).__name__}")
        return self.status

    def cancel(self, reason="dibatalkan"):
        if self.status == "running":
            self._abort(reason)
