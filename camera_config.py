"""Konfigurasi fitur kamera (murni Python): disimpan di camera_settings.json."""
import copy
import json
import os

from face_logic import FACE_ITEMS
from gesture_logic import GESTURES

EMOJI_CHOICES = ["💡", "👍", "🎉", "✋", "👌", "🤘", "❤️", "😂", "🔥", "⭐", "👏", "🙏", "❓", "❗", "✅", "💯",
                 "🎵", "☕", "🐼", "🌸", "😎", "🤔", "😴", "🙌"]
ANCHORS = ["tangan", "tengah", "kiri atas", "kanan atas", "kiri bawah", "kanan bawah"]
RESOLUTIONS = ["640x480", "1280x720", "1920x1080"]

DEFAULT_GESTURE = {
    "telunjuk": {"on": True, "sticker": "emoji:💡", "anchor": "tangan", "size": 22, "seconds": 3.0},
    "jempol": {"on": True, "sticker": "emoji:👍", "anchor": "tangan", "size": 24, "seconds": 3.0},
    "damai": {"on": True, "sticker": "emoji:🎉", "anchor": "tangan", "size": 26, "seconds": 3.0},
    "telapak": {"on": True, "sticker": "emoji:✋", "anchor": "tangan", "size": 24, "seconds": 3.0},
    "ok": {"on": True, "sticker": "emoji:👌", "anchor": "tangan", "size": 22, "seconds": 3.0},
    "rock": {"on": True, "sticker": "emoji:🤘", "anchor": "tangan", "size": 24, "seconds": 3.0},
    "kepal": {"on": False, "sticker": "emoji:🔥", "anchor": "tangan", "size": 24, "seconds": 3.0},
}

DEFAULTS = {
    "camera_index": 0,
    "resolution": "1280x720",
    "fps": 30,
    "power_save": True,          # deteksi tiap 2 frame
    "mirror_preview": True,
    "hold": 0.45,
    "cooldown": 2.5,
    "hotkey": "Ctrl+Alt+K",
    "effects_on_start": True,
    "face": {"on": False, "items": [], "scale": 100, "offset": 0},      # aksesori wajah (perlu model wajah)
    "gestures": DEFAULT_GESTURE,
    "buddy": {"on": False, "who": "bobo", "corner": "kanan bawah", "size": 16},
    "active_profile": 1,
    "profiles": [],
}


def _num(v, lo, hi, default, cast=float):
    try:
        return cast(max(lo, min(hi, cast(v))))
    except Exception:
        return default


PROFILE_COUNT = 3
PROFILE_NAMES = ["Rapat", "Santai", "Pesta"]


def clean_face(f_in):
    f_in = f_in if isinstance(f_in, dict) else {}
    face = copy.deepcopy(DEFAULTS["face"])
    if isinstance(f_in.get("on"), bool):
        face["on"] = f_in["on"]
    its = f_in.get("items") if isinstance(f_in.get("items"), list) else []
    face["items"] = [i for n, i in enumerate(its) if i in FACE_ITEMS and i not in its[:n]]
    face["scale"] = _num(f_in.get("scale"), 60, 160, 100, int)
    face["offset"] = _num(f_in.get("offset"), -40, 40, 0, int)
    return face


def clean_gestures(g_in):
    g_in = g_in if isinstance(g_in, dict) else {}
    out = copy.deepcopy(DEFAULT_GESTURE)
    for g in GESTURES:
        base = out[g]
        src = g_in.get(g) if isinstance(g_in.get(g), dict) else {}
        if isinstance(src.get("on"), bool):
            base["on"] = src["on"]
        st = src.get("sticker")
        if isinstance(st, str) and (st.startswith("emoji:") and len(st) > 6 or st.startswith("file:") and len(st) > 5):
            base["sticker"] = st[:500]
        if src.get("anchor") in ANCHORS:
            base["anchor"] = src["anchor"]
        base["size"] = _num(src.get("size"), 8, 70, base["size"], int)
        base["seconds"] = _num(src.get("seconds"), 1.0, 12.0, base["seconds"])
    return out


BUDDY_WHO = ["bobo", "kiko", "keduanya"]
BUDDY_CORNERS = ["kiri atas", "kanan atas", "kiri bawah", "kanan bawah"]


def clean_buddy(b_in):
    b_in = b_in if isinstance(b_in, dict) else {}
    out = {"on": False, "who": "bobo", "corner": "kanan bawah", "size": 16}
    if isinstance(b_in.get("on"), bool):
        out["on"] = b_in["on"]
    if b_in.get("who") in BUDDY_WHO:
        out["who"] = b_in["who"]
    if b_in.get("corner") in BUDDY_CORNERS:
        out["corner"] = b_in["corner"]
    out["size"] = _num(b_in.get("size"), 8, 35, 16, int)
    return out


