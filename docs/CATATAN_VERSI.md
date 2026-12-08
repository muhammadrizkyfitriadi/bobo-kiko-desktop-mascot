# Catatan versi & dokumentasi rinci (Desktop Mascot)

> Berkas ini adalah catatan lengkap per versi (v1–v33). Ringkasan dan cara pakai ada di [README](../README.md).

Dua mascot panda pixel orisinal (keduanya hitam-putih, bentuknya beda) yang muncul **bersamaan** di layar Windows, bergerak sendiri dan berinteraksi dengan kursor:

| | **Bobo** (panda bulat) | **Kiko** (panda ramping + pita merah muda) |
|---|---|---|
| Tampilan | badan bulat, bercak mata bulat | badan lebih ramping, bercak mata miring, pita di telinga kiri |
| Sifat | santai, pelan, sering tidur dan makan | hiperaktif, cepat, suka terbang dan main |
| Aksi khas | **berguling** seperti bola | **salto** (berputar penuh di udara) |
| Sering melakukan | jalan, duduk, makan bambu, menguap, celingak-celinguk, tidur | terbang, lari, menari, lompat, salto, melambai |
| Kursor dekat | penasaran, jarang mengikuti (45%) | langsung mengejar (85%), lebih lama |

## Menjalankan (Windows)

1. Pasang Python 3.10+ dari python.org (centang "Add Python to PATH").
2. Klik dua kali `run.bat`. Pertama kali ia memasang PySide6 otomatis, setelah itu langsung jalan.

Atau manual: `pip install -r requirements.txt` lalu `python main.py`.

## Perilaku (berlaku untuk keduanya, bobotnya beda)

Semua gerakan terjadi di tanah (atas taskbar) atau melayang di tengah layar. Tidak ada aksi memanjat tepi/atas layar.

| Interaksi / aksi | Hasil |
|---|---|
| Dibiarkan | memilih aksi acak sesuai `action_weights` karakter itu |
| Jalan / lari | berjalan santai atau berlari |
| Terbang | naik lurus melayang ke tengah layar, melayang, lalu turun atau melambai |
| Duduk, menari, melambai, makan bambu, menguap, celingak-celinguk | aksi di tempat |
| Lompat | menunduk, melompat dengan gravitasi, mendarat |
| Berguling (Bobo) / Salto (Kiko) | aksi khas masing-masing |
| Kursor mendekat | menoleh penasaran, lalu kadang mengikuti kursor (berlari kalau jauh) |
| Klik kiri | melompat kecil + gelembung ucapan |
| Klik 5x cepat (3 detik) | **ngambek** (pesan beda tiap karakter) |
| Seret | diangkat (pose panik), dilepas = jatuh, bisa dilempar |
| **Klik ganda** | membuka jendela **chat** dengan karakter itu |
| Klik kanan pada karakter | menu karakter itu: **Ngobrol...**, ikuti kursor, terbang, tidur, submenu **Aksi** (hanya aksi miliknya) |
| Ikon tray | satu submenu per karakter + **Keluar** (menutup semuanya) |

Hanya piksel karakter yang bisa diklik; area transparan tembus ke jendela di bawahnya.

## Widget desktop

Bobo dan Kiko membawa **widget** kecil yang bisa diseret ke mana saja di layar (seperti Rainmeter). Buka lewat klik kanan karakter, lalu **Widget**, atau lewat menu tray, atau lewat chat. Tiap widget punya warna sendiri, bisa disematkan "selalu di atas" (📌) atau dilepas (📍), dan ditutup dengan ✕. Posisi dan status terakhir diingat di `widgets_state.json`.

| Widget | Isi |
|---|---|
| 🗓 **Jam & Kalender** | jam detik, tanggal berbahasa Indonesia, kalender bulanan (◀ ▶, "Hari ini"); tanggal hari ini ditandai |
| 🌤 **Cuaca** | suhu, kondisi, kelembapan, angin dari Open-Meteo (gratis, tanpa API key). Klik nama kota untuk menggantinya (bawaan Makassar). Perlu internet |
| 💱 **Kurs Mata Uang** | konversi 16 mata uang (IDR, USD, EUR, JPY, SGD, MYR, GBP, ...). Ketik jumlah, pilih mata uang, tombol ⇄ untuk menukar arah. Kurs dari Exchange Rate API (gratis, tanpa key, update harian) dan disimpan supaya hemat permintaan. Perlu internet |
| 🎵 **Pemutar Musik** | pilih satu folder berisi mp3/wav/ogg/flac/m4a; putar, jeda, berikutnya, acak, ulang, volume, seek. **Saat musik menyala, mascot sering menari** |
| 🎛 **Pengendali Media** | kontrol **Spotify, YouTube (browser), VLC, atau pemutar apa pun** di komputermu: ⏮ ⏯ ⏭, volume naik/turun, mute. Menampilkan lagu yang sedang diputar dan mascot ikut menari saat ada musik jalan (selama widget ini terbuka) |
| 🍅 **Pomodoro** | fokus 25 menit / istirahat 5 menit (bisa diubah). Saat fase selesai, mascot bicara, melambai, dan terdengar bunyi |
| 💧 **Minum Air** | catat gelas per hari (1 gelas = 250 ml), target bisa diubah (bawaan 8), progres, riwayat kemarin dan rata-rata 7 hari. Mascot mengingatkan tiap 60 menit (bisa diatur atau dimatikan, tidak mengingatkan jam 22:00-07:00) dan merayakan saat target tercapai |
| 📊 **Monitor Sistem** | CPU, RAM, baterai (kalau ada), disk. Mascot ikut memperingatkan kalau CPU terus tinggi atau baterai hampir habis |
| 📝 **Catatan** | daftar tugas dengan centang; tersimpan; mascot menyemangati tiap tugas selesai |

**Lewat chat** (tanpa API, langsung jalan): `buka kalender`, `cek cuaca`, `putar musik`, `jeda musik`, `lagu berikutnya`, `mulai pomodoro`, `buka catatan`, `cek cpu`, `tutup cuaca`, dll.
**Kurs**: `kurs dolar`, `berapa 100 dolar ke rupiah`, `konversi 50 euro ke rupiah`, `1,5 juta rupiah dalam yen`, `100 ribu rupiah ke dolar`.
**Minum air**: `aku udah minum`, `sudah minum 2 gelas`, `catat minum`, `buka pencatat minum`.
**Media sistem** (khusus Windows): `jeda spotify`, `lanjutkan spotify`, `lagu spotify berikutnya`, `besarkan volume`, `kecilkan volume`, `mute`, `skip youtube`. Perintah umum seperti `jeda musik` / `lagu berikutnya` otomatis dikirim ke pemutar sistem kalau pemutar bawaan sedang diam.
**Pengingat**: `ingatkan aku istirahat 25 menit lagi`, `timer 10 menit`, `ingatkan aku sejam lagi makan siang`. Saat waktunya, kedua mascot memberi tahu.

Catatan Pengendali Media: tombolnya memakai tombol media Windows, jadi berlaku untuk pemutar yang sedang aktif. Judul lagu dibaca dari judul jendela (Spotify, tab **aktif** YouTube, VLC). Untuk info lagu yang akurat dari semua pemutar (termasuk tab latar belakang), jalankan `pip install winsdk` (opsional). "Jeda" hanya dikirim bila ada media yang terdeteksi sedang main, supaya tidak malah menyalakan musik.

