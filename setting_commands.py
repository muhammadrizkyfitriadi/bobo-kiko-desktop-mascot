"""Pengenal perintah chat untuk SEMUA pengaturan maskot (murni Python, tanpa Qt).

parse_setting_command(text) -> None atau (op, arg). Contoh op:
  lyrics.on/off/cycle/style/size/resize/shift/offset/test/status/clear/pos/margin/font/color/outline/opacity/bold/bg/resetlook, install.winsdk, float.on/off, theme, theme.cycle, ui.style/cycle/round/font/density/size/bump/reset/maskot,
  autostart, pref, temper.level, watch.on/consent/minutes/cap, chaos.mode, chaos.interval, visible, reset.mood, forget,
  widgets.all, cam.start/stop/fx_on/install/model/profile/profile_name, cam.face/face_item, cam.buddy/buddy_who/buddy_corner/buddy_size,
  cam.gesture_sticker/gesture_on, yt.on/off/install/status, asr.on/off/consent/status/install/model/lang/always/fallback, describe, help, apikey
Perintah dijalankan oleh setting_exec.run(). Tujuannya: semua yang ada di jendela Pengaturan juga bisa lewat chat.
"""
import re

import accessories
import asr_logic
import lyrics_fx as fx
import float_mode
import lyrics_look as lk
import ui_themes as ut

_BLOCK = {"kenapa", "mengapa", "bagaimana", "gimana", "cara", "apakah", "kapan"}
_POLITE = re.compile(r"^(?:tolong|bisa|boleh|coba|mau|ayo|yuk|dong|please)\b")
_MAX_WORDS = 16

_ON = re.compile(r"\b(?:nyalakan|nyalain|aktifkan|hidupkan|izinkan|tampilkan|munculkan|pakai|pasang|mulai|buka|jalankan|on)\w*\b")
_OFF = re.compile(r"\b(?:matikan|matiin|nonaktifkan|sembunyikan|hentikan|hilangkan|singkirkan|lepas|berhenti|stop|tutup|cabut|off)\w*\b|\bjangan\b")
_NUM = re.compile(r"(-?\d+(?:[.,]\d+)?)")

_YT = re.compile(r"\bsubtitle\w*\b|\bsubtitel\b|\bcaption\w*\b|\bteks\s+(?:youtube|yt)\b|\b(?:youtube|yt)\b.*\blirik\b|\blirik\b.*\b(?:youtube|yt)\b")
_ASR = re.compile(r"\b(?:pengenalan suara|pengenal suara|kenali suara|mengenali suara|kenalin suara|dengarkan lagu|mendengarkan lagu|"
                  r"transkripsi|whisper|lirik otomatis|lirik sendiri|bikin lirik sendiri|buat lirik sendiri)\b")
_LYRIC = re.compile(r"\blirik\b(?!\s+layar)")
_THEME = re.compile(r"\btema\b|\bwarna\b.*\b(?:jendela|pengaturan|tampilan)\b")
THEME_ALIAS = {"Bambu": ("bambu", "hijau"), "Sakura": ("sakura", "pink", "merah muda", "jambu"), "Langit": ("langit", "biru"),
               "Jeruk": ("jeruk", "oranye", "jingga"), "Lavender": ("lavender", "ungu")}
