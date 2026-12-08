"""Sambungan ke Windows untuk mode 'mengacau desktop': daftar jendela, SendInput, dan pencari folder di Explorer.
Semua pemanggilan dibungkus agar galat tidak pernah menjatuhkan aplikasi. Aturan keamanan ada di desk_rules.py."""
import sys
import time

IS_WIN = sys.platform.startswith("win")

if IS_WIN:
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsIconic.argtypes = [wintypes.HWND]
    user32.IsZoomed.argtypes = [wintypes.HWND]
    user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetAsyncKeyState.argtypes = [ctypes.c_int]

    ULONG_PTR = ctypes.c_size_t

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                    ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]

    class _U(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", wintypes.DWORD), ("u", _U)]


def _text(fn, hwnd, size=512):
    buf = ctypes.create_unicode_buffer(size)
    fn(hwnd, buf, size)
    return buf.value


def exe_of(hwnd):
    try:
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        h = kernel32.OpenProcess(0x1000, False, pid.value)       # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return ""
        try:
            buf = ctypes.create_unicode_buffer(1024)
            n = wintypes.DWORD(1024)
            if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)):
                return buf.value
            return ""
        finally:
            kernel32.CloseHandle(h)
    except Exception:
        return ""


def rect_of(hwnd):
    r = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    return (r.left, r.top, r.right, r.bottom)


def describe(hwnd):
    """{hwnd, exe, title, cls, rect, minimized} atau None."""
    if not IS_WIN or not hwnd:
        return None
    try:
        return {"hwnd": int(hwnd), "exe": exe_of(hwnd), "title": _text(user32.GetWindowTextW, hwnd),
                "cls": _text(user32.GetClassNameW, hwnd, 256), "rect": rect_of(hwnd),
                "minimized": bool(user32.IsIconic(hwnd)), "zoomed": bool(user32.IsZoomed(hwnd))}
    except Exception:
        return None


def foreground_hwnd():
    return int(user32.GetForegroundWindow() or 0) if IS_WIN else 0


def windows_topdown():
    """Jendela tingkat atas yang terlihat, dari paling atas (z-order)."""
    out = []
    if not IS_WIN:
        return out
    CB = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(hwnd, _lp):
        try:
            if user32.IsWindowVisible(hwnd):
                d = describe(hwnd)
                if d and d["title"]:
                    out.append(d)
        except Exception:
            pass
        return True

    user32.EnumWindows(CB(cb), 0)
    return out


def bring_to_front(hwnd):
    if not IS_WIN:
        return False
    try:
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, 9)                 # SW_RESTORE
        user32.SetForegroundWindow(hwnd)
        time.sleep(0.15)
        return foreground_hwnd() == int(hwnd)
    except Exception:
        return False


class Backend:
    """Pengirim masukan nyata. Hanya dipakai oleh Executor setelah lolos Guard."""

    def move(self, x, y):
        user32.SetCursorPos(int(x), int(y))

    def down(self):
        user32.mouse_event(0x0002, 0, 0, 0, 0)       # MOUSEEVENTF_LEFTDOWN

    def up(self):
        user32.mouse_event(0x0004, 0, 0, 0, 0)       # MOUSEEVENTF_LEFTUP

    def dblclick(self):
        for _ in range(2):
            self.down()
            self.up()
            time.sleep(0.05)

    def char(self, ch):
        code = ord(ch)
        down, up = INPUT(), INPUT()
        for inp, flags in ((down, 0x0004), (up, 0x0004 | 0x0002)):     # KEYEVENTF_UNICODE (+ KEYUP)
            inp.type = 1
            inp.u.ki = KEYBDINPUT(0, code, flags, 0, 0)
        arr = (INPUT * 2)(down, up)
        user32.SendInput(2, arr, ctypes.sizeof(INPUT))

    def wheel(self, delta):
        """Putar roda mouse (delta ±120 per takik); negatif = turun. Tanpa tombol pengubah."""
        user32.mouse_event(0x0800, 0, 0, ctypes.c_ulong(int(delta) & 0xFFFFFFFF), 0)      # MOUSEEVENTF_WHEEL

    def begin_window(self, hwnd):
        l, t, r, b = rect_of(hwnd)
        self._win = (hwnd, l, t)

    def winpos(self, dx, dy):
        """Geser jendela sejauh (dx, dy) dari posisi awal yang dicatat begin_window; (0,0) = kembali ke posisi awal."""
        hwnd, l, t = self._win
        user32.SetWindowPos(hwnd, None, int(l + dx), int(t + dy), 0, 0, 0x0001 | 0x0004 | 0x0010)   # NOSIZE|NOZORDER|NOACTIVATE

    def cursor(self):
        p = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(p))
        return (p.x, p.y)

    def esc_pressed(self):
        return bool(user32.GetAsyncKeyState(0x1B) & 0x8000)

    def user_holding_mouse(self):
        return bool(user32.GetAsyncKeyState(0x01) & 0x8000)

    def foreground(self):
        return foreground_hwnd()


def explorer_items(hwnd, limit=400):
    """[(nama, item_type, (l,t,r,b))] item daftar di jendela Explorer (butuh paket `uiautomation`). [] bila tak bisa."""
    try:
        import uiautomation as auto
    except Exception:
        return []
    out = []
    try:
        with auto.UIAutomationInitializerInThread():
            win = auto.ControlFromHandle(hwnd)
            for c, _depth in auto.WalkControl(win, maxDepth=18):
                if c.ControlTypeName != "ListItemControl":
                    continue
                try:
                    itype = getattr(c, "ItemType", None)
                    if itype is None:
                        itype = c.GetPropertyValue(auto.PropertyId.ItemTypeProperty)
                except Exception:
                    itype = ""
                r = c.BoundingRectangle
                out.append((c.Name or "", str(itype or ""), (r.left, r.top, r.right, r.bottom)))
                if len(out) >= limit:
                    break
    except Exception:
        return []
    return out