Catatan: pengingat hanya hidup selama program berjalan. Pemutar musik memakai QtMultimedia bawaan PySide6; kalau tidak ada, widget musik menampilkan pesan.

## Tampilan (UI/UX)

- **Jendela chat** bergaya aplikasi pesan: gelembung kanan-kiri, avatar karakter, status (online / sedang berpikir dengan animasi titik), gelembung galat berwarna merah muda, scroll otomatis, dan **tombol cepat** (Layar, Lari, Menari, Sapa/Kejar teman) sekali klik. Ikon 🔑 untuk API key dan 🗑 untuk reset.
- **Warna aksen per karakter** lewat `accent` di `config.json` (Bobo hijau bambu `#8dbf7a`, Kiko merah muda `#ff8fb3`), dipakai di chat dan gelembung ucapan.
- **Gelembung ucapan** membungkus teks panjang (sampai 6 baris), tampil lebih lama untuk teks panjang, ada bayangan ala pixel art, dan muncul/hilang dengan fade.
- **Kursor tangan** saat mengarah ke karakter (tangan terbuka) dan saat menyeretnya (tangan menggenggam).
- **Menu klik kanan dan tray** diberi ikon emoji dan tema yang sama. Klik dua kali ikon tray (atau menu tray) untuk **menyembunyikan / menampilkan semua** karakter.
- Petunjuk singkat ("klik ganda untuk ngobrol...") muncul **sekali saja** saat pertama kali dijalankan (dicatat di `ui_state.json`; hapus file itu untuk melihatnya lagi).
- Semua warna ada di `theme.py` kalau mau diubah.

## Interaksi antar-mascot (Bobo ↔ Kiko)

Mascot tidak hanya bereaksi ke kursor, tapi juga saling menyadari satu sama lain. Sesekali mereka memulai sendiri:

| Interaksi | Yang terjadi |
|---|---|
| **Menyapa** | satu menghampiri yang lain, keduanya melambai dan saling membalas (kadang lanjut menari bareng) |
| **Menari / duduk bareng** | menghampiri lalu menari atau duduk berdampingan |
| **Kejar-kejaran** | yang satu mengejar yang lain; Kiko lebih cepat dari Bobo, jadi Bobo mudah tertangkap, sedangkan kalau Bobo yang mengejar biasanya kelelahan duluan |
| **Membangunkan** | menghampiri teman yang sedang tidur dan membangunkannya |
| **Ikut makan** | menghampiri teman yang sedang makan bambu dan ikut makan |

Kiko lebih sering memulai (`friend_chance` 0,12), Bobo lebih jarang (0,04); biasanya muncul beberapa menit sekali. Interaksi dibatalkan kalau salah satu diseret atau diberi perintah; klik biasa hanya memunculkan gelembung.

**Menyuruh lewat chat** (contoh): `kejar Bobo`, `ajak Kiko menari`, `duduk bareng Kiko`, `sapa Kiko`, `bangunkan Bobo`, atau `sapa Kiko lalu lari`. Lewat klik kanan: **Main dengan teman**.
Kalau teman sedang melayang atau sibuk, mascot menunggu (maks. ~36 detik) dan meminta temannya turun dulu.

Pengaturan di `config.json` tiap karakter: `friend_chance` (peluang per detik setelah jeda), `friend_cooldown` (detik jeda setelah interaksi),
`friend_weights` (bobot jenis interaksi) dan `social_lines` (dialog; `{friend}` diganti nama teman). Mascot ketiga yang kamu tambahkan di `characters/` otomatis ikut berinteraksi.

## Melihat layar desktop

Mascot bisa **melihat dan memahami layarmu** lewat model AI yang punya kemampuan gambar (bawaan `gpt-4o-mini` dan model Gemini flash keduanya bisa).

Cara memakainya:
- di jendela chat, ketik `lihat layarku`, `apa yang ada di layar?`, `baca layarku dan jelaskan errornya`, dll. atau
- klik tombol **Lihat layar** di jendela chat (tulis pertanyaannya dulu di kolom pesan kalau mau), atau
- klik kanan karakter, lalu **Lihat layarku**.

Contoh yang bisa ditanyakan: "ini error apa?", "rangkum halaman yang kubuka", "aku lagi ngerjain apa?", "tolong cek tulisan di slide ini".

Cara kerjanya dan privasi:
- Mascot **tidak memantau layar terus-menerus**. Layar hanya diambil **sekali saat kamu memintanya**.
- Sebelum pertama kali dikirim (setiap kali program dijalankan) muncul dialog persetujuan.
- Mascot dan jendela chat disembunyikan sepersekian detik agar tidak ikut terfoto. Kursor tidak ikut terfoto.
- Gambar hanya ada di memori (tidak disimpan ke disk), diperkecil ke lebar maks. 1280 px, lalu dikirim ke penyedia API-mu (OpenAI/Google) bersama pertanyaanmu. Gambar tidak masuk ke riwayat chat.
- Yang difoto adalah monitor tempat karakter itu berada. Tutup jendela yang berisi data rahasia sebelum meminta.
- Kalau muncul galat HTTP 400, kemungkinan model di `chat_settings.json` tidak mendukung gambar.

## Ngobrol dengan mascot (OpenAI atau Google Gemini)

Klik ganda karakter (atau klik kanan lalu **Ngobrol...**) untuk membuka jendela chat. Setiap karakter punya
kepribadian sendiri (`persona` di config-nya) dan riwayat percakapan sendiri. Selama chat terbuka, mascot berhenti
berkeliaran, celingak-celinguk saat "berpikir", dan melompat kecil saat membalas (balasan singkat juga muncul di gelembung).

**Menyuruh mascot melakukan sesuatu** (ketik di jendela chat)

Dua jalur, bisa dicampur:

1. **Perintah singkat dikenali langsung di komputermu**: instan, gratis, dan jalan **tanpa API key**. Contoh:
   `lari`, `lompat dong`, `lari ke kanan`, `jalan ke kiri`, `menari`, `duduk`, `tidur`, `terbang`, `turun`, `diam`,
   `ikuti kursor`, `makan bambu`, `menguap`, `melambai`, `celingak-celinguk`, `salto` (Kiko), `berguling` (Bobo).
   Bisa berurutan: `lompat lalu lari lalu menari` atau `terbang lalu turun`.
2. **Kalimat bebas lewat AI**: mis. "tunjukkan kemampuan hebatmu". AI menambahkan tag `[aksi:jump]` di akhir balasannya;
   tag dijalankan lalu disembunyikan dari tampilan.

Pertanyaan, larangan, dan cerita ("kamu bisa lari?", "jangan lari", "aku suka lari pagi") **bukan** perintah dan dijawab AI saja.
Aksi yang tidak dimiliki karakter itu (mis. Bobo tidak punya salto) tidak dijalankan; AI menolaknya sesuai karakter.
Selama menjalankan perintah, mascot tidak terganggu kursor yang dekat (kursormu memang dekat saat mengetik).
Tiap karakter punya kalimat jawaban singkat sendiri (`command_ack` di config).

**Memasang API key** (jenis key dikenali otomatis dari awalannya)

