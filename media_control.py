"""Pengendali media sistem Windows (Spotify, YouTube di browser, VLC, dll.).

- Kontrol: mengirim tombol media global (play/pause, berikutnya, sebelumnya, volume, mute) lewat ctypes.
- Info "sedang diputar": pakai SMTC Windows bila paket opsional `winrt-*` (atau `winsdk`) terpasang (akurat, semua pemutar);
  kalau tidak, dibaca dari judul jendela Spotify / tab aktif YouTube / VLC.
Di sistem selain Windows semuanya aman: press() -> False, now_playing() -> None.
"""
import asyncio
import ctypes
import os
import re
import sys

IS_WIN = sys.platform.startswith("win")

VK = {"playpause": 0xB3, "next": 0xB0, "prev": 0xB1, "stop": 0xB2, "mute": 0xAD, "voldown": 0xAE, "volup": 0xAF}
KEYEVENTF_EXTENDEDKEY, KEYEVENTF_KEYUP = 0x1, 0x2

_BROWSER_SUFFIX = re.compile(
    r"\s[-–—]\s(?:Google Chrome|Microsoft.{0,3}Edge|Mozilla Firefox|Brave|Opera|Vivaldi)\b.*$", re.I)
_SPOTIFY_IDLE = {"spotify", "spotify free", "spotify premium", "spotify – web player", "spotify - web player"}
_BROWSERS = {"chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "vivaldi.exe"}


def press(name, times=1):
    """Kirim tombol media. name: playpause/next/prev/stop/mute/voldown/volup. True bila terkirim."""
    vk = VK.get(name)
    if vk is None or not IS_WIN:
        return False
    try:
        user32 = ctypes.windll.user32
        for _ in range(max(1, times)):
            user32.keybd_event(vk, 0, KEYEVENTF_EXTENDEDKEY, 0)
            user32.keybd_event(vk, 0, KEYEVENTF_EXTENDEDKEY | KEYEVENTF_KEYUP, 0)
        return True
    except Exception:
        return False


# ----------------------------------------------------------------------------- penguraian judul jendela (murni)
def maybe_media_title(title):
    t = title.lower()
    return any(k in t for k in ("spotify", " - ", "youtube", "vlc"))


def parse_title(exe, title):
    """(nama_exe, judul_jendela) -> {'app','title','artist','playing'(True/False/None)} atau None."""
    exe = (exe or "").lower()
    title = (title or "").strip()
    if not title:
        return None
    if exe == "spotify.exe":
        if title.lower() in _SPOTIFY_IDLE:
            return {"app": "Spotify", "title": "", "artist": "", "playing": False}
        if " - " in title:
            artist, song = title.split(" - ", 1)
            return {"app": "Spotify", "title": song.strip(), "artist": artist.strip(), "playing": True}
        return None
    if exe in _BROWSERS:
        t = _BROWSER_SUFFIX.sub("", title)
        t = re.sub(r"^\(\d+\)\s*", "", t)            # "(3) " = jumlah notifikasi
        if t.endswith(" - YouTube Music"):
            return {"app": "YouTube Music", "title": t[:-len(" - YouTube Music")].strip(), "artist": "", "playing": None}
        if t.endswith(" - YouTube"):
            return {"app": "YouTube", "title": t[:-len(" - YouTube")].strip(), "artist": "", "playing": None}
        return None
    if exe == "vlc.exe":
        if title.lower() == "vlc media player":
            return {"app": "VLC", "title": "", "artist": "", "playing": False}
        if title.endswith(" - VLC media player"):
            return {"app": "VLC", "title": title[:-len(" - VLC media player")].strip(), "artist": "", "playing": None}
    return None


_PRIORITY = {"Spotify": 0, "YouTube Music": 1, "VLC": 2, "YouTube": 3}


def pick_best(candidates):
    """Pilih kandidat terbaik: yang jelas sedang main > prioritas aplikasi."""
    cands = [c for c in candidates if c]
    if not cands:
        return None
    cands.sort(key=lambda c: (0 if c["playing"] is True else 1 if c["playing"] is None else 2, _PRIORITY.get(c["app"], 9)))
    return cands[0]


def from_smtc(app_id, title, artist, status):
    """Hasil SMTC -> format yang sama. status: 4 = memutar, 5 = jeda."""
    app = (app_id or "").split("!")[0]
    app = os.path.splitext(app)[0] or "Media"
    low = app.lower()
    app = "Spotify" if "spotify" in low else "Chrome" if "chrome" in low else "Edge" if "edge" in low else \
        "Firefox" if "firefox" in low else "VLC" if "vlc" in low else app
    return {"app": app, "title": title or "", "artist": artist or "", "playing": True if status == 4 else False if status in (3, 5) else None,
            "source": "smtc"}


def smtc_timeline(pos, end, updated, now, playing):
    """Posisi lagu sebenarnya (detik) dari properti timeline SMTC, atau (None, None) bila tidak bisa dipercaya.
    pos/end: timedelta; updated/now: datetime (updated = kapan SMTC terakhir mengisi posisi)."""
    try:
        p = pos.total_seconds()
        e = end.total_seconds() if end is not None else 0.0
        if e <= 0 and p <= 0:
            return None, None                      # pemutar tidak melaporkan timeline (mis. banyak tab browser)
        if playing and updated is not None:
            if updated.tzinfo is None and now.tzinfo is not None:
                updated = updated.replace(tzinfo=now.tzinfo)
            age = (now - updated).total_seconds()
            if age < -5 or age > 4 * 3600:
                return None, None                  # cap waktu tidak masuk akal (zona waktu salah / data basi): jangan dipercaya
            p += max(0.0, age)                     # Chrome/YouTube jarang memperbarui posisi: ekstrapolasi sejak last_updated_time
        return max(0.0, p), (e if e > 0 else None)
    except Exception:
        return None, None


# ----------------------------------------------------------------------------- Windows
def _scan_windows():
    """Daftar (exe, judul) jendela top-level yang judulnya mungkin berisi info media."""
    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    user32.GetWindowTextLengthW.argtypes = [ctypes.c_void_p]
    user32.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
    user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
    kernel32.OpenProcess.restype = ctypes.c_void_p
    kernel32.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
    kernel32.QueryFullProcessImageNameW.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_ulong)]
    kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
    out, cache = [], {}

    def exe_of(pid):
        if pid in cache:
            return cache[pid]
        name = ""
        h = kernel32.OpenProcess(0x1000, 0, pid)      # PROCESS_QUERY_LIMITED_INFORMATION
        if h:
            buf = ctypes.create_unicode_buffer(520)
            size = ctypes.c_ulong(520)
            if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
                name = os.path.basename(buf.value).lower()
            kernel32.CloseHandle(h)
        cache[pid] = name
        return name

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(hwnd, _lp):
        n = user32.GetWindowTextLengthW(hwnd)
        if n:
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            if maybe_media_title(buf.value):
                pid = ctypes.c_ulong()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                out.append((exe_of(pid.value), buf.value))
        return True

    user32.EnumWindows(cb, 0)
    return out


