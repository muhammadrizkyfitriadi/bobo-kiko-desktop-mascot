"""Lirik berstempel waktu (murni Python, tanpa Qt): penguraian LRC, pembersihan judul, cache, pencarian LRCLIB, jam putar, dan penjadwal baris."""
import hashlib
import json
import os
import re
import time
import urllib.parse
import urllib.request

LRCLIB = "https://lrclib.net/api"
UA = "BoboKiko-Mascot/1.0 (desktop mascot lyrics)"
NEG_TTL = 3 * 86400            # lagu yang tidak ada liriknya dicoba lagi setelah 3 hari
MAX_CACHE = 400

_STAMP = re.compile(r"\[(\d{1,3}):(\d{1,2})(?:[.:](\d{1,3}))?\]")
_WORD = re.compile(r"<\d{1,3}:\d{1,2}(?:[.:]\d{1,3})?>")
_OFFSET = re.compile(r"^\[offset:\s*(-?\d+)\s*\]", re.I | re.M)


def parse_lrc(text):
    """-> daftar (detik, teks) terurut. Mendukung beberapa stempel per baris, [offset:ms], tag metadata diabaikan."""
    if not text:
        return []
    off = 0.0
    m = _OFFSET.search(text)
    if m:
        off = int(m.group(1)) / 1000.0
    out = []
    for raw in text.splitlines():
        stamps = list(_STAMP.finditer(raw))
        if not stamps:
            continue
        body = _WORD.sub("", raw[stamps[-1].end():]).strip()
        for s in stamps:
            frac = s.group(3)
            f = int(frac) / (10 ** len(frac)) if frac else 0.0
            out.append((max(0.0, int(s.group(1)) * 60 + int(s.group(2)) + f - off), body))
    out.sort(key=lambda x: x[0])
    return out


def spread_plain(plain, duration):
    """Lirik tanpa stempel waktu -> perkiraan: baris dibagi rata sepanjang lagu (kurang akurat)."""
    rows = [l.strip() for l in (plain or "").splitlines() if l.strip()]
    if not rows or not duration or duration < 20:
        return []
    start, span = min(8.0, duration * 0.06), duration * 0.86
    step = span / len(rows)
    return [(start + i * step, r) for i, r in enumerate(rows)]


def line_at(lines, pos):
    """Indeks baris aktif pada detik `pos` (-1 bila belum ada baris yang mulai)."""
    lo, hi, ans = 0, len(lines) - 1, -1
    while lo <= hi:
        mid = (lo + hi) // 2
        if lines[mid][0] <= pos:
            ans, lo = mid, mid + 1
        else:
            hi = mid - 1
    return ans


def line_duration(lines, i):
    if i + 1 < len(lines):
        return min(8.0, max(2.2, lines[i + 1][0] - lines[i][0]))
    return 4.0


# ----------------------------------------------------------------------------- judul & artis
_NOISE = re.compile(r"[\(\[\{][^\)\]\}]*\b(?:official|video|lyrics?|lirik|audio|mv|m/v|hd|4k|hq|remaster\w*|live|visualizer|clip|"
                    r"music video|ft\.?|feat\.?|featuring|prod\.?|karaoke|cover)\b[^\)\]\}]*[\)\]\}]", re.I)
_TAIL = re.compile(r"\s*[-–—|]\s*(?:official.*|lyrics?.*|lirik.*|audio.*|video.*|remaster\w*.*|topic)$", re.I)


def clean_title(t):
    t = _NOISE.sub("", t or "")
    t = _TAIL.sub("", t)
    return re.sub(r"\s+", " ", t).strip(" -–—|")


_ART_TAIL = re.compile(r"\s+(?:official|channel|music|records?|recordings|id|tv|vevo|topic|entertainment|label)(?:\s+(?:official|channel|music|records?|id|tv))*$", re.I)


def clean_artist(a):
    a = re.sub(r"\s*-\s*Topic$", "", a or "", flags=re.I)
    a = re.sub(r"VEVO$", "", a, flags=re.I)
    a = re.split(r"\s*(?:,|&|;|\bfeat\.?|\bft\.?|\bx\b)\s*", a, maxsplit=1, flags=re.I)[0]
    a = _ART_TAIL.sub("", re.sub(r"\s+", " ", a).strip())
    return a.strip()