- Key **OpenAI** diawali `sk-` (alamat `https://api.openai.com/v1`, model bawaan `gpt-4o-mini`, berbayar per pemakaian dengan saldo prabayar).
- Key **Google Gemini** dari aistudio.google.com diawali `AIza` atau `AQ.` (memakai endpoint kompatibel-OpenAI milik Google,
  `https://generativelanguage.googleapis.com/v1beta/openai/`, model bawaan `gemini-3.5-flash-lite` (ringan = balasan cepat; cadangan `gemini-3.8-flash`);
  paket gratisnya punya batas per menit/hari). Kalau muncul galat "model tidak ditemukan", ganti `model` di `chat_settings.json`
  dengan nama model yang ada di akunmu.
- Alamat dan model hanya diganti otomatis bila masih nilai bawaan; nilai kustom buatanmu tidak ditimpa.

1. Buat API key di platform.openai.com (OpenAI; akun API terpisah dari langganan ChatGPT) atau aistudio.google.com (Gemini).
2. Di jendela chat klik **API key...** lalu tempel key-nya (atau klik kanan ikon tray, **Pengaturan API key chat...**).
   Key disimpan sebagai teks biasa di `chat_settings.json` di samping `main.py` / `Mascot.exe`.
3. Alternatif: set variabel lingkungan `OPENAI_API_KEY` (menang atas file).

**Pengaturan lain** ada di `chat_settings.json` (contoh: `chat_settings.example.json`): `model` (bawaan `gpt-4o-mini`,
ganti sesuai model yang tersedia di akunmu), `base_url` (bawaan `https://api.openai.com/v1`; bisa diganti ke server lain
yang kompatibel dengan OpenAI), `history_limit` (jumlah pesan terakhir yang dikirim sebagai konteks; makin kecil makin hemat),
`timeout`.

**Penting**
- Jangan bagikan `chat_settings.json` atau mengirim folder projek ini ke orang lain setelah key terisi.
- Isi percakapan dikirim ke OpenAI. Mascot hanya mengobrol: tidak bisa mengontrol komputer atau membuka file.
- **Galat 429 ("kuota/saldo habis")** paling sering berarti akun API belum punya saldo. Langganan ChatGPT Plus tidak ikut berlaku
  untuk API: isi saldo prabayar di platform.openai.com (Settings > Billing), lalu coba lagi. Pastikan juga key-nya dibuat di
  organisasi/proyek yang saldonya terisi.
- Galat server (5xx) dicoba ulang otomatis 2x; bila tetap gagal dan `fallback_model` terisi (Gemini: `gemini-3.8-flash`),
  model cadangan itu dicoba. Pesan galat selalu menyertakan kode HTTP dan alasan dari server supaya mudah ditelusuri.
- Kalau ada galat (key salah, kuota habis, koneksi putus), pesannya muncul di jendela chat dan pesan itu tidak ikut jadi konteks.
- Mengganti kepribadian: ubah `persona` dan `chat_greeting` di `characters/<nama>/config.json`.

**Kalau balasannya lambat atau gagal**: jalankan `python tools/test_chat.py` (di folder projek). Alat ini menunjukkan di tahap mana
koneksi bermasalah: DNS, sambung TCP per alamat (IPv4/IPv6), TLS, atau balasan API, beserta waktunya (API key tidak dicetak).
Program menyambung dengan IPv4 lebih dulu dan batas sambung 8 detik per alamat (`connect_timeout`), supaya jaringan dengan IPv6
yang macet tidak membuat chat menggantung. `timeout` (bawaan 60) adalah batas menunggu balasan setelah tersambung.

## Struktur folder

```
main.py                      logika mascot
chat_client.py               klien API (tanpa dependensi tambahan)
mascot_commands.py           pengenal perintah ("lari", "lompat", "kejar Kiko", ...)
interactions.py              interaksi antar-mascot (menyapa, kejar-kejaran, dll.)
deskwidgets.py / widget_manager.py / w_*.py   sistem widget desktop (jam, cuaca, musik, ...)
widget_core.py, calendar_logic.py, weather.py, timer_logic.py, playlist.py, sysstats.py, notes_logic.py, reminders.py, widget_commands.py   logika murni widget
theme.py                     warna dan gaya (QSS) jendela chat, menu, dialog
screen_capture.py            tangkap layar untuk fitur "lihat layar"
chat_window.py               jendela chat
chat_settings.example.json   contoh pengaturan (salin jadi chat_settings.json)
characters/
  bobo/  config.json  sprites/<pose>_<nomor>.png
  kiko/  config.json  sprites/<pose>_<nomor>.png
tools/make_sprites.py
```

Program memuat **setiap sub-folder di `characters/`** sebagai satu karakter, jadi:

- **Menambah karakter ketiga**: salin folder `bobo` jadi `characters/nama_baru`, ganti sprite dan `config.json`-nya.
- **Menghapus satu karakter**: hapus foldernya (atau pindahkan keluar dari `characters/`).

## Mengganti sprite (misalnya dengan pixel art buatanmu / komisi)

Timpa file di `characters/<nama>/sprites/` dengan nama yang sama (nomor mulai dari 0). Ukuran bebas asal seragam
(bawaan 64x64, latar transparan). Karakter dianggap **menghadap kanan**; jika gambarmu menghadap kiri,
set `"sprites_face_right": false` di config karakter itu.

| Pose | Dipakai saat | Frame bawaan |
|---|---|---|
| `idle` (wajib) | diam | 4 |
| `walk` / `run` | berjalan / berlari | 4 / 4 |
| `float` | melayang / terbang | 4 |
| `curious` | kursor dekat | 2 |
| `drag` / `fall` / `land` | diseret / jatuh / mendarat | 2 / 2 / 1 |
| `click` | bereaksi saat diklik | 2 |
| `sleep` | tidur | 2 |
| `sit` | duduk (diam, kedip, lirik kiri/kanan) | 4 |
| `wave`, `dance` | melambai, menari | 4, 4 |
| `jump` | di udara saat lompat (0 = naik, 1 = turun) | 2 |
| `yawn`, `look`, `eat`, `pout` | menguap, celingak-celinguk, makan, ngambek | 3, 4, 4, 2 |
| `roll` | berguling (Bobo), 4 sudut putar | 4 |
| `flip` | salto (Kiko), satu putaran penuh selama di udara | 4 |

Pose yang tidak ada memakai `idle`, jadi cukup mulai dari beberapa pose saja. Jumlah frame bebas (1 atau lebih).
Membuat ulang sprite bawaan: `python tools/make_sprites.py` (butuh Pillow; bisa juga `... kiko` untuk satu karakter).

## Pengaturan per karakter (`characters/<nama>/config.json`)

Hanya isi yang ingin diubah; sisanya memakai nilai bawaan. Kecepatan dan lompat ditulis untuk `scale` 3 dan
otomatis disesuaikan dengan `scale` yang kamu pakai, jadi gerakan tetap proporsional di ukuran berapa pun.
`name`, `scale` (pembesaran; bawaan 1 = 64x64 piksel, 3 = 192x192), `walk_speed`, `run_speed`, `roll_speed`, `fly_speed`, `follow_speed`, `jump_speed`,
`near_distance` (jarak kursor dianggap dekat), `follow_seconds`, `follow_chance`, `interaction_cooldown`,
`idle_min/max`, `hover_min/max`, `sleep_min/max`, `pout_clicks`,
**`action_weights`** (seberapa sering tiap aksi; 0 = tidak pernah dan hilang dari menu),
`pose_fps`, `persona` + `chat_greeting` (kepribadian chat), `command_ack` (jawaban saat diberi perintah), dan semua kalimat gelembung (`click_messages`, `state_messages`, `pout_message`, dll.).

