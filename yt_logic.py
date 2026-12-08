"""Logika murni subtitle YouTube sebagai sumber lirik: ambil ID video, pilih jalur subtitle, bersihkan teks, ubah ke LRC,
dan cocokkan hasil pencarian dengan lagu yang sedang diputar. Tanpa jaringan/Qt sehingga bisa dites penuh."""
import html
import json
import re

_ID = r"([A-Za-z0-9_-]{11})"
_URL_RES = [re.compile(r"[?&]v=" + _ID), re.compile(r"youtu\.be/" + _ID), re.compile(r"/(?:shorts|embed|live|v)/" + _ID)]


def video_id_from_url(url):
    """'https://www.youtube.com/watch?v=abc...&t=5' | 'youtube.com/watch?v=..' | 'youtu.be/..' -> id 11 karakter atau None."""
    u = (url or "").strip()
    if not u or "youtu" not in u.lower():
        return None
    for rx in _URL_RES:
        m = rx.search(u)
        if m:
            return m.group(1)
    return None


# ----- memilih jalur subtitle
def choose_track(tracks, prefs):
    """tracks: [{'code','generated'}] ; prefs: urutan kode bahasa kesukaan (mis. ['id','en']).
    Aturan: subtitle manual lebih diutamakan dari otomatis; di dalam itu bahasa sesuai prefs; terakhir apa saja. -> indeks|None"""
    best, best_key = None, None
    for i, t in enumerate(tracks or []):
        code = (t.get("code") or "").lower()
        base = code.split("-")[0]
        rank = next((j for j, p in enumerate(prefs or []) if p == code or p == base), len(prefs or []) + 1)
        key = (1 if t.get("generated") else 0, rank, i)
        if best_key is None or key < best_key:
            best, best_key = i, key
    return best


# ----- membersihkan teks
_NOISE = re.compile(r"^\W*(?:\[[^\]]*\]|\([^)]*\)|♪+|♫+|musik|music|applause|tepuk tangan|instrumental)\W*$", re.I)


def clean_caption(text):
    t = html.unescape(text or "")
    t = re.sub(r"<[^>]+>", "", t)
    t = re.sub(r"\s+", " ", t.replace("\n", " ")).strip()
    t = t.replace("♪", "").replace("♫", "").strip()
    return "" if _NOISE.match(t) else t


def snippets_to_lines(snips):
    """snips: [{'text','start','duration'}] -> [(detik, teks)] terurut, tanpa kosong/duplikat berturutan."""
    out = []
    for s in snips or []:
        try:
            st = float(s["start"] if isinstance(s, dict) else s.start)
            tx = s["text"] if isinstance(s, dict) else s.text
        except Exception:
            continue
        tx = clean_caption(tx)
        if not tx or st < 0:
            continue
        if out and out[-1][1].lower() == tx.lower():
            continue
        out.append((st, tx))
    out.sort(key=lambda x: x[0])
    return out


def is_usable(lines, duration=None):
    """Subtitle dianggap layak jadi lirik bila cukup banyak baris bermakna dan tersebar di sepanjang lagu."""
    if len(lines) < 4:
        return False
    span = lines[-1][0] - lines[0][0]
    if duration and duration > 0 and span < duration * 0.25:
        return False
    return span >= 8


def to_lrc(lines):
    out = []
    for t, tx in lines:
        m, s = divmod(max(0.0, t), 60)
        out.append(f"[{int(m):02d}:{s:05.2f}]{tx}")
    return "\n".join(out)


def make_record(lines, generated, lang):
    return {"found": True, "synced": to_lrc(lines), "plain": "\n".join(t for _, t in lines), "instrumental": False,
            "source": "YouTube " + ("subtitle otomatis" if generated else "subtitle manual") + f" ({lang})"}


# ----- pencarian (cadangan bila alamat video tidak terbaca dari browser)
def parse_duration(s):
    """'3:45' -> 225 ; '1:02:03' -> 3723 ; salah -> None"""
    try:
        parts = [int(p) for p in (s or "").strip().split(":")]
    except Exception:
        return None
    if not parts or len(parts) > 3:
        return None
    n = 0
    for p in parts:
        n = n * 60 + p
    return n


def _walk(o, out):
    if isinstance(o, dict):
        if "videoRenderer" in o and isinstance(o["videoRenderer"], dict):
            out.append(o["videoRenderer"])
        for v in o.values():
            _walk(v, out)
    elif isinstance(o, list):
        for v in o:
            _walk(v, out)


def parse_search_html(page):
    """HTML hasil pencarian YouTube -> [{'id','title','channel','duration'}]. Bentuk halaman salah -> []."""
    try:
        m = re.search(r"var ytInitialData\s*=\s*(\{.*?\});\s*</script>", page or "", re.S)
        if not m:
            return []
        data = json.loads(m.group(1))
        found = []
        _walk(data, found)
        out = []
        for r in found:
            vid = r.get("videoId")
            if not vid:
                continue
            title = "".join(x.get("text", "") for x in (r.get("title") or {}).get("runs", []))
            chan = "".join(x.get("text", "") for x in (r.get("ownerText") or {}).get("runs", []))
            dur = parse_duration(((r.get("lengthText") or {}).get("simpleText")))
            out.append({"id": vid, "title": title, "channel": chan, "duration": dur})
        return out
    except Exception:
        return []


def _tokens(s):
    return {w for w in re.findall(r"\w+", (s or "").lower()) if len(w) > 1}


def duration_ok(video_dur, wanted, tol=None):
    if not wanted or not video_dur:
        return True
    tol = tol if tol is not None else max(4.0, wanted * 0.03)
    return abs(video_dur - wanted) <= tol


def pick_result(results, title, artist, duration):
    """Pilih hasil pencarian paling cocok. Wajib: durasi cocok (bila diketahui) dan judul saling beririsan. -> id|None"""
    want = _tokens(title) | _tokens(artist)
    tt = _tokens(title)
    best, score = None, 0.0
    for r in results or []:
        if not duration_ok(r.get("duration"), duration):
            continue
        if duration and not r.get("duration"):
            continue
        rt = _tokens(r.get("title")) | _tokens(r.get("channel"))
        if not tt or not (tt & rt):
            continue
        s = len(want & rt) / max(1, len(want))
        if s > score:
            best, score = r["id"], s
    return best if score >= 0.4 else None


def search_query(title, artist):
    return " ".join(x for x in (title, artist) if x).strip()
