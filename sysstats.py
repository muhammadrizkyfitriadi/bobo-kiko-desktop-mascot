"""Statistik sistem tanpa paket tambahan: ctypes di Windows, /proc di Linux (untuk uji). Murni Python."""
import ctypes
import os
import shutil
import sys


def parse_proc_stat(text):
    """Baris 'cpu ...' dari /proc/stat -> (idle, total)."""
    for line in text.splitlines():
        if line.startswith("cpu "):
            v = [int(x) for x in line.split()[1:]]
            idle = v[3] + (v[4] if len(v) > 4 else 0)
            return idle, sum(v[:8])
    raise ValueError("cpu tidak ditemukan")


def parse_meminfo(text):
    """/proc/meminfo -> (persen_terpakai, terpakai_gb, total_gb)."""
    d = {}
    for line in text.splitlines():
        k, _, rest = line.partition(":")
        if rest.strip():
            d[k] = int(rest.split()[0])
    total, avail = d["MemTotal"], d.get("MemAvailable", d.get("MemFree", 0))
    used = total - avail
    return used * 100.0 / total, used / 1048576.0, total / 1048576.0


class SysStats:
    def __init__(self):
        self._prev = None
        self.win = sys.platform.startswith("win")

    # ----- CPU
    def _cpu_times(self):
        if self.win:
            class FT(ctypes.Structure):
                _fields_ = [("lo", ctypes.c_uint32), ("hi", ctypes.c_uint32)]
            idle, kern, user = FT(), FT(), FT()
            if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kern), ctypes.byref(user)):
                raise OSError("GetSystemTimes gagal")
            val = lambda f: (f.hi << 32) | f.lo
            return val(idle), val(kern) + val(user)      # kernel sudah termasuk idle
        with open("/proc/stat", "r") as f:
            return parse_proc_stat(f.read())

    def cpu_percent(self):
        """Persen CPU sejak panggilan sebelumnya; None pada panggilan pertama / bila gagal."""
        try:
            idle, total = self._cpu_times()
        except Exception:
            return None
        prev, self._prev = self._prev, (idle, total)
        if prev is None or total <= prev[1]:
            return None
        return max(0.0, min(100.0, (1 - (idle - prev[0]) / (total - prev[1])) * 100.0))

    # ----- RAM
    def memory(self):
        """(persen, terpakai_gb, total_gb) atau None."""
        try:
            if self.win:
                class MS(ctypes.Structure):
                    _fields_ = [("dwLength", ctypes.c_uint32), ("dwMemoryLoad", ctypes.c_uint32),
                                ("ullTotalPhys", ctypes.c_uint64), ("ullAvailPhys", ctypes.c_uint64),
                                ("ullTotalPageFile", ctypes.c_uint64), ("ullAvailPageFile", ctypes.c_uint64),
                                ("ullTotalVirtual", ctypes.c_uint64), ("ullAvailVirtual", ctypes.c_uint64),
                                ("ullAvailExtendedVirtual", ctypes.c_uint64)]
                ms = MS()
                ms.dwLength = ctypes.sizeof(MS)
                if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms)):
                    return None
                total, avail = ms.ullTotalPhys, ms.ullAvailPhys
                return (total - avail) * 100.0 / total, (total - avail) / 2 ** 30, total / 2 ** 30
            with open("/proc/meminfo", "r") as f:
                return parse_meminfo(f.read())
        except Exception:
            return None

    # ----- baterai
    def battery(self):
        """(persen, sedang_mengisi) atau None bila tidak ada baterai (PC desktop)."""
        try:
            if self.win:
                class SPS(ctypes.Structure):
                    _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                                ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                                ("BatteryLifeTime", ctypes.c_uint32), ("BatteryFullLifeTime", ctypes.c_uint32)]
                st = SPS()
                if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(st)):
                    return None
                if st.BatteryFlag & 128 or st.BatteryLifePercent == 255:   # tidak ada baterai / tidak diketahui
                    return None
                return int(st.BatteryLifePercent), bool(st.ACLineStatus == 1 or st.BatteryFlag & 8)
            base = "/sys/class/power_supply"
            for n in sorted(os.listdir(base)):
                if n.startswith("BAT"):
                    with open(os.path.join(base, n, "capacity")) as f:
                        pct = int(f.read().strip())
                    with open(os.path.join(base, n, "status")) as f:
                        return pct, f.read().strip().lower() in ("charging", "full")
        except Exception:
            pass
        return None

    # ----- disk
    def disk(self, path=None):
        """(persen_terpakai, bebas_gb) untuk drive sistem."""
        try:
            path = path or (os.environ.get("SystemDrive", "C:") + "\\" if self.win else "/")
            u = shutil.disk_usage(path)
            return u.used * 100.0 / u.total, u.free / 2 ** 30
        except Exception:
            return None