## Membuat .exe

Jalankan `build_exe.bat` di Windows. Hasil di `dist/`: `Mascot.exe` + folder `characters/`
(sprite dan config sengaja di luar .exe supaya bisa diganti).

## Struktur kode

- `main.py` - `Mascot` adalah state machine: `idle, walk, run, roll, fly, hover, follow, curious, sleep, react, drag, fall, land, jump, flip, sit, wave, dance, eat, yawn, look, pout`. Satu objek `Mascot` per karakter.
- `mascot_commands.py` - pengenal perintah Indonesia + tag aksi AI (murni Python, mudah diuji/ditambah kata kuncinya di `_PATTERNS`). `chat_client.py` - request `POST {base_url}/chat/completions`; tidak bergantung pada Qt. `chat_window.py` - UI + thread agar mascot tidak macet saat menunggu balasan.

## Lewati iklan & ikon bulat (v14)

**Lewati iklan (YouTube)** — di widget *Pengendali Media* ada tombol **⏭ Lewati iklan** dan kotak **Otomatis**.
Keduanya menekan tombol "Lewati iklan / Skip ads" yang disediakan YouTube di jendela browser, persis seperti kamu mengkliknya sendiri.
- Butuh paket opsional (Windows): `pip install uiautomation`
- Lewat chat: "lewati iklan", "skip iklan youtube".
- Mode Otomatis hanya aktif saat media yang terdeteksi adalah YouTube dan sedang diputar (dicek tiap ~4 detik).
- Batasan: iklan yang belum bisa dilewati tidak bisa dilewati; tab YouTube harus terlihat (tidak diminimalkan); sebagian browser perlu
  aksesibilitas aktif agar tombolnya terbaca. Spotify tidak didukung. Fitur ini belum diuji di PC Windows sungguhan.

**Ikon bulat** — klik ikon di pojok kiri judul widget → widget mengecil jadi lingkaran beranimasi (ikon bergoyang, berdenyut,
dan lebih lincah saat aktif: musik main, pengatur waktu jalan, CPU tinggi). Di bawah ikon ada info singkat (jam, sisa waktu, suhu, dll.).
Klik lingkaran untuk membuka lagi, seret untuk memindahkan, klik kanan untuk menu. Widget yang dikecilkan tetap berjalan
dan keadaannya diingat saat aplikasi dibuka lagi. Menu mascot → Widget punya "Kecilkan semua jadi ikon" dan "Bentangkan semua".

## Maskot lebih hidup (v15)

Klik kanan maskot → **💗 Hubungan & permainan** dan **👒 Aksesori**. Semua juga bisa lewat chat.

**Mood & kedekatan** — tiap maskot punya suasana hati (gembira / senang / biasa / murung / sedih / mengantuk) dan level kedekatan
(Baru kenal → Teman → Sahabat → Sahabat karib). Diklik, diajak ngobrol, diberi bambu, dan diajak main menaikkannya; dicuekin lama
menurunkan mood pelan-pelan. Mood memengaruhi gerakan (gembira lebih sering menari/melompat, sedih lebih sering duduk/tidur),
celotehan spontan, dan gaya bicara saat ngobrol dengan AI. Lihat lewat menu "Lihat suasana hati" atau ketik "lihat status".
Tersimpan di `life_state.json` (jangan dibagikan; hapus file ini untuk mengulang dari awal).

**Reaksi pada aktivitasmu** — maskot menyapa saat kamu kembali dari jauh dari komputer, mengingatkan istirahat bila kerja >50 menit
tanpa jeda, dan mengantuk saat dini hari (00.00–04.59). PRIVASI: yang dibaca hanya "berapa detik sejak masukan terakhir" dan jam;
tidak ada tombol yang direkam, tidak ada isi layar, dan tidak ada data yang dikirim ke mana pun (hanya Windows).

**Memberi makan** — menu "🎋 Beri bambu" atau ketik "kasih bambu". Bambu jatuh di dekat kursor; bisa diseret dan dijatuhkan tepat
di maskot, atau biarkan maskot berlomba mendatanginya (yang cepat dapat, yang lain kehabisan).

**Aksesori** — topi, mahkota, kacamata, kacamata hitam, syal. Lewat menu atau chat: "pakai topi", "lepas kacamata", "lepas semua aksesori".
Aksesori mengikuti posisi kepala di setiap pose dan tersimpan.

**Mini-game**
- ⚽ *Tangkap bola* (30 detik): klik bola yang memantul sebelum maskot menyentuhnya. Skor tampil di papan atas layar.
- 🏁 *Balapan* Bobo vs Kiko: pilih "Jagokan …" di menu, atau ketik "balapan jagokan kiko". Hasilnya acak (lari bisa tiba-tiba ngebut atau melambat).
- Hentikan kapan saja lewat "⏹ Hentikan permainan".

## Mode mengacau desktop (v16–v17) — izinkan maskot iseng langsung di layar

**MATI secara bawaan.** Aktifkan lewat klik kanan maskot → **🌀 Mode mengacau** → "Izinkan mengacau desktop..." (muncul dialog persetujuan),
atau ketik "aktifkan mode mengacau". Matikan kapan saja lewat menu atau "matikan mode mengacau". Hanya Windows.
Sejak v17 kemampuannya bertambah, jadi persetujuan lama dari v16 tidak berlaku: kamu diminta menyetujui ulang.

Jenis aksi (tiap jenis bisa dihidupkan/dimatikan di menu "Jenis aksi"):
- ⌨ **Mengetik** kalimat pendek di Notepad, WordPad, Word, OneNote (di posisi kursor teks).
- 📁 **Membuka folder**: klik dua kali pada **folder** (bukan file) di File Explorer (butuh `uiautomation`, dipasang otomatis oleh run.bat).
- 🎨 **Menggambar** coretan (hati, bintang, spiral, senyum, dll.) di kanvas Paint, Paint 3D, Whiteboard, Krita.
- 📜 **Menggulir halaman**: roda mouse turun beberapa takik lalu **naik sama banyak**, jadi posisi halaman kembali seperti semula
  (Explorer, editor, PDF, browser).
- 🖱 **Menari dengan kursor**: kursor bergerak membentuk pola, **tanpa klik apa pun**.
- 📳 **Menggoyang jendela**: jendela bergeser maksimal 24 px beberapa kali lalu **dikembalikan persis ke posisi awal** (tanpa mouse/keyboard;
  jendela maksimal tidak digoyang).
- ✏ **Mencoret layar**: lapisan transparan milik maskot di atas layar. Klik menembus ke aplikasi di bawahnya; tidak menyentuh aplikasi apa pun; memudar sendiri.

Aturan keras (ada di kode, tidak bisa dimatikan lewat pengaturan):
- Tidak pernah menghapus: tidak ada Delete, Backspace, Enter, Esc, Tab, tombol kombinasi (Ctrl/Alt/Shift/Win), dan tidak ada klik kanan.
- Tidak pernah menekan tutup/kecilkan/besarkan jendela atau tab: gerak mouse dikunci ke dalam badan jendela (jauh dari bilah judul),
  dan klik hanya dua macam: klik dua kali pada folder yang dipilih, dan menahan tombol saat menggambar di dalam kanvas.
