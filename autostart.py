"""Jalankan maskot otomatis saat Windows menyala (murni Python; registri bisa disuntikkan agar bisa diuji).
Memakai kunci HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run (hanya untuk pengguna ini, tanpa hak admin)."""
import os
import sys

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "DesktopMascotPanda"
IS_WIN = sys.platform.startswith("win")


def launch_command(executable=None, script=None, frozen=None):
    """Baris perintah untuk memulai aplikasi tanpa jendela konsol."""
    executable = executable or sys.executable
    frozen = getattr(sys, "frozen", False) if frozen is None else frozen
    if frozen:
        return f'"{executable}"'
    exe = executable
    base = os.path.basename(exe).lower()
    if base == "python.exe":
        cand = os.path.join(os.path.dirname(exe), "pythonw.exe")
        if os.path.exists(cand):
            exe = cand
    script = script or os.path.abspath(os.path.join(os.path.dirname(__file__), "main.py"))
    return f'"{exe}" "{script}"'


def _reg(reg):
    if reg is not None:
        return reg
    if not IS_WIN:
        return None
    import winreg
    return winreg


def is_enabled(reg=None):
    reg = _reg(reg)
    if reg is None:
        return False
    try:
        with reg.OpenKey(reg.HKEY_CURRENT_USER, RUN_KEY, 0, reg.KEY_READ) as k:
            val, _ = reg.QueryValueEx(k, VALUE_NAME)
            return bool(val)
    except Exception:
        return False


def enable(command=None, reg=None):
    """True bila berhasil menulis. Hanya menulis nilai milik aplikasi ini."""
    reg = _reg(reg)
    if reg is None:
        return False
    try:
        with reg.CreateKeyEx(reg.HKEY_CURRENT_USER, RUN_KEY, 0, reg.KEY_SET_VALUE) as k:
            reg.SetValueEx(k, VALUE_NAME, 0, reg.REG_SZ, command or launch_command())
        return True
    except Exception:
        return False


def disable(reg=None):
    reg = _reg(reg)
    if reg is None:
        return False
    try:
        with reg.OpenKey(reg.HKEY_CURRENT_USER, RUN_KEY, 0, reg.KEY_SET_VALUE) as k:
            reg.DeleteValue(k, VALUE_NAME)
        return True
    except FileNotFoundError:
        return True               # sudah tidak ada
    except Exception:
        return False
