"""Pintasan keyboard global (Windows) untuk mematikan efek kamera seketika. Parser murni; pendengar memakai ctypes."""
import sys
import threading

MOD = {"alt": 0x1, "ctrl": 0x2, "control": 0x2, "shift": 0x4, "win": 0x8}


def parse_hotkey(text):
    """'Ctrl+Alt+K' -> (modifier, vk) atau None bila tidak valid. Wajib ada minimal satu modifier + satu tombol A-Z/0-9/F1-F12."""
    mods, key = 0, None
    for part in str(text or "").replace(" ", "").split("+"):
        p = part.lower()
        if not p:
            return None
        if p in MOD:
            mods |= MOD[p]
        elif key is None and len(p) == 1 and (p.isalpha() or p.isdigit()):
            key = ord(p.upper())
        elif key is None and p.startswith("f") and p[1:].isdigit() and 1 <= int(p[1:]) <= 12:
            key = 0x6F + int(p[1:])
        else:
            return None
    return (mods, key) if mods and key else None


class GlobalHotkey:
    """Panggil start(callback) -> bool. callback dipanggil dari thread lain (gunakan Signal Qt di dalamnya)."""

    def __init__(self):
        self.tid = None
        self.thread = None

    def start(self, text, callback):
        parsed = parse_hotkey(text)
        if parsed is None or not sys.platform.startswith("win"):
            return False
        self.stop()
        ready = threading.Event()
        result = {}

        def loop():
            import ctypes
            from ctypes import wintypes
            u = ctypes.windll.user32
            k = ctypes.windll.kernel32
            self.tid = k.GetCurrentThreadId()
            result["ok"] = bool(u.RegisterHotKey(None, 0xB0B0, parsed[0] | 0x4000, parsed[1]))   # 0x4000 = tanpa pengulangan
            ready.set()
            if not result["ok"]:
                return
            msg = wintypes.MSG()
            while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == 0x0312:        # WM_HOTKEY
                    try:
                        callback()
                    except Exception:
                        pass
            u.UnregisterHotKey(None, 0xB0B0)

        self.thread = threading.Thread(target=loop, daemon=True)
        self.thread.start()
        ready.wait(2.0)
        return bool(result.get("ok"))

    def stop(self):
        if self.tid and sys.platform.startswith("win"):
            try:
                import ctypes
                ctypes.windll.user32.PostThreadMessageW(self.tid, 0x0012, 0, 0)      # WM_QUIT
            except Exception:
                pass
        self.tid = None
        self.thread = None
