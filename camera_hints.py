"""Teks bantuan untuk galat kamera virtual & penamaan kamera (murni Python)."""

OBS_STEPS = ("Coba: (1) di OBS klik Start lalu Stop Virtual Camera satu kali, (2) tutup OBS sepenuhnya (klik kanan ikonnya di tray > Exit), "
             "(3) tekan 'Coba lagi kamera virtual'. Bila masih gagal, pasang ulang OBS dengan installer resmi (bukan versi portable).")


def vcam_error_hint(err):
    """Mengubah galat mentah pyvirtualcam menjadi penjelasan yang benar & langkah perbaikan."""
    t = str(err or "")
    low = t.lower()
    obs_part = low.split("'unitycapture'")[0]
    if "could not be started" in obs_part:
        return ("Kamera virtual OBS DITEMUKAN tetapi gagal dinyalakan. Penyebab umum: OBS sedang terbuka / 'Start Virtual Camera' sedang aktif, "
                "atau kamera virtualnya belum terdaftar di Windows. " + OBS_STEPS)
    if "no camera registered" in low or "did you install" in low or "no backend" in low or "backend" in low and "not" in low:
        return ("Kamera virtual tidak ditemukan: OBS Studio belum terpasang atau kamera virtualnya belum terdaftar. "
                "Pasang OBS Studio, lalu klik Start/Stop Virtual Camera sekali di OBS, tutup OBS, dan tekan 'Coba lagi kamera virtual'.")
    return "Kamera virtual gagal dibuat: " + t[:160] + " " + OBS_STEPS


def is_virtual_name(name):
    n = str(name or "").lower()
    return any(k in n for k in ("virtual", "obs", "unity video capture", "snap camera", "manycam", "xsplit", "droidcam virtual"))


def label(index, name):
    if not name:
        return f"Kamera {index}"
    return f"{index} · {name}" + ("  (kamera virtual — jangan dipilih sebagai sumber)" if is_virtual_name(name) else "")