def default_profile(i):
    """Bawaan: 0 Rapat (sopan, kecil, tanpa aksesori), 1 Santai (bawaan lama), 2 Pesta (ramai + aksesori)."""
    g = {"gestures": clean_gestures(None), "face": clean_face(None), "buddy": clean_buddy(None), "name": PROFILE_NAMES[i]}
    G = g["gestures"]
    if i == 0:
        for n in G:
            G[n]["on"] = n in ("jempol", "telapak", "ok")
            G[n]["size"], G[n]["seconds"] = 16, 2.0
    elif i == 2:
        for n, e in (("telunjuk", "⭐"), ("jempol", "👏"), ("damai", "🎉"), ("telapak", "🙌"), ("ok", "💯"), ("rock", "🤘"), ("kepal", "🔥")):
            G[n].update(on=True, sticker="emoji:" + e, size=32, seconds=4.0)
        g["face"] = {"on": True, "items": ["topi_pesta", "kacamata_hitam"], "scale": 100, "offset": 0}
        g["buddy"] = {"on": True, "who": "keduanya", "corner": "kanan bawah", "size": 16}
    return g


def switch_profile(cfg, i):
    """Pindah profil (pengaturan profil lama sudah tersimpan di cfg['profiles'] oleh sanitize). -> cfg baru."""
    c = copy.deepcopy(cfg)
    i = max(0, min(PROFILE_COUNT - 1, int(i)))
    c["active_profile"] = i
    c["gestures"] = copy.deepcopy(c["profiles"][i]["gestures"])
    c["face"] = copy.deepcopy(c["profiles"][i]["face"])
    c["buddy"] = copy.deepcopy(c["profiles"][i]["buddy"])
    return sanitize(c)


def rename_profile(cfg, i, name):
    c = copy.deepcopy(cfg)
    name = (name or "").strip()[:20]
    if name and 0 <= i < PROFILE_COUNT:
        c["profiles"][i]["name"] = name
    return sanitize(c)


def profile_name(cfg, i=None):
    return cfg["profiles"][cfg["active_profile"] if i is None else i]["name"]


def sanitize(data):
    out = copy.deepcopy(DEFAULTS)
    if not isinstance(data, dict):
        data = {}
    out["camera_index"] = _num(data.get("camera_index"), 0, 9, 0, int)
    res = data.get("resolution")
    out["resolution"] = res if res in RESOLUTIONS else DEFAULTS["resolution"]
    out["fps"] = _num(data.get("fps"), 10, 60, 30, int)
    for k in ("power_save", "mirror_preview", "effects_on_start"):
        if isinstance(data.get(k), bool):
            out[k] = data[k]
    out["hold"] = _num(data.get("hold"), 0.15, 3.0, 0.45)
    out["cooldown"] = _num(data.get("cooldown"), 0.0, 30.0, 2.5)
    if isinstance(data.get("hotkey"), str) and data["hotkey"].strip():
        out["hotkey"] = data["hotkey"].strip()
    has_profiles = isinstance(data.get("profiles"), list)
    top_g = data.get("gestures") if isinstance(data.get("gestures"), dict) else None
    top_f = data.get("face") if isinstance(data.get("face"), dict) else None
    top_b = data.get("buddy") if isinstance(data.get("buddy"), dict) else None
    plist = data["profiles"] if has_profiles else []
    profiles = []
    for i in range(PROFILE_COUNT):
        src = plist[i] if i < len(plist) and isinstance(plist[i], dict) else None
        if src is not None:
            name = src.get("name") if isinstance(src.get("name"), str) and src["name"].strip() else PROFILE_NAMES[i]
            profiles.append({"name": name.strip()[:20], "gestures": clean_gestures(src.get("gestures")), "face": clean_face(src.get("face")),
                             "buddy": clean_buddy(src.get("buddy"))})
        else:
            profiles.append(default_profile(i))
    if has_profiles:
        active = _num(data.get("active_profile"), 0, PROFILE_COUNT - 1, 1, int)
    else:                                   # berkas lama (sebelum profil): pengaturan sekarang jadi profil "Santai"
        active = 1
        if top_g is not None or top_f is not None or top_b is not None:
            profiles[1] = {"name": PROFILE_NAMES[1], "gestures": clean_gestures(top_g), "face": clean_face(top_f), "buddy": clean_buddy(top_b)}
    out["active_profile"] = active
    if has_profiles and (top_g is not None or top_f is not None or top_b is not None):     # pengaturan aktif = yang terakhir diedit
        out["gestures"], out["face"], out["buddy"] = clean_gestures(top_g), clean_face(top_f), clean_buddy(top_b)
    else:
        out["gestures"], out["face"], out["buddy"] = (copy.deepcopy(profiles[active][k]) for k in ("gestures", "face", "buddy"))
    for k in ("gestures", "face", "buddy"):
        profiles[active][k] = copy.deepcopy(out[k])
    out["profiles"] = profiles
    return out


def load(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return sanitize(json.load(f))
    except Exception:
        return sanitize(None)


def save(path, cfg):
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
        return True
    except Exception:
        return False


def resolution(cfg):
    w, h = cfg["resolution"].split("x")
    return int(w), int(h)