_UIW = re.compile(r"\bmode\b|\bwarna\b.*\bmaskot\b|\btema\b|\btampilan\b|\bantarmuka\b|\bui\b|\bux\b|\bjendela\b|\baplikasi\b|\bsudut\b")
_AUTO = re.compile(r"\bautostart\b|\bjalan otomatis\b|\b(?:otomatis|auto)\b.*\b(?:windows|nyala|booting|startup|start)\b|\bstartup\b")
_PREFS = [
    ("activity_reactions", re.compile(r"\breaksi\b.*\b(?:jam|aktivitas)\b|\bmenyapa\b|\bsapaan\b|\bingatkan istirahat\b")),
    ("mood_chatter", re.compile(r"\bceloteh\w*|\bngoceh\b|\bbicara sendiri\b|\bmood chatter\b|\bngomong sendiri\b")),
    ("temper_refuse", re.compile(r"\b(?:menolak|ogah)\b.*\b(?:perintah|gerak)\b|\bmenolak perintah\b")),
    ("temper_enabled", re.compile(r"\b(?:fitur|mode|sifat)?\s*(?:ngambek|baper|kesal)\b")),
]
_LEVEL = re.compile(r"\b(?:tingkat|level)\b.*\b(?:baper|ngambek|kesal)\w*\b|\b(?:baper|ngambek)\w*\b.*\b(?:sabar|normal|baperan)\b")
_LEVEL_WORD = {"sabar": 1, "normal": 2, "baperan": 3, "1": 1, "2": 2, "3": 3}
_WATCH = re.compile(r"\b(?:pengamat|(?:lihat|intip|lirik|melirik|pantau)\w*\s+layar\w*|layar)\b")
_CHAOS_MODE = [("type", r"\bmengetik\b|\bketik\b"), ("folder", r"\bfolder\b"), ("draw", r"\bmenggambar\b|\bgambar\b"),
               ("scroll", r"\bmenggulir\b|\bscroll\b|\bgulir\b"), ("cursor", r"\bkursor\b"), ("shake", r"\bgoyang\w*|\bshake\b"),
               ("overlay", r"\bmencoret\b|\bcoret\w*|\boverlay\b")]
_CHAOS_CTX = re.compile(r"\bmengacau\b|\bngacau\b|\busil\b|\biseng\b|\baksi\b|\bmode\b")
_VIS_NAME = re.compile(r"\b(bobo|kiko|keduanya|semua maskot|semua|maskot|dirimu|kalian)\b")
_VIS_ON = re.compile(r"\b(?:tampilkan|munculkan|munculin|keluar|muncul)\b")
_VIS_OFF = re.compile(r"\b(?:sembunyikan|sembunyi|hilangkan|hilang|pergi dulu)\b")
_RESET = re.compile(r"\b(?:atur ulang|reset|ulangi|setel ulang)\b.*\b(?:suasana hati|mood|kedekatan|ikatan)\b")
_FORGET = re.compile(r"\b(?:lupakan|hapus|bersihkan|kosongkan)\b.*\b(?:ingatan\w*|catatan\w*|yang kamu ingat)\b")
_WIDGETS_ALL = [("collapse", r"\b(?:ciutkan|rapikan|lipat)\b"), ("expand", r"\b(?:bentangkan|lebarkan|buka lipatan)\b"), ("close", r"\b(?:tutup|hilangkan)\b")]
_CAM = re.compile(r"\bkamera\b|\bvideo\b|\bwajah\w*\b|\bgestur\b|\bstiker\b|\bprofil\b")
_FACE_ITEMS = [("telinga_panda", r"\btelinga\b"), ("topi_pesta", r"\btopi\b"), ("mahkota", r"\bmahkota\b|\bcrown\b"),
               ("kacamata_hitam", r"\bkacamata\s+(?:hitam|gelap|item)\b"), ("kacamata", r"\bkaca\s?mata\b"), ("hidung_badut", r"\bhidung\b|\bbadut\b")]
_GESTURES = [("telunjuk", r"\btelunjuk\b"), ("jempol", r"\bjempol\b"), ("damai", r"\bdamai\b|\bpeace\b"), ("telapak", r"\btelapak\b"),
             ("ok", r"\bok\b|\bokay\b"), ("rock", r"\brock\b|\bmetal\b"), ("kepal", r"\bkepal\w*\b")]
_EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐❤‼⁉✅❓❗][️]?")
_CORNERS = [("kiri atas", r"\bkiri atas\b"), ("kanan atas", r"\bkanan atas\b"), ("kiri bawah", r"\bkiri bawah\b"), ("kanan bawah", r"\bkanan bawah\b")]


def fx_style_word(clean):
    """Ada kata gaya (karaoke/asap/melintas/mulut)? Dipakai agar 'gaya lirik karaoke' tidak dikira perintah warna dsb."""
    return any(re.search(r"\b" + a + r"\b", clean) for al in fx.STYLE_ALIAS.values() for a in al)


def _first(table, clean):
    for key, rx in table:
        if re.search(rx, clean):
            return key
    return None