- Tidak beraksi di terminal, pengelola kata sandi, pengaturan sistem, pengelola tugas, editor registry, dialog, Tempat Sampah, desktop/taskbar,
  atau jendela berjudul hapus/simpan/instal/kata sandi/login/bank dsb. Editor kode (mis. VS Code) hanya kena iseng umum (gulir/kursor/goyang), tidak diketik.
- Dibatalkan **seketika** bila kamu menekan **Esc**, menggeser mouse, atau fokus jendela berpindah. Tombol mouse yang sedang ditekan dilepas
  dan jendela yang digoyang dikembalikan otomatis.
- Mode otomatis hanya beraksi setelah kamu diam ≥ 4 detik (tidak mengganggu saat kamu mengetik); aksi jendela hanya di jendela yang sedang aktif.

Menu: "Jenis aksi", "▶ Beraksi sekarang" (mencari jendela cocok paling atas; bila tak ada, maskot mencoret layar), "⏹ Hentikan sekarang".
Pengaturan tersimpan di `chaos_state.json` (interval acak 40–110 dtk bisa diubah di file itu).

Catatan jujur: teks yang diketik dan coretan yang digambar **tetap tertinggal** di dokumenmu (hapus sendiri). Di Paint, bila alat aktifnya penghapus atau
isi-warna, coretan memakai alat itu; pilih pensil/kuas dulu. Menggulir di halaman web yang punya slider/daftar pilihan di bawah kursor bisa mengubah
nilainya; matikan jenis "Menggulir" bila khawatir. Mengenali folder bergantung pada label jenis item di Explorer (bahasa Windows-mu); bila tidak
terbaca, maskot tidak membuka apa pun. Layar dengan skala/DPI berbeda atau banyak monitor belum diuji, dan semuanya belum diuji di PC Windows sungguhan.

## v18 — Jendela pengaturan tunggal ⚙
Satu jendela dengan lima tab, dibuka lewat klik kanan maskot → **⚙ Pengaturan...**, menu tray, atau ketik di chat "buka pengaturan".
- **Umum**: jalan otomatis saat Windows menyala (registri HKCU\...\Run, tanpa admin), reaksi jam/aktivitas, celotehan suasana hati.
- **Maskot**: tampil/sembunyi, status suasana hati, aksesori, atur ulang kedekatan (dengan konfirmasi).
- **Chat**: status API key + tombol ganti.
- **Mengacau**: aktif/nonaktif (tetap minta persetujuan), jenis aksi, jeda antar aksi, tombol hentikan.
- **Widget**: buka/tutup tiap widget, ciutkan/bentangkan/tutup semua.
Pengaturan umum disimpan di `app_settings.json`. Bila jendela gagal dibuka, galatnya masuk `error.log`.

## v19 — Pengamat layar & ingatan 👀🧠
Maskot bisa sesekali melirik layar, memberi komentar singkat, dan mengingat apa yang kamu kerjakan. **Mati secara default**; aktifkan di ⚙ Pengaturan → tab **Pengamat** (muncul dialog persetujuan).
- Tiap beberapa menit (default 15, bisa 3–240) saat kamu aktif, satu screenshot monitor tempat maskot berada dikirim ke API chat (memakai kuota/biaya API). Batas harian bisa diatur.
- Gambar TIDAK disimpan. Yang disimpan hanya catatan teks singkat di `memory.json` (email, tautan, deretan angka & token disaring). Catatan lebih tua dari 30 hari otomatis dihapus.
- Tidak melirik saat: jendela aktif sensitif (kata sandi, bank, mode pribadi, terminal, dll.), maskot tidur/sibuk/sedang chat, mini-game atau mode mengacau berjalan, kamu sedang idle, atau API key belum ada.
- Ingatan dipakai saat ngobrol ("tadi aku ngapain?"). Chat: "apa yang kamu ingat" menampilkan catatan terakhir; "berhenti lihat layarku" mematikan pengamat.
- Di tab Pengamat: lirik sekarang, lihat daftar ingatan, hapus satu / hapus semua.

## v20 — Perasaan & ngambek 😤💗
Maskot sekarang punya perasaan yang berubah, tidak lagi "begitu-begitu saja".
- **Kesal karena dicuekin:** kalau kamu aktif di PC tetapi tidak menyapa/main dengan maskot selama ±8 menit, amarahnya naik pelan-pelan: 😒 kesal → 😠 marah → 🤬 ngamuk. Kalau kamu pergi dari PC, amarahnya justru reda (tidak marah karena kamu tidak ada).
- **Perilaku:** mengeluh dengan gaya khas karakternya, menguntit kursor minta perhatian, melompat/berlari heboh, dan **cemburu** bila maskot lain yang terus diajak main. Bobo sabar & lamban (ngambek pelan), Kiko cepat meledak.
- **Aksi mengacau lebih sering:** makin kesal, jadwal Mode mengacau makin cepat (×1,4 / ×2 / ×2,5) dan yang paling kesal lebih sering jadi pelaku. Hanya berlaku bila Mode mengacau sudah kamu aktifkan; semua batasan tetap (tidak menutup jendela/tab, Esc menghentikan, hanya saat kamu diam sebentar).
- **Menolak perintah gerak:** saat marah, kadang menjawab "Ogah!" untuk perintah seperti "lompat" (maksimal 2x berturut-turut, lalu mengalah). Perintah penting (matikan mengacau, pengaturan, matikan pengamat) tidak pernah ditolak.
- **Cara baikan:** ngobrol, klik/elus, beri makan, main game, pakaikan aksesori, atau ketik "maaf". Saat amarahnya reda, dia memaafkan dengan kalimat khas dan kedekatan naik sedikit.
- **Pengaturan** (tab Maskot → Perasaan & ngambek): matikan fitur, matikan penolakan, atau atur tingkat baper: Sabar / Normal / Baperan. Tanya "kamu marah ya?" untuk melihat statusnya.

## v21 — Kamera: stiker gestur + kamera virtual 🎥✋
Saat rapat (Zoom, Google Meet, WhatsApp, dll.) maskot-mu bisa menambahkan stiker ke videomu ketika kamu melakukan gestur tangan, misalnya mengangkat telunjuk → muncul 💡.
**Cara kerja:** aplikasi membuka kamera aslimu, mengenali tangan (MediaPipe, lokal di komputermu), menempelkan stiker, lalu menyajikan hasilnya sebagai **kamera virtual** ("OBS Virtual Camera"). Di aplikasi rapat kamu memilih kamera virtual itu, sehingga peserta lain ikut melihat stikernya. Tidak ada gambar yang direkam atau dikirim ke internet.

**Persiapan (sekali):**
1. ⚙ Pengaturan → tab **Kamera** → **Pasang paket kamera** (opencv, mediapipe, pyvirtualcam; perlu internet, bisa beberapa menit).
2. **Unduh model tangan** (±8 MB, sekali).
3. Pasang **OBS Studio** (hanya sebagai penyedia kamera virtual; tidak perlu dibuka). Tanpa OBS, pratinjau tetap jalan tetapi tidak ada kamera virtual.
4. **Mulai kamera** di Pengaturan, LALU di aplikasi rapat pilih kamera **OBS Virtual Camera**. (Mulai dari sini dulu; kamera asli hanya bisa dipakai satu aplikasi.)

