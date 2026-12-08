"""Pengaturan umum aplikasi (murni Python): disimpan di app_settings.json. Galat baca/tulis tidak pernah membuat aplikasi error."""
import json
import os

DEFAULTS = {
    "activity_reactions": True,    # maskot bereaksi pada jam/aktivitas (menyapa saat kembali, ingatkan istirahat, mengantuk malam)
    "mood_chatter": True,          # celotehan spontan sesuai suasana hati
    "temper_enabled": True,        # maskot bisa kesal/ngambek kalau lama dicuekin
    "temper_refuse": True,         # saat marah, kadang menolak perintah gerak (maks 2x berturut-turut)
    "temper_level": 2,             # 1 Sabar, 2 Normal, 3 Baperan
    "watch_enabled": False,        # pengamat layar (kirim screenshot berkala ke API) — default MATI, perlu persetujuan
    "watch_consent": False,        # sudah menyetujui teks persetujuan pengamat
    "watch_minutes": 15,           # jeda rata-rata antar lirikan (menit)
    "watch_daily_cap": 24,         # batas lirikan per hari
    "lyrics_enabled": True,        # lirik melayang saat musik diputar (judul & artis dikirim ke lrclib.net untuk mencari lirik)
    "lyrics_style": "mulut",       # mulut | asap | karaoke | melintas
    "lyrics_size": 20,             # ukuran huruf (pt)
    "lyrics_offset": 0,            # geser waktu lirik (ms; + = lebih cepat)
    "assistant_enabled": False,     # mode asisten (butuh persetujuan)
    "assistant_consent": False,
    "assistant_confirm_open": True, # tanya dulu sebelum membuka aplikasi/situs
    "mascot_float": True,          # True = maskot boleh melayang/berkeliling di layar; False = hanya berjalan di bawah
    "lyrics_pos": "otomatis",      # otomatis | atas-kiri | atas | atas-kanan | kiri | tengah | kanan | bawah-kiri | bawah | bawah-kanan
    "lyrics_margin": 60,           # jarak dari tepi layar (px) untuk posisi pilihan
    "lyrics_font": "Segoe UI",     # jenis huruf lirik
    "lyrics_color": "otomatis",    # otomatis (warna maskot) | putih | kuning | pink | biru | hijau | oranye | ungu | merah | hitam
    "lyrics_outline": 5,           # tebal garis tepi huruf (0-10)
    "lyrics_opacity": 100,         # kepekatan lirik (30-100 %)
    "lyrics_bold": True,           # huruf tebal
    "lyrics_bg": False,            # latar kotak di belakang lirik (karaoke selalu punya)
    "yt_enabled": True,            # cadangan lirik dari subtitle YouTube (baca alamat tab browser lalu ambil subtitle video; bisa dimatikan)
    "asr_enabled": False,          # pengenalan suara lokal (Whisper) sebagai cadangan lirik — default MATI, perlu persetujuan
    "asr_consent": False,          # sudah menyetujui teks persetujuan pengenalan suara
    "asr_model": "small",          # tiny | base | small | medium
    "asr_lang": "auto",            # auto | id | en | ja | ko | ms | es | zh
    "asr_always": False,           # True = selalu dipakai saat lagu main; False = hanya bila lirik online tidak ada
    "ui_theme": "Bambu",           # warna aksen pilihan (dipakai jendela pengaturan; dipakai semua jendela bila ui_accent_mode = seragam)
    "ui_style": "kawaii",          # tema tampilan: kawaii | kaca | pixel | gelap | neon | kertas | aqua | retro | terminal | hutan
    "ui_accent_mode": "maskot",    # maskot (chat/widget pakai warna tiap maskot) | seragam (semua pakai ui_theme)
    "ui_round": "tema",            # tema | kotak | sedang | bulat
    "ui_font": "tema",             # tema | nama huruf
    "ui_density": "normal",        # normal | lega | padat
    "ui_size": 0,                  # penyesuaian ukuran teks (-2..4)
    "memory_days": 30,             # catatan lebih tua dihapus otomatis
}


class AppSettings:
    def __init__(self, path):
        self.path = path
        self.data = dict(DEFAULTS)
        try:
            with open(path, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                for k, v in d.items():
                    if k in DEFAULTS and isinstance(v, type(DEFAULTS[k])):
                        self.data[k] = v
        except Exception:
            pass

    def get(self, key):
        return self.data.get(key, DEFAULTS.get(key))

    def set(self, key, value):
        if key not in DEFAULTS or not isinstance(value, type(DEFAULTS[key])):
            return False
        self.data[key] = value
        return self.save()

    def save(self):
        try:
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=1)
            os.replace(tmp, self.path)
            return True
        except Exception:
            return False