def _seconds(clean):
    """'2 detik' -> 2000 ms ; '500 ms' -> 500."""
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(ms|milidetik|detik|dtk|s)\b", clean)
    if not m:
        return None
    v = float(m.group(1).replace(",", "."))
    return int(round(v if m.group(2) in ("ms", "milidetik") else v * 1000))


def _onoff(clean):
    """True / False / None. 'off' menang bila keduanya ada (mis. 'jangan tampilkan')."""
    off, on = bool(_OFF.search(clean)), bool(_ON.search(clean))
    if off:
        return False
    return True if on else None


_ASSIST = re.compile(r"\bmode\s+asisten\b|\basisten\s+mode\b")


_MAN_TEXT = re.compile(r"^\s*(?:tolong\s+)?(?:pakai(?:kan)?|pasang(?:kan)?|set|simpan|ganti|tempel)\s+lirik(?:\s+manual)?(?:\s+(?:ini|berikut))?(?:\s+(?:untuk|buat)\s+lagu\s+(?:ini|yang\s+(?:lagi|sedang)\s+\w+))?\s*[:\n]\s*(.{3,})$", re.I | re.S)
_MAN_TEXT2 = re.compile(r"^\s*lirik\s+manual\s*[:\n]\s*(.{3,})$", re.I | re.S)
_MAN_FILE = re.compile(r"^\s*(?:tolong\s+)?(?:pakai(?:kan)?|pasang(?:kan)?|ambil|muat|buka)\s+lirik(?:\s+manual)?\s+(?:dari\s+)?(?:file|berkas)\s*[:]?\s*(.+?\.(?:lrc|txt))[\x22\x27]?\s*$", re.I)


def _manual_pre(raw):
    """Lirik manual: teks lirik boleh panjang (melewati batas kata biasa), jadi dicek sebelum penyaringan umum."""
    m = _MAN_FILE.match(raw)
    if m:
        return ("lyrics.manualfile", m.group(1).strip().strip('"\''))
    m = _MAN_TEXT.match(raw) or _MAN_TEXT2.match(raw)
    if m:
        return ("lyrics.manual", m.group(1).strip())
    return None


