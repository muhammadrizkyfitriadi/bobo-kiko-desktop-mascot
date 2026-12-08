"""Pemasang paket opsional fitur kamera (pip di dalam .venv aplikasi). Logika murni; runner bisa diganti saat tes."""
import importlib.util
import os
import subprocess
import sys

PACKAGES = {"cv2": "opencv-python", "mediapipe": "mediapipe", "pyvirtualcam": "pyvirtualcam", "PIL": "pillow"}
SMTC_PACKAGES = ["winrt-runtime", "winrt-Windows.Foundation", "winrt-Windows.Foundation.Collections",
                 "winrt-Windows.Storage.Streams", "winrt-Windows.Media.Control"]
OPTIONAL = {"pygrabber": "pygrabber"}          # hanya untuk menampilkan nama kamera; kegagalannya tidak menghalangi apa pun


def missing():
    """Daftar nama paket pip yang belum terpasang."""
    out = []
    for mod, pkg in PACKAGES.items():
        try:
            ok = importlib.util.find_spec(mod) is not None
        except Exception:
            ok = False
        if not ok:
            out.append(pkg)
    return out


def missing_optional():
    out = []
    for mod, pkg in OPTIONAL.items():
        try:
            ok = importlib.util.find_spec(mod) is not None
        except Exception:
            ok = False
        if not ok:
            out.append(pkg)
    return out


def python_exe():
    exe = sys.executable
    base = os.path.basename(exe).lower()
    if base == "pythonw.exe":
        cand = os.path.join(os.path.dirname(exe), "python.exe")
        if os.path.exists(cand):
            return cand
    return exe


def _run(cmd):
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=900, creationflags=flags)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def _install_optional(opt, runner):
    try:
        code, _ = runner([python_exe(), "-m", "pip", "install", "--disable-pip-version-check", *opt])
    except Exception:
        code = 1
    return (code == 0), ("Nama kamera aktif (" + ", ".join(opt) + ")." if code == 0 else "Nama kamera tidak tersedia (opsional, boleh diabaikan).")


def install(packages=None, runner=_run):
    """-> (ok, ringkasan). Pemasangan memerlukan internet dan bisa lama (puluhan MB)."""
    pk = packages if packages is not None else missing()
    opt = missing_optional() if packages is None else []
    if not pk and not opt:
        return True, "Semua paket kamera sudah terpasang."
    if not pk:
        ok2, msg2 = _install_optional(opt, runner)
        return True, "Paket utama lengkap. " + msg2
    cmd = [python_exe(), "-m", "pip", "install", "--disable-pip-version-check", *pk]
    try:
        code, out = runner(cmd)
    except Exception as e:
        return False, f"Gagal menjalankan pip: {e}"
    if code == 0:
        extra = (" " + _install_optional(opt, runner)[1]) if opt else ""
        return True, "Terpasang: " + ", ".join(pk) + "." + extra + " Tutup & buka lagi aplikasi bila kamera belum terdeteksi."
    tail = " ".join(out.strip().splitlines()[-3:])
    return False, f"pip gagal (kode {code}): {tail[:300]}"