def _mgr_class():
    """SMTC lewat paket 'winrt-*' (dirawat, punya wheel untuk Python baru); cadangan: 'winsdk' (lama)."""
    try:
        from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Mgr
        return Mgr
    except Exception:
        from winsdk.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Mgr
        return Mgr


async def _smtc():
    Mgr = _mgr_class()
    mgr = await Mgr.request_async()
    s = mgr.get_current_session()
    if s is None:
        return None
    props = await s.try_get_media_properties_async()
    status = int(s.get_playback_info().playback_status)
    info = from_smtc(s.source_app_user_model_id, props.title, props.artist, status)
    try:
        import datetime as _dt
        tl = s.get_timeline_properties()
        pos, dur = smtc_timeline(tl.position, tl.end_time, tl.last_updated_time, _dt.datetime.now(_dt.timezone.utc), info["playing"] is True)
        info["position"], info["duration"] = pos, dur
    except Exception:
        info["position"] = info["duration"] = None
    return info


def now_playing():
    """Info media saat ini atau None. Aman dipanggil dari thread mana pun."""
    if not IS_WIN:
        return None
    try:
        info = asyncio.run(_smtc())
        if info and (info["title"] or info["playing"] is not None):
            return info
    except Exception:
        pass                                          # winsdk tidak ada / gagal -> pakai judul jendela
    try:
        info = pick_best(parse_title(exe, t) for exe, t in _scan_windows())
        if info:
            info["source"] = "judul"
        return info
    except Exception:
        return None


def smtc_available():
    if not IS_WIN:
        return False
    try:
        _mgr_class()
        return True
    except Exception:
        return False