**Gestur bawaan:** ☝ telunjuk → 💡, 👍 jempol → 👍, ✌ damai → 🎉, ✋ telapak → ✋ (angkat tangan), 👌 OK → 👌, 🤘 rock → 🤘. Kepalan ✊ tersedia tapi mati secara bawaan (mudah terpicu tak sengaja).
Tiap gestur bisa diatur: aktif/nonaktif, stiker (24 emoji atau gambar PNG/GIF/WebP milikmu), posisi (di atas tangan, tengah, pojok), ukuran, dan lama tampil.

**Pengaman:** gestur harus ditahan ±0,45 dtk dan ada jeda 2,5 dtk per gestur supaya menggaruk hidung tidak memunculkan stiker. **Ctrl+Alt+K** (saat kamera jalan) menyalakan/mematikan efek seketika, tombol Efek di Pengaturan juga bisa, dan mengetik "matikan kamera" ke maskot mematikan efek. Jendela pratinjau menunjukkan apa yang dilihat peserta (cermin hanya di pratinjau).

**Catatan:** fitur ini hanya diuji dengan kamera/detektor tiruan. Pengujian di kamera & aplikasi rapat nyata perlu dilakukan di PC-mu. Bila ada masalah, kirim isi kotak status di tab Kamera atau `error.log`.

## v21.2 — Penyempurnaan kamera
- **Pesan OBS yang benar:** bila kamera virtual gagal dibuat, aplikasi membedakan "OBS tidak terpasang" dari "OBS ditemukan tapi gagal dinyalakan" (mis. OBS sedang terbuka / 'Start Virtual Camera' aktif) dan menampilkan langkah perbaikannya.
- **Coba lagi kamera virtual:** tombol baru tanpa perlu menghentikan kamera. Bila kamera virtual terputus di tengah rapat (mis. OBS ditutup), kamera tetap jalan dan bisa disambung lagi.
- **Nama kamera:** daftar kamera menampilkan nama (mis. "Integrated Webcam") bila paket opsional `pygrabber` terpasang (ikut dipasang oleh tombol Pasang paket kamera; kegagalannya tidak menghalangi apa pun). Kamera virtual ditandai dan ditolak sebagai sumber.
- **Uji kamera ini:** membuka kamera pilihan sebentar dan melaporkan berfungsi/tidak beserta resolusinya.
- Status kini menampilkan **Sumber → Keluaran**.

## v22 — Aksesori wajah di kamera 👓👑

Selain stiker gestur, kamu bisa memasang aksesori yang **mengikuti wajahmu** di video (pratinjau dan kamera virtual → Zoom/Meet/WhatsApp):
telinga panda 🐼, topi pesta 🎉, mahkota 👑, kacamata 👓, kacamata hitam 😎, hidung badut 🔴.

Cara pakai: Pengaturan → tab **Kamera** → tekan **⬇ Unduh model** (model wajah ±0,2 MB, sekali saja) → grup **Aksesori wajah**:
centang "Pakai aksesori wajah" lalu pilih aksesorinya. **Ukuran** dan **Geser naik/turun** bisa disetel kalau posisinya kurang pas.
Perubahan langsung berlaku saat kamera jalan. Paket **Pillow** dipasang oleh tombol "Pasang paket kamera".

Catatan:
- Aksesori ikut kemiringan kepala, dihaluskan agar tidak bergetar, dan memudar saat wajah hilang. Hanya wajah terbesar (kamu) yang diberi aksesori.
- Ikut sakelar efek: Ctrl+Alt+K / "Efek: OFF" mematikan stiker DAN aksesori seketika.
- Bawaan MATI. Semua diproses di komputermu, tidak ada gambar kamera yang dikirim ke mana pun.
- Bila model wajah belum diunduh, kamera tetap jalan (hanya aksesori yang dilewati).

## v22.1 — Profil kamera (3 slot, ganti 1 klik)

Di Pengaturan → Kamera ada grup **Profil** dengan 3 tombol. Tiap profil menyimpan set sendiri: stiker tiap gestur (yang aktif, gambar, posisi, ukuran, lama) **dan** aksesori wajah.
Klik tombol → semua langsung berganti, juga saat kamera sedang dipakai rapat.

- Bawaan: **Rapat** (hanya 👍✋👌, kecil, tanpa aksesori), **Santai** (pengaturanmu yang lama), **Pesta** (ramai + topi pesta & kacamata hitam).
- Perubahan yang kamu buat otomatis tersimpan ke profil yang sedang aktif. Nama profil bisa diganti di kolom "Nama profil aktif".
- Pengaturan kamera lama otomatis menjadi profil "Santai".

## v22.2 — Telapak lebih mudah + Bobo/Kiko di pojok video 🐼

**Telapak terbuka ✋** sekarang jauh lebih toleran: cukup 4 jari terbuka menghadap kamera (jempol bebas, tangan boleh agak miring). Tips: telapak menghadap kamera, jari renggang & lurus, tahan diam ±0,5 detik. Setelah muncul, turunkan/ganti tangan dan tunggu ±2,5 detik sebelum bisa memicu lagi (disengaja agar tidak muncul terus). Di jendela pratinjau kini tertulis apa yang terbaca ("tangan: telapak (jari 4/4 +jempol)" atau "?" bila belum dikenali) untuk membantu mencari posisi yang pas.

**Maskot di video:** Pengaturan → Kamera → "Maskot di pojok video". Bobo/Kiko/keduanya muncul di pojok pilihanmu dan bereaksi:
telapak → melambai · jempol/OK → melompat · damai/rock → menari · telunjuk → penasaran · kepalan → cemberut · lama tanpa tangan → tidur (bangun melompat saat tangan muncul).
Pengaturannya bagian dari profil (bawaan: hanya "Pesta" yang menyalakan). Ikut sakelar efek (Ctrl+Alt+K).

## v23 — Jendela Pengaturan baru ✨

- **Bilah samping** dengan ikon (🏠 Umum, 🐼 Maskot, 💬 Chat, 👀 Pengamat, 📷 Kamera, 🌀 Mengacau, 🧩 Widget) menggantikan tab datar. Pindah halaman dengan fade halus; tiap halaman punya judul dan keterangan singkat.
- **Sakelar geser beranimasi** menggantikan semua kotak centang (bulatannya meluncur saat diklik).
- **Warna tema**: 5 pilihan di bawah bilah samping (Bambu, Sakura, Langit, Jeruk, Lavender). Pilihan tersimpan.
- **Bobo/Kiko penyapa** di pojok bilah samping: klik dia untuk melambai, klik lagi untuk bergantian.
- Gaya kartu: kelompok pengaturan berbingkai tinta dengan judul "label", tombol dan kolom isian yang menyala saat disorot, jendela lebih lebar (820×600, bisa diubah ukurannya).
- Jaring pengaman: bila gambar sakelar gagal di komputermu, otomatis kembali ke kotak centang biasa (dicatat di error.log).

## v24 — Lirik melayang 🎤 + semua pengaturan lewat chat 💬