def candidates(title, artist):
    """Pasangan (judul, artis) yang dicoba berurutan. YouTube sering berjudul 'Artis - Lagu' dengan artis = nama kanal."""
    t, a = clean_title(title), clean_artist(artist)
    split = None
    if " - " in t:
        left, right = [x.strip() for x in t.split(" - ", 1)]
        if left and right:
            split = (right, clean_artist(left))
    out = []
    if split and (not a or True):
        out.append(split)
    if t and a and (t, a) not in out:
        out.append((t, a))
        if not split:
            pass
    if split:
        out.append((split[0], ""))
    if t and (t, "") not in out:
        out.append((t, ""))
    if t and not out:
        out.append((t, ""))
    seen, res = set(), []
    for c in out:
        if c not in seen and c[0]:
            seen.add(c)
            res.append(c)
    if not split and a and res and res[0] != (t, a):
        res.insert(0, (t, a))
    return res[:4]


def query_strings(title, artist):
    """Teks bebas untuk /search?q= (cadangan terakhir)."""
    t, a = clean_title(title), clean_artist(artist)
    qs = []
    if " - " in t:
        qs.append(t.replace(" - ", " "))
    if a and t and " - " not in t:
        qs.append(f"{a} {t}")
    if t:
        qs.append(t)
    out = []
    for q in qs:
        q = re.sub(r"\s+", " ", q).strip()
        if q and q not in out:
            out.append(q)
    return out[:2]


def norm_key(title, artist):
    return re.sub(r"\W+", "", ((title or "") + "|" + (artist or "")).lower())


# ----------------------------------------------------------------------------- cache
class LyricsCache:
    def __init__(self, folder):
        self.folder = folder

    def _path(self, key):
        return os.path.join(self.folder, hashlib.sha1(key.encode("utf-8")).hexdigest()[:20] + ".json")

    def get(self, key):
        try:
            with open(self._path(key), "r", encoding="utf-8") as f:
                d = json.load(f)
            if not d.get("found") and time.time() - d.get("ts", 0) > NEG_TTL:
                return None
            return d
        except Exception:
            return None

    def put(self, key, data):
        try:
            os.makedirs(self.folder, exist_ok=True)
            data = dict(data, ts=time.time())
            tmp = self._path(key) + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            os.replace(tmp, self._path(key))
            self._prune()
        except Exception:
            pass

    def _prune(self):
        try:
            files = [os.path.join(self.folder, n) for n in os.listdir(self.folder) if n.endswith(".json")]
            if len(files) > MAX_CACHE:
                files.sort(key=os.path.getmtime)
                for p in files[:len(files) - MAX_CACHE]:
                    os.remove(p)
        except Exception:
            pass

    def clear(self):
        n = 0
        try:
            for name in os.listdir(self.folder):
                if name.endswith(".json"):
                    os.remove(os.path.join(self.folder, name))
                    n += 1
        except Exception:
            pass
        return n