def parse_setting_command(text):
    raw = (text or "").strip()
    pre = _manual_pre(raw) if raw else None
    if pre:
        return pre
    if not raw:
        return None
    low = raw.lower()
    clean = re.sub(r"[^\w\s]", " ", low)
    clean = re.sub(r"\s+", " ", clean).strip()
    words = clean.split()
    if not words or len(words) > _MAX_WORDS or _BLOCK.intersection(words):
        return None
    question = raw.rstrip().endswith("?")
    polite = bool(_POLITE.match(clean))

    # ----- bantuan, ringkasan, kunci API (boleh berbentuk pertanyaan)
    if re.search(r"\b(?:apa saja|apa yang)\b.*\b(?:bisa|dapat)\b.*\b(?:diatur|atur)\b.*\b(?:chat|perintah|ngobrol)\b|\bbantuan pengaturan\b|\bperintah pengaturan\b|\bdaftar perintah\b", clean):
        return ("help", None)
    if re.search(r"\b(?:apa saja|lihat|tampilkan|sebutkan|cek|ringkasan|status)\b.*\bpengaturan\w*\b|\bpengaturan\w*\b.*\b(?:sekarang|saat ini|apa saja)\b", clean) \
            and not re.search(r"\b(?:buka|bukakan)\b", clean):
        return ("describe", None)
    if re.search(r"\b(?:ganti|ubah|masukkan|isi|atur|set|update)\b.*\b(?:api key|kunci api|apikey)\b", clean):
        return ("apikey", None)
    if question and not polite:
        if _ASSIST.search(clean):
            return ("assist.status", None)
        if _YT.search(clean) and re.search(r"\b(?:status|apa|ada|sudah|sekarang|aktif)\b", clean):
            return ("yt.status", None)
        if _ASR.search(clean) and re.search(r"\b(?:status|apa|ada|sudah|sekarang|aktif)\b", clean):
            return ("asr.status", None)
        if _LYRIC.search(clean) and re.search(r"\b(?:status|apa|ada|sudah|sekarang)\b", clean):
            return ("lyrics.status", None)
        return None

    # ----- mode asisten
    if _ASSIST.search(clean):
        if re.search(r"\b(?:setuju|menyetujui|persetujuan)\b", clean) and not _OFF.search(clean):
            return ("assist.consent", None)
        if re.search(r"\b(?:konfirmasi|tanya dulu|bertanya dulu|izin dulu|langsung buka)\b", clean):
            direct = re.search(r"\b(?:tanpa|jangan|tidak perlu|langsung)\b", clean)
            return ("assist.confirm", not bool(direct))
        v = _onoff(clean)
        return ("assist.on" if v else "assist.off", None) if v is not None else ("assist.status", None)

    # ----- subtitle YouTube (cadangan lirik)
    if _YT.search(clean) and not _CAM.search(clean):
        if re.search(r"\b(?:pasang|install|instal|unduh)\b.*\b(?:paket|modul|pustaka)\b|\b(?:paket|modul)\b.*\b(?:pasang|install|instal)\b", clean):
            return ("yt.install", None)
        if re.search(r"\bstatus\b", clean):
            return ("yt.status", None)
        v = _onoff(clean)
        if v is not None:
            return ("yt.on" if v else "yt.off", None)
        return ("yt.status", None)

    # ----- pengenalan suara lokal (cadangan lirik)
    if _ASR.search(clean) and not re.search(r"\b(?:posisi|letak|warna|huruf|font|tampilan)\b", clean):
        if re.search(r"\b(?:pasang|install|instal|unduh)\b.*\b(?:paket|modul|pustaka)\b|\b(?:paket|modul)\b.*\b(?:pasang|install|instal)\b", clean):
            return ("asr.install", None)
        if re.search(r"\b(?:setuju|menyetujui|persetujuan)\b", clean) and not _OFF.search(clean):
            return ("asr.consent", None)
        if re.search(r"\bstatus\b", clean):
            return ("asr.status", None)
        mdl = next((m for m in asr_logic.MODELS if re.search(r"\b" + m + r"\b", clean)), None)
        if mdl and re.search(r"\b(?:model|pakai|ganti|ubah|pilih)\b", clean) and not _OFF.search(clean):
            return ("asr.model", mdl)
        lang = asr_logic.lang_from_text(clean)
        if lang and re.search(r"\bbahasa\b|\blagu\b", clean) and not _OFF.search(clean):
            return ("asr.lang", lang)
        if re.search(r"\bselalu\b|\bterus\b", clean) and not _OFF.search(clean):
            return ("asr.always", True)
        if re.search(r"\b(?:hanya|cuma|kalau|jika|bila|saat)\b.*\b(?:tidak ada|nggak ada|gak ada|kosong|tak ada)\b", clean):
            return ("asr.always", False)
        v = _onoff(clean)
        if v is None and re.search(r"\b(?:buat|bikin|buatkan|bikinkan)\b", clean):
            v = True
        if v is not None:
            return ("asr.on" if v else "asr.off", None)
        return ("asr.status", None)

    # ----- lirik
    if _LYRIC.search(clean) or re.search(r"\b(?:winsdk|winrt)\b|\bposisi lagu\b", clean):
        if re.search(r"\b(?:winsdk|winrt)\b|\bposisi lagu\b", clean):
            return ("install.winsdk", None)
        if re.search(r"\bmanual\b", clean):
            if re.search(r"\b(?:hapus|buang|batalkan|lepas|reset|copot)\b", clean):
                return ("lyrics.manualdel", None)
            return ("lyrics.manualinfo", None)
        if re.search(r"\bcache\b|\bsimpanan\b", clean) and re.search(r"\b(?:hapus|kosongkan|bersihkan)\b", clean):
            return ("lyrics.clear", None)
        if re.search(r"\b(?:uji|tes|test|coba|contoh|pratinjau)\b", clean):
            return ("lyrics.test", None)
        if re.search(r"\bstatus\b", clean):
            return ("lyrics.status", None)
        # posisi & tampilan huruf (dicek sebelum gaya agar "lirik di bawah" tidak dikira gaya)
        if re.search(r"\b(?:reset|atur ulang|kembalikan|balikin|setel ulang)\b.*\b(?:tampilan|posisi|huruf|font)\b", clean):
            return ("lyrics.resetlook", None)
        m = re.search(r"\b(?:jarak|margin|tepi layar)\b\D{0,20}(\d{1,3})\b", clean)
        if m:
            return ("lyrics.margin", int(m.group(1)))
        if re.search(r"\b(?:garis|tepi|outline|pinggir)\b", clean) and not re.search(r"\btepi layar\b", clean):
            n = re.search(r"\b(\d{1,2})\b", clean)
            if n:
                return ("lyrics.outline", int(n.group(1)))
            if re.search(r"\b(?:tanpa|hilangkan|matikan|hapus|nol)\b", clean):
                return ("lyrics.outline", 0)
            if re.search(r"\b(?:tebal|tebalkan|besar)\b", clean):
                return ("lyrics.outline", 8)
            if re.search(r"\b(?:tipis|kecil)\b", clean):
                return ("lyrics.outline", 2)
            return ("lyrics.outline", 5)
        if re.search(r"\b(?:transparan\w*|kepekatan|pudar|samar|buram|opacity)\b", clean):
            n = re.search(r"\b(\d{2,3})\b", clean)
            if n:
                return ("lyrics.opacity", int(n.group(1)))
            if re.search(r"\b(?:tidak|jangan|tanpa|solid|jelas)\b", clean):
                return ("lyrics.opacity", 100)
            return ("lyrics.opacity", 60)
        if re.search(r"\b(?:latar|kotak|background)\b", clean):
            v = _onoff(clean)
            return ("lyrics.bg", True if v is None else v)
        if re.search(r"\btebal\b", clean) and re.search(r"\b(?:huruf|font|tulisan|teks)\b", clean):
            return ("lyrics.bold", not re.search(r"\b(?:tidak|jangan|bukan|normal|matikan)\b", clean))
        fnt = lk.font_from_words(clean)
        if fnt and re.search(r"\b(?:huruf|font|tulisan|jenis)\b", clean):
            return ("lyrics.font", fnt)
        col = lk.color_from_words(clean)
        if col and (re.search(r"\bwarna\b", clean) or re.search(r"\b(?:ganti|ubah|jadi|pakai|buat)\b", clean)) and not fx_style_word(clean):
            return ("lyrics.color", col)
        pos = fx.pos_from_words(clean)
        if pos and (pos != "otomatis" or re.search(r"\b(?:posisi|letak|tempat)\b", clean)) \
                and not re.search(r"\b(?:telat|terlambat|lambat|cepat|kecepetan|ketinggalan|detik|dtk|ms)\b", clean):
            return ("lyrics.pos", pos)
        style = None
        for name, aliases in fx.STYLE_ALIAS.items():
            if any(re.search(r"\b" + a + r"\b", clean) for a in aliases):
                style = name
                break
        if style and not _OFF.search(clean) or (style and re.search(r"\b(?:gaya|mode|style|tampilan)\b", clean)):
            return ("lyrics.style", style)
        if re.search(r"\b(?:ganti|ubah|tukar|lain)\b.*\b(?:gaya|mode|style|tampilan)\b|\b(?:gaya|mode|style|tampilan)\b.*\b(?:lain|berikutnya|selanjutnya)\b", clean):
            return ("lyrics.cycle", None)
        m = re.search(r"\b(?:ukuran|besar|huruf|font)\b\w*\D{0,20}(\d{2})\b|\b(\d{2})\s*(?:pt|poin)\b", clean)
        if m and re.search(r"\b(?:ukuran|huruf|font|besar)\b", clean):
            return ("lyrics.size", int(m.group(1) or m.group(2)))
        if re.search(r"\b(?:besarkan|membesar|lebih besar|gedein|gedekan|terlalu kecil|kekecilan|perbesar)\b", clean):
            return ("lyrics.resize", +3)
        if re.search(r"\b(?:kecilkan|mengecil|lebih kecil|kecilin|terlalu besar|kebesaran|perkecil)\b", clean):
            return ("lyrics.resize", -3)
        ms = _seconds(clean)
        late = re.search(r"\b(?:telat|lambat|terlambat|ketinggalan|belakang|majukan|dimajukan|percepat|lebih cepat)\b", clean)
        early = re.search(r"\b(?:kecepetan|kecepatan|terlalu cepat|kecepatan|duluan|mundurkan|dimundurkan|perlambat|lebih lambat|kecepatan)\b", clean)
        if re.search(r"\b(?:reset|normal|atur ulang)\b.*\b(?:waktu|geser|sinkron)\b|\b(?:waktu|geser|sinkron)\b.*\b(?:reset|normal|atur ulang)\b", clean):
            return ("lyrics.offset", 0)
        if late and not early:
            return ("lyrics.shift", +(ms or 500))
        if early:
            return ("lyrics.shift", -(ms or 500))
        v = _onoff(clean)
        if v is not None:
            return ("lyrics.on" if v else "lyrics.off", None)
        return None

    # ----- cara bergerak: boleh melayang / hanya berjalan di bawah (bukan perintah gerak sekali jalan seperti "bobo terbang")
    if not _LYRIC.search(clean) and not _CAM.search(clean):
        fv = float_mode.parse(clean)
        if fv is not None:
            return ("float.on" if fv else "float.off", None)

    # ----- tema tampilan (bentuk, huruf, suasana) — berlaku untuk semua jendela
    if not _CAM.search(clean) and not _LYRIC.search(clean) and _UIW.search(clean):
        if re.search(r"\bikuti\b.*\bmaskot\b|\bwarna\b.*\b(?:masing|tiap|sesuai|ke|kembali)\b.*\bmaskot\b|\bmaskot\b.*\bwarna\b.*\b(?:masing|tiap)\b", clean):
            return ("ui.maskot", None)
        if re.search(r"\b(?:reset|atur ulang|kembalikan|balikin|setel ulang)\b", clean):
            return ("ui.reset", None)
        m = re.search(r"\b(?:sudut|lengkung\w*)\b", clean)
        if m:
            r = ("kotak" if re.search(r"\b(?:kotak|tajam|lancip|siku)\b", clean) else "bulat" if re.search(r"\b(?:bulat|melengkung|membulat)\b", clean)
                 else "sedang" if re.search(r"\b(?:sedang|agak)\b", clean) else "tema" if re.search(r"\b(?:tema|bawaan|semula|asli)\b", clean) else None)
            if r:
                return ("ui.round", r)
        if re.search(r"\b(?:huruf|font|tulisan)\b", clean):
            if re.search(r"\b(?:ikuti tema|sesuai tema|bawaan|semula)\b", clean):
                return ("ui.font", "tema")
            fnt = lk.font_from_words(clean)
            if fnt:
                return ("ui.font", fnt)
        d = ("lega" if re.search(r"\b(?:lega|renggang|longgar)\b", clean) else "padat" if re.search(r"\b(?:padat|rapat|ringkas)\b", clean)
             else "normal" if re.search(r"\b(?:normal)\b", clean) and re.search(r"\b(?:kerapatan|jarak|tampilan)\b", clean) else None)
        if d:
            return ("ui.density", d)
        if re.search(r"\b(?:teks|tulisan|huruf|font)\b", clean) and re.search(r"\b(?:ukuran|besar|kecil|perbesar|kecilkan|besarkan)\b", clean):
            n = re.search(r"([+-]?\d)\b", clean)
            if n and re.search(r"\bukuran\b", clean):
                return ("ui.size", int(n.group(1)))
            if re.search(r"\b(?:kecilkan|perkecil|lebih kecil|mengecil)\b", clean):
                return ("ui.bump", -1)
            return ("ui.bump", 1)
        st = ut.style_from_words(clean)
        if st and re.search(r"\b(?:tema|tampilan|gaya|ganti|ubah|pakai|jadi|mode|aktifkan|nyalakan)\b", clean):
            return ("ui.style", st)
        if re.search(r"\btema\b", clean) and re.search(r"\b(?:ganti|ubah|tukar|acak|lain|berikutnya|selanjutnya)\b", clean) \
                and not any(re.search(r"\b" + a + r"\b", clean) for al in THEME_ALIAS.values() for a in al):
            return ("ui.cycle", None)

    # ----- tema jendela pengaturan
    if _THEME.search(clean):
        for name, aliases in THEME_ALIAS.items():
            if any(re.search(r"\b" + a + r"\b", clean) for a in aliases):
                return ("theme", name)
        if re.search(r"\b(?:ganti|ubah|tukar|acak|lain)\b", clean):
            return ("theme.cycle", None)
        return None

    # ----- kamera (stiker, profil, aksesori wajah, maskot di video)
    if _CAM.search(clean):
        r = _parse_camera(raw, clean)
        if r:
            return r

    # ----- pengamat layar (menyala/persetujuan/angka; mematikan ditangani life_commands)
    if _WATCH.search(clean) and re.search(r"\bpengamat\b|\blayar\b", clean):
        if re.search(r"\bsetuju\b", clean) or re.search(r"\b(?:saya|aku)\s+(?:izinkan|setuju)\b", clean):
            return ("watch.consent", None)
        m = re.search(r"(?:tiap|setiap|per|sekitar|jeda|setelah)\s*(\d{1,3})\s*menit", clean)
        if m:
            return ("watch.minutes", int(m.group(1)))
        m = re.search(r"(?:batas|maksimal|maks|paling banyak)\D{0,24}(\d{1,3})\s*(?:kali|x|lirikan)?", clean)
        if m:
            return ("watch.cap", int(m.group(1)))
        if _onoff(clean) is True and not _OFF.search(clean):
            return ("watch.on", None)

    # ----- mode mengacau: jenis aksi & jeda (menyalakan/mematikan keseluruhan ditangani life_commands)
    if _CHAOS_CTX.search(clean):
        m = re.search(r"(\d{2,4})\s*(?:-|sampai|hingga|s/d|ke)\s*(\d{2,4})\s*(detik|dtk|menit)?", low)
        if m and re.search(r"\bjeda\b|\btiap\b|\bsetiap\b|\binterval\b", clean):
            lo, hi, unit = int(m.group(1)), int(m.group(2)), m.group(3)
            k = 60 if unit == "menit" else 1
            return ("chaos.interval", (lo * k, hi * k))
        m = re.search(r"\b(?:jeda|interval|tiap|setiap)\D{0,12}(\d{1,3})\s*(detik|dtk|menit)\b", clean)
        if m and re.search(r"\bmengacau\b|\bngacau\b|\busil\b|\biseng\b|\baksi\b", clean):
            n = int(m.group(1)) * (60 if m.group(2) == "menit" else 1)
            return ("chaos.interval", (n, n * 2))
        mode = _first(_CHAOS_MODE, clean)
        v = _onoff(clean)
        if mode and v is not None:
            return ("chaos.mode", (mode, v))

    # ----- tampil/sembunyi maskot, reset suasana hati, lupakan ingatan, widget massal
    if _RESET.search(clean):
        m = _VIS_NAME.search(clean)
        return ("reset.mood", (m.group(1) if m and m.group(1) in ("bobo", "kiko") else "all"))
    if _FORGET.search(clean):
        return ("forget", None)
    if re.search(r"\bsemua widget\b|\bwidget semua\b|\bsemuanya widget\b", clean):
        w = _first(_WIDGETS_ALL, clean)
        if w:
            return ("widgets.all", w)
    m = _VIS_NAME.search(clean)
    if m and not re.search(r"\b(?:video|kamera|lirik|widget)\b", clean):
        on = bool(_VIS_ON.search(clean))
        off = bool(_VIS_OFF.search(clean))
        if on != off:
            who = m.group(1)
            return ("visible", ("all" if who in ("keduanya", "semua maskot", "semua", "maskot", "kalian") else who, on))

    # ----- kebiasaan & perasaan
    if _AUTO.search(clean):
        v = _onoff(clean)
        if v is not None:
            return ("autostart", v)
    if _LEVEL.search(clean):
        for w, n in _LEVEL_WORD.items():
            if re.search(r"\b" + w + r"\b", clean):
                return ("temper.level", n)
    for key, rx in _PREFS:
        if rx.search(clean):
            v = _onoff(clean)
            if v is None:
                continue
            if key == "temper_enabled" and re.search(r"\bjangan\b", clean) and not re.search(r"\b(?:fitur|mode|sifat)\b", clean):
                continue                                   # "jangan ngambek" = minta maaf/bujuk (ditangani life_commands)
            return ("pref", (key, v))
    return None