**Lirik melayang**: saat lagu diputar (Spotify, YouTube, VLC, dll.), lirik berstempel waktu dicari di lrclib.net (hanya judul & artis yang dikirim, hasilnya di-cache di folder `lyrics_cache`) dan tampil per baris, tepat waktu. 4 gaya, ganti kapan saja di Pengaturan → Lirik atau lewat chat:
- **mulut**: baris keluar dari mulut Bobo/Kiko lalu melayang naik; berduet bergantian bila keduanya tampil (bila tak ada maskot tampil → gaya asap)
- **asap**: mengepul naik dari widget musik/media (atau pojok kiri bawah)
- **karaoke**: pita di bawah layar, kata yang sudah dinyanyikan berubah warna
- **melintas**: meluncur kanan→kiri, tiap baris di jalur berbeda
Goyangan mengikuti tempo baris (baris cepat bergoyang cepat). Lapisan lirik tembus klik. Untuk posisi lagu yang akurat pasang `winsdk` (tombol ada di tab Lirik); tanpa itu waktu hanya perkiraan. Ukuran dan "geser waktu" bisa disetel.

**Semua pengaturan lewat chat** (aturan proyek: setiap pengaturan/fitur harus bisa diatur dari chat). Ketik "apa yang bisa diatur lewat chat" untuk daftar contoh, atau "apa saja pengaturanmu sekarang" untuk ringkasan. Cakupan: lirik, tema, jalan otomatis, reaksi aktivitas, celotehan, ngambek (+tingkat, menolak perintah), pengamat layar (+persetujuan "aku setuju pengamat layar", jeda, batas), mode mengacau (jenis aksi, jeda), tampil/sembunyi maskot, reset suasana hati, lupakan ingatan, widget massal, kamera (nyalakan/hentikan, efek, profil, ganti nama profil, aksesori wajah, maskot di video + pojok/ukuran, stiker & gestur, pasang paket/unduh model). Satu-satunya yang sengaja tidak bisa: mengetik kunci API (pakai ikon 🔑).

## v25 — Lirik buatan sendiri dari suara 🎧 (pengenalan suara lokal)

Bila lirik online tidak ada (video cover, lagu indie, dsb.), maskot bisa **mendengarkan suara lagu lalu menulis liriknya sendiri**, mirip subtitle langsung. Semuanya diproses di komputermu dengan model Whisper (paket `faster-whisper`): audio **tidak dikirim ke internet dan tidak disimpan**.
- **Mati secara bawaan** dan perlu persetujuan (dialog di Pengaturan → Lirik, atau ketik "aku setuju pengenalan suara" di chat).
- Jalan hanya saat lagu **sedang diputar** dan lirik online tidak ditemukan; pilihan "selalu pakai" memaksanya jalan terus.
- Pasang paketnya lewat tombol "Pasang paket pengenalan suara" (atau chat: "pasang paket pengenalan suara"): `soundcard` + `faster-whisper`. Model diunduh sekali saat pertama dipakai (small ≈ 500 MB).
- Model: tiny / base / small (disarankan) / medium. Bahasa: otomatis (dikunci per lagu) atau pilih manual.
- Lirik muncul ±5–8 detik setelah dinyanyikan (karena harus mendengar dulu). Tampilnya lewat 4 gaya lirik yang sama.
- Aman: halusinasi Whisper ("Thanks for watching", dll.) disaring, baris ulangan dibuang, suara senyap tidak diproses, galat apa pun hanya menjadi teks status.
- Chat: "nyalakan/matikan pengenalan suara", "model pengenalan suara base", "bahasa lagu jepang", "selalu pakai pengenalan suara", "pengenalan suara hanya jika lirik tidak ada", "status pengenalan suara".
- Catatan: perekaman memakai suara speaker bawaan Windows (WASAPI loopback). Bila keluaran suaramu bukan speaker bawaan, jadikan itu default dulu.

## v25.1 — Subtitle YouTube sebagai sumber lirik 📺

Urutan sumber lirik sekarang: **LRCLIB → subtitle YouTube → pengenalan suara lokal**.
- Aplikasi membaca alamat tab browser (Chrome/Edge/Firefox) yang sedang memutar lagu itu (UI Automation, hanya dibaca di komputermu) untuk mendapat ID video. Bila gagal (tab bukan yang aktif, dll.), judul + artis dicari di youtube.com dan hasilnya dicocokkan dengan **durasi** & judul lagu.
- Subtitle diambil dengan `youtube-transcript-api`; **subtitle manual** diutamakan daripada otomatis, bahasa pilihan: Indonesia lalu Inggris. Subtitle yang jelek (sedikit baris/hanya "[Musik]") ditolak sehingga pengenalan suara yang mengambil alih.
- Aktif secara bawaan (atas izinmu), bisa dimatikan: Pengaturan → Lirik, atau chat "matikan subtitle youtube". Pasang paket: tombol di tab Lirik atau chat "pasang paket subtitle youtube" (`youtube-transcript-api` + `uiautomation`).
- Status lirik menampilkan sumbernya ("Sumber: YouTube subtitle manual (id)") dan jejak percobaan bila gagal.

## v26 — Posisi & tampilan huruf lirik 🔤

Pengaturan → Lirik sekarang punya:
- **Posisi lirik**: kisi 3×3 (atas-kiri … bawah-kanan) + "Otomatis" (perilaku lama sesuai gaya) + **jarak dari tepi layar**. Berlaku untuk gaya asap (titik asal asap; di atas layar asap turun ke bawah), karaoke (pita rata kiri/tengah/kanan; tumpukan baris menyesuaikan arah) dan melintas (jalur melintas di atas/tengah/bawah). Gaya "mulut" tetap mengikuti mulut maskot.
- **Tampilan huruf**: jenis huruf (8 pilihan), warna (otomatis mengikuti maskot atau putih/kuning/pink/biru/hijau/oranye/ungu/merah/hitam), garis tepi 0–10, kepekatan 30–100%, tebal/normal, dan latar kotak gelap untuk keterbacaan. Tombol "Kembalikan ke bawaan".
- Semuanya juga lewat chat: "lirik di atas", "posisi lirik kanan bawah", "posisi lirik otomatis", "jarak lirik dari tepi 100", "huruf lirik comic", "warna lirik kuning", "garis tepi lirik tanpa", "transparansi lirik 70", "huruf lirik tebal", "latar lirik nyala", "reset tampilan lirik".

## v27 — Tema tampilan (bukan cuma warna) 🎨

Halaman baru **Pengaturan → Tampilan**. Empat tema yang mengubah bentuk, garis, huruf, bayangan, dan suasana:
- 🌸 **Kawaii pastel** — sudut sangat bulat, garis tinta ungu, kertas krem (tampilan lama).
- 🪟 **Kaca (glassmorphism)** — panel bening berlapis, gradasi lembut, garis 1px, sudut besar, bayangan lembut.
- 👾 **Pixel retro** — sudut kotak, garis 3px dengan bayangan keras, huruf mesin ketik.
- 🌙 **Gelap minimalis** — latar gelap, garis tipis, aksen menyala.