# ----------------------------------------------------------------------------- LRCLIB
def _get_json(url, timeout=8, opener=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with (opener or urllib.request.urlopen)(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _pick(results, duration):
    best, bs = None, -1
    for r in results or []:
        if not isinstance(r, dict):
            continue
        score = (2 if r.get("syncedLyrics") else 0) + (1 if r.get("plainLyrics") else 0)
        if duration and r.get("duration"):
            score -= min(3.0, abs(float(r["duration"]) - duration) / 5.0)
        if score > bs:
            best, bs = r, score
    return best


TRACE = []          # jejak percobaan terakhir (untuk ditampilkan di Pengaturan bila lirik tidak ketemu)


def _tr(msg):
    TRACE.append(msg)
    del TRACE[:-12]


def fetch(title, artist, duration=None, base=LRCLIB, opener=None):
    """Cari lirik di LRCLIB. -> {'found', 'synced': 'LRC', 'plain', 'instrumental', 'duration'} atau None bila jaringan gagal
    (jangan di-cache). found=False berarti benar-benar tidak ada."""
    del TRACE[:]
    any_ok = False
    urls = []
    for t, a in candidates(title, artist):
        q = {"track_name": t}
        if a:
            q["artist_name"] = a
        if a and duration:
            urls.append((f"{t} / {a} (tepat)", f"{base}/get?" + urllib.parse.urlencode(dict(q, duration=int(round(duration))))))
        urls.append((f"{t} / {a or '-'}", f"{base}/search?" + urllib.parse.urlencode(q)))
    for qs in query_strings(title, artist):
        urls.append((f"cari bebas: {qs}", f"{base}/search?" + urllib.parse.urlencode({"q": qs})))
    for label, u in urls:
        try:
            data = _get_json(u, opener=opener)
            any_ok = True
        except urllib.error.HTTPError as e:
            if e.code == 404:
                any_ok = True
            _tr(f"{label}: HTTP {e.code}")
            continue
        except Exception as e:
            _tr(f"{label}: {type(e).__name__}")
            continue
        rec = data if isinstance(data, dict) else _pick(data, duration)
        if rec and (rec.get("syncedLyrics") or rec.get("plainLyrics") or rec.get("instrumental")):
            _tr(f"{label}: ketemu")
            return {"found": True, "synced": rec.get("syncedLyrics") or "", "plain": rec.get("plainLyrics") or "",
                    "instrumental": bool(rec.get("instrumental")), "duration": rec.get("duration") or duration or 0}
        _tr(f"{label}: kosong")
    return {"found": False, "synced": "", "plain": "", "instrumental": False, "duration": duration or 0} if any_ok else None


def lines_from(rec, duration=None):
    """Rekaman cache -> (daftar baris, perkiraan?)."""
    if not rec or not rec.get("found"):
        return [], False
    if rec.get("synced"):
        return [(t, s) for t, s in parse_lrc(rec["synced"])], False
    return spread_plain(rec.get("plain"), duration or rec.get("duration")), True


# ----------------------------------------------------------------------------- jam putar & penjadwal
class Clock:
    """Posisi lagu (detik). Dengan SMTC: memakai posisi sebenarnya. Tanpa itu: dihitung sejak judul berganti (perkiraan)."""

    def __init__(self):
        self.key, self.pos, self.t0, self.playing, self.approx, self.duration = None, 0.0, 0.0, False, True, None

    def at(self, now):
        return self.pos + ((now - self.t0) if self.playing else 0.0)

    def update(self, info, now):
        """info: {'title','artist','playing','position'(detik|None),'duration'(detik|None)}. -> True bila lagu berganti."""
        key = norm_key(info.get("title"), info.get("artist"))
        playing = info.get("playing") is True
        changed = key != self.key
        if changed:
            self.key, self.pos, self.t0, self.playing = key, 0.0, now, playing
            self.duration = None
        elif playing != self.playing:
            self.pos, self.t0, self.playing = self.at(now), now, playing
        if info.get("duration"):
            self.duration = float(info["duration"])
        if info.get("position") is not None:
            self.pos, self.t0, self.approx = float(info["position"]), now, False
        elif changed:
            self.approx = True
        return changed


class Scheduler:
    """Memutuskan baris mana yang baru dimulai. poll(pos) -> daftar (indeks, teks, durasi) baris baru (maks 1: yang terbaru)."""
    SEEK = 4.0

    def __init__(self):
        self.lines, self.idx, self.last = [], -1, None

    def set_lines(self, lines):
        self.lines, self.idx, self.last = list(lines), -1, None

    def reset(self):
        self.idx, self.last = -1, None

    def poll(self, pos):
        out = []
        if not self.lines:
            return out
        cur = line_at(self.lines, pos)
        jumped = self.last is not None and (pos < self.last - 1.5 or pos - self.last > self.SEEK)
        self.last = pos
        if jumped:
            self.idx = cur
            if cur >= 0 and pos - self.lines[cur][0] < 1.2 and self.lines[cur][1]:
                out.append((cur, self.lines[cur][1], line_duration(self.lines, cur)))
            return out
        if cur > self.idx:
            self.idx = cur
            if self.lines[cur][1]:
                out.append((cur, self.lines[cur][1], line_duration(self.lines, cur)))
        return out
