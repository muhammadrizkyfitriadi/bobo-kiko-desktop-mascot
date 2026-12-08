"""Sumber lirik dari subtitle YouTube (jaringan + UI Automation). Semua komponen berat disuntikkan/ditunda agar bisa dites tanpa
internet dan tanpa Windows. Kegagalan apa pun -> None + catatan di lyrics_logic.TRACE; tidak pernah melempar ke pemanggil.
Data yang dibaca/dikirim: alamat tab browser yang sedang memutar lagu itu (hanya dibaca di komputer), lalu ID video ke YouTube
(sama seperti yang sudah kamu tonton); bila alamat tak terbaca, judul+artis dicari di youtube.com."""
import re
import urllib.parse
import urllib.request

import lyrics_logic as ll
import yt_logic as yl

PREFS = ["id", "en"]


def missing_packages():
    import importlib.util
    out = []
    for mod, pkg in (("youtube_transcript_api", "youtube-transcript-api"), ("uiautomation", "uiautomation")):
        try:
            ok = importlib.util.find_spec(mod) is not None
        except Exception:
            ok = False
        if not ok:
            out.append(pkg)
    return out


def missing_packages_core():
    """Yang wajib untuk mengambil subtitle: youtube-transcript-api. (uiautomation hanya membantu membaca alamat tab.)"""
    return [p for p in missing_packages() if p == "youtube-transcript-api"]


# ----- alamat dari browser (Windows, UI Automation)
_BROWSER_CLASSES = ("Chrome_WidgetWin_1", "MozillaWindowClass")


def browser_url(title_hint, auto=None):
    """Baca alamat tab yang judul jendelanya memuat title_hint. -> url|None. `auto` = modul uiautomation (bisa disuntikkan)."""
    if not title_hint:
        return None
    try:
        if auto is None:
            import uiautomation as auto
        hint = title_hint.lower()
        with auto.UIAutomationInitializerInThread():
            root = auto.GetRootControl()
            for win in root.GetChildren():
                try:
                    name = (win.Name or "").lower()
                    if hint not in name and hint[:25] not in name:
                        continue
                    if getattr(win, "ClassName", "") not in _BROWSER_CLASSES:
                        continue
                    ed = win.EditControl(searchDepth=12)
                    if ed.Exists(0.5, 0.1):
                        val = ed.GetValuePattern().Value or ""
                        if yl.video_id_from_url(val):
                            return val
                except Exception:
                    continue
    except Exception as e:
        ll.TRACE.append(f"YT baca alamat gagal: {type(e).__name__}")
    return None


# ----- pencarian cadangan
def _http_get(url, timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "id,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def search_video(title, artist, duration, http=None):
    http = http or _http_get
    try:
        page = http("https://www.youtube.com/results?search_query=" + urllib.parse.quote(yl.search_query(title, artist)))
    except Exception as e:
        ll.TRACE.append(f"YT cari gagal: {type(e).__name__}")
        return None, False
    res = yl.parse_search_html(page)
    vid = yl.pick_result(res, title, artist, duration)
    ll.TRACE.append(f"YT cari: {len(res)} hasil, cocok={vid or '-'}")
    return vid, True


# ----- mengambil subtitle
def fetch_captions(video_id, api=None):
    """-> (lines, generated, lang) atau None. Mendukung youtube-transcript-api 1.x dan 0.x."""
    try:
        if api is None:
            from youtube_transcript_api import YouTubeTranscriptApi as Api
            try:
                api = Api()
                tl = list(api.list(video_id))
            except (AttributeError, TypeError):
                tl = list(Api.list_transcripts(video_id))
        else:
            tl = list(api.list(video_id))
        tracks = [{"code": getattr(t, "language_code", ""), "generated": bool(getattr(t, "is_generated", False))} for t in tl]
        i = yl.choose_track(tracks, PREFS)
        if i is None:
            ll.TRACE.append("YT: video tanpa subtitle")
            return None
        t = tl[i]
        raw = t.fetch()
        snips = raw.to_raw_data() if hasattr(raw, "to_raw_data") else list(raw)
        return yl.snippets_to_lines(snips), tracks[i]["generated"], tracks[i]["code"]
    except Exception as e:
        ll.TRACE.append(f"YT subtitle gagal: {type(e).__name__}")
        return None


def lookup(title, artist, duration, get_url=browser_url, search=search_video, captions=fetch_captions):
    """-> (rekaman|None, pasti). pasti=False berarti kegagalan jaringan (jangan di-cache sebagai 'tidak ada')."""
    try:
        vid = yl.video_id_from_url(get_url(title) or "")
        src = "alamat tab"
        definitive = True
        if not vid:
            vid, definitive = search(title, artist, duration)
            src = "pencarian"
        if not vid:
            return None, definitive
        ll.TRACE.append(f"YT video {vid} (dari {src})")
        got = captions(vid)
        if not got:
            return None, True
        lines, generated, lang = got
        if not yl.is_usable(lines, duration):
            ll.TRACE.append(f"YT subtitle {len(lines)} baris, tidak layak jadi lirik")
            return None, True
        return yl.make_record(lines, generated, lang), True
    except Exception as e:
        ll.TRACE.append(f"YT galat: {type(e).__name__}")
        return None, False