Tema berlaku untuk **semua**: jendela Pengaturan, chat, widget di layar, gelembung ucapan, sakelar, dan lirik karaoke. Berganti langsung tanpa restart. Tersimpan di `app_settings.json`.
Selain tema: **warna aksen** (memilih warna kini berlaku untuk semua jendela; tombol "Ikuti warna tiap maskot" mengembalikan Bobo hijau/Kiko pink), **bentuk sudut** (sesuai tema/kotak/sedang/sangat bulat), **jenis huruf**, **kerapatan** (normal/lega/padat), **ukuran teks** (-2..+4), plus "Contoh langsung" dan tombol reset.
Chat: "ganti tema kaca", "tema pixel", "mode gelap", "tema kawaii", "ganti tema" (berikutnya), "sudut tampilan bulat", "huruf tampilan comic", "tampilan lega/padat", "perbesar teks tampilan", "ikuti warna maskot", "reset tampilan". Mengganti warna: "ganti tema biru" (kini untuk semua jendela) atau "ganti warna jendela".
Menambah tema baru cukup menambah satu entri di `ui_themes.py` (THEMES) — tema lain menyusul di pembaruan berikutnya.

## v27.1 — Perbedaan antar tema dipertegas

Tiap tema kini punya **latar, bentuk komponen, dan gaya sendiri** (bukan sekadar warna):
- 🌸 **Kawaii**: latar krem berpola titik + hati/bunga/bintang kecil, bingkai putus-putus, sudut sangat bulat, gelembung chat berekor.
- 🪟 **Kaca**: latar gradasi dengan gumpalan cahaya berpendar, panel putih bening, judul grup tanpa kotak, tombol & bilah kemajuan bergradasi, kilau di atas kartu widget, peralihan halaman lambat dan halus.
- 👾 **Pixel**: palet hijau ala Game Boy, latar berpola titik + garis pindai, menu & judul grup berbalik warna (gelap-terang), bayangan keras di semua tombol/kartu/gelembung, header gelap, bilah kemajuan berblok, peralihan halaman seketika.
- 🌙 **Gelap**: latar pekat dengan bintang & cahaya sudut, menu samping bergaris aksen menyala di kiri, grup bergaris aksen di atas, tombol berbingkai tipis yang menyala saat disorot, gelembung chat polos tanpa garis, bilah kemajuan tipis.

## v28 — Pilihan gerak: melayang atau hanya di bawah ☁️🐾

- **Boleh melayang** (bawaan): maskot terbang dan berkeliling di seluruh layar seperti biasa.
- **Mode darat**: maskot hanya berjalan di bawah layar (di atas taskbar); tidak terbang, perintah "terbang" ditolak dengan sopan, dan saat mengikuti kursor ia hanya bergerak sepanjang bawah layar. Kalau sedang di udara saat mode dimatikan, ia turun dulu.
- Berlaku untuk Bobo & Kiko sekaligus, tersimpan. Atur lewat: Pengaturan → Maskot → "Cara bergerak", menu klik kanan maskot ("☁ Boleh melayang di layar"), atau chat: "boleh melayang", "jangan melayang", "hanya jalan di bawah saja", "mode darat".
- Perintah sekali jalan seperti "Bobo terbang" tetap perintah gerak biasa (bukan pengaturan).

## v29 — Tema yang benar-benar berbeda (6 tema)
Tiap tema kini berbeda di **tata letak menu, huruf, kerapatan, bentuk komponen, latar, dan hiasan** — bukan hanya warna:

| Tema | Suasana | Menu Pengaturan | Huruf | Ciri |
|---|---|---|---|---|
| 🌸 Kawaii | ramai & ceria | daftar lebar di kiri + maskot | Comic | sangat bulat, garis putus, hati/bunga, semua permukaan berwarna pastel |
| 🪟 Kaca | lega & tenang | deretan ikon ramping di kiri | tipis (Segoe UI Light) | kaca bening, ruang kosong banyak |
| 👾 Pixel | kotak & tegas | tab di atas | mesin ketik | hijau Game Boy, bayangan keras, ganti halaman instan |
| 🌙 Gelap | ringkas & teknis | daftar kecil di kiri | Bahnschrift kecil | rapat, aksen tipis menyala |
| 🌃 Neon | menyala | menu di sisi **kanan** | teknis | ungu-gelap, garis & pendar neon, matahari + jaring synthwave |
| 📓 Kertas | hangat & manual | daftar di kiri | tulisan tangan | kertas bergaris, margin merah, sticky note, sorot stabilo |

Ganti lewat Pengaturan → 🎨 Tampilan, atau chat: "tema neon", "tema kertas", "ganti tema" (berikutnya).

## v30 — 4 tema baru (total 10)
| Tema | Suasana | Menu | Ciri |
|---|---|---|---|
| 🌊 Aqua | segar | daftar kiri | gradasi laut, ombak di bawah, tombol pil, header biru |
| 🍂 Retro 70-an | nostalgik | daftar kiri | krem-cokelat-oranye, serif tebal, garis pelangi 70-an |
| 🖥️ Terminal | hacker | daftar ringkas | hitam & hijau fosfor (warna aksen dikunci), huruf mesin, garis pindai |
| 🌲 Hutan | tenang | menu di kanan | lumut & kayu, daun-daun, serif lembut |
Chat: "tema aqua", "tema retro", "tema terminal", "tema hutan".

## v31 — Lirik manual
Untuk lagu yang tidak ketemu liriknya (atau liriknya salah): Pengaturan → 🎤 Lirik → **Lirik manual**.
- Tempel lirik lalu klik "Pakai untuk lagu ini", atau pilih berkas `.lrc` / `.txt` (maks. 300 KB).
- Berstempel waktu (`[00:12.50] baris`) → tersinkron; teks biasa → waktu diperkirakan.
- Selalu diutamakan daripada LRCLIB, subtitle YouTube, dan pengenalan suara; tidak ikut terhapus saat cache dikosongkan. Disimpan di `manual_lyrics/` (diabaikan git).
- Lewat chat: `pakai lirik:` + lirik di baris berikutnya, `pakai lirik dari file C:\lagu.lrc`, `hapus lirik manual`, `status lirik manual`.

## v32 — Mode asisten (opsional, mati secara bawaan)
Aktifkan di Pengaturan → 💬 Chat → **Mode asisten** (ada persetujuan), atau lewat chat: "aktifkan mode asisten" lalu "aku setuju mode asisten".
Lalu lewat chat:
- **Layar**: "rangkum layarku", "jelaskan apa yang ada di layar", "terjemahkan layarku" (layar dikirim ke penyedia API hanya saat diminta).
- **Draf teks**: "buatkan email izin sakit ke dosen", "tulis caption liburan" → ketik "salin" untuk menyalin ke clipboard.
- **Catatan/tugas**: "catat beli susu", "tambah tugas kerjakan laporan", "bacakan tugasku" (memakai widget Catatan).
- **Tanya berkas**: "tanya berkas" (pilih file) atau sebut alamatnya; mendukung txt, md, csv, log, json, html, srt, lrc, docx, pdf (PDF butuh `pip install pypdf`). Berkas yang kelihatannya rahasia (sandi/token/kunci) ditolak.
- **Buka aplikasi/situs**: "buka youtube", "buka notepad", "buka github.com" — dari daftar aman atau alamat http(s) biasa, dengan konfirmasi (bisa dimatikan: "mode asisten tanpa konfirmasi"). Tidak pernah membuka .exe/.bat/path sembarang.
Maskot tidak pernah mengklik atau mengetik di aplikasi lain.

## v33 — Perapian
Panah kotak angka (spinbox) dan daftar pilihan (combo) di Pengaturan kini digambar mengikuti tema (segitiga kecil + tombol berbatas) di semua 10 tema.