def _parse_camera(raw, clean):
    low = raw.lower()
    # profil
    m = re.search(r"\bprofil\b\s*(?:nomor\s*)?(\w+)?", clean)
    if m:
        mr = re.search(r"\b(?:ganti|ubah|namai|beri)\s*nama\s*profil\s*(\d)\s*(?:jadi|menjadi|ke|:)?\s*(.+)$", clean)
        if mr and mr.group(2).strip():
            return ("cam.profile_name", (int(mr.group(1)) - 1, mr.group(2).strip().title()))
        if re.search(r"\b(?:ganti|pakai|pindah|pilih|gunakan|aktifkan|nyalakan|ke|jadi|mode|set)\b", clean) or m.group(1):
            tok = m.group(1) or ""
            if tok in ("kamera", "aktif", "yang"):
                tok = ""
            return ("cam.profile", tok) if tok else ("cam.profile", "next")
    # kontrol dasar kamera
    if re.search(r"\b(?:pasang|install|instal)\b.*\bpaket\b.*\bkamera\b|\bpaket kamera\b", clean):
        return ("cam.install", None)
    if re.search(r"\b(?:unduh|download|ambil)\b.*\bmodel\b", clean):
        return ("cam.model", None)
    if re.search(r"\b(?:hentikan|stop|matikan|tutup)\b.*\bkamera\b.*\b(?:total|sepenuhnya|sepenuh|semua)\b|\b(?:tutup)\b.*\bkamera\b", clean):
        return ("cam.stop", None)
    if re.search(r"\b(?:nyalakan|aktifkan|hidupkan|mulai|jalankan|buka)\b.*\bkamera\b", clean) and not re.search(r"\befek\b", clean):
        return ("cam.start", None)
    if re.search(r"\b(?:nyalakan|aktifkan|hidupkan)\b.*\befek\b|\befek\b.*\b(?:on|nyala|aktif)\b", clean):
        return ("cam.fx_on", None)
    # aksesori wajah
    face_ctx = re.search(r"\bwajah\w*\b|\bkamera\b|\bvideo\b|\bdi video\b", clean)
    item = _first(_FACE_ITEMS, clean)
    if face_ctx and (item or re.search(r"\baksesori\b|\baksesoris\b", clean)):
        v = _onoff(clean)
        if re.search(r"\b(?:lepas|copot|hapus|matikan|nonaktifkan|hilangkan)\b", clean) and not item:
            return ("cam.face", False)
        if item and v is not None:
            return ("cam.face_item", (item, v))
        if v is not None and not item:
            return ("cam.face", v)
    # maskot di video
    if re.search(r"\b(?:bobo|kiko|maskot|keduanya)\b", clean) and re.search(r"\bvideo\b|\bpojok\b|\bkamera\b", clean):
        c = _first(_CORNERS, clean)
        if c:
            return ("cam.buddy_corner", c)
        m = re.search(r"\b(?:ukuran|besar)\w*\D{0,15}(\d{1,2})\b", clean)
        if m:
            return ("cam.buddy_size", int(m.group(1)))
        if re.search(r"\b(?:keduanya|berdua|bobo dan kiko|bobo kiko)\b", clean):
            return ("cam.buddy_who", "keduanya")
        if re.search(r"\b(?:hanya|cuma|saja)\b", clean) or re.search(r"\b(?:ganti|jadi|pindah)\b", clean):
            if re.search(r"\bbobo\b", clean) and not re.search(r"\bkiko\b", clean):
                return ("cam.buddy_who", "bobo")
            if re.search(r"\bkiko\b", clean) and not re.search(r"\bbobo\b", clean):
                return ("cam.buddy_who", "kiko")
        v = _onoff(clean)
        if v is not None:
            return ("cam.buddy", v)
    # stiker per gestur
    g = _first(_GESTURES, clean)
    if g and re.search(r"\b(?:stiker|gestur|gerakan)\b", clean):
        e = _EMOJI.search(raw)
        if e and re.search(r"\b(?:jadi|ke|menjadi|dengan|ganti|ubah)\b", clean):
            return ("cam.gesture_sticker", (g, e.group(0)))
        v = _onoff(clean)
        if v is not None:
            return ("cam.gesture_on", (g, v))
    return None
