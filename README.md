<p align="center">
  <img src="docs/banner.svg" alt="Desktop Mascot — Bobo &amp; Kiko" width="100%">
</p>
 
<table>
<tr>
<td>
 
Dua maskot panda pixel-art orisinal yang hidup di desktop Windows-mu: berjalan, tidur, mengejar kursor, saling berinteraksi, dan bisa **diajak ngobrol** (OpenAI / Google Gemini). Dibuat dengan Python + PySide6.
 
<p align="center">
  <img src="docs/screenshots/maskot-ngobrol.png" alt="Bobo dan Kiko ngobrol lewat gelembung" height="150">
  <img src="docs/screenshots/maskot-akrab.png" alt="Bobo dan Kiko berdekatan" height="150">
  <img src="docs/screenshots/maskot-berdua.png" alt="Bobo dan Kiko di desktop" height="150">
</p>
 
<p align="center"><img src="docs/divider.svg" alt="" width="100%"></p>
 
| | **Bobo** | **Kiko** |
|---|---|---|
| Bentuk | panda bulat | panda ramping + pita merah muda |
| Sifat | santai, pelan, sering tidur dan makan | hiperaktif, cepat, suka terbang dan main |
| Aksi khas | berguling seperti bola | salto di udara |
 
<p align="center"><img src="docs/divider.svg" alt="" width="100%"></p>
 
<p align="center"><img src="docs/sec_01.svg" alt="Fitur" width="100%"></p>
 
- **Hidup di layar** – jalan, lari, lompat, tidur, makan bambu, terbang; bereaksi pada kursor; Bobo & Kiko saling menyapa, kejar-kejaran, dan main bareng. Pilihan gerak: melayang di layar atau hanya berjalan di bawah.
- **Perasaan & ngambek** – suasana hati, kedekatan, dan aksesori yang bisa dipakai.
- **Chat** – obrolan dengan persona tiap karakter; perintah singkat ("lari", "kejar Kiko") dijalankan langsung tanpa API.
- **Widget desktop** – jam, kalender, cuaca, timer/pomodoro, catatan & to-do, hidrasi, kurs, statistik sistem, pemutar/pengendali musik, pengingat.
- **Lirik melayang 🎤** – lirik tersinkron dari LRCLIB; cadangan: subtitle YouTube, pengenalan suara lokal (Whisper, opsional), atau **lirik manual** buatanmu. Posisi, huruf, warna, dan gaya bisa diatur.
- **Kamera 📷** – stiker gestur tangan, aksesori wajah, kamera virtual untuk rapat, maskot di pojok video.
- **10 tema tampilan 🎨** – bukan cuma warna: tata letak menu, huruf, kerapatan, bentuk komponen, dan latar ikut berubah (tabel di bawah).
- **Mode asisten 🧑‍💼 (opsional)** – rangkum/jelaskan layar, susun draf teks, catat tugas, tanya isi berkas, buka aplikasi/situs aman.
- **Semua pengaturan bisa lewat chat** – kecuali API key (sengaja ditolak demi keamanan).
 
### Tema
 
<p align="center"><img src="docs/divider.svg" alt="" width="100%"></p>
 
| Tema | Suasana | Menu Pengaturan |
|---|---|---|
| 🌸 Kawaii | ramai, bulat, pastel | daftar lebar di kiri |
| 🪟 Kaca | lega, tipis, bening | deretan ikon di kiri |
| 👾 Pixel | kotak, hijau Game Boy | tab di atas |
| 🌙 Gelap | ringkas, rapat, teknis | daftar kecil di kiri |
| 🌃 Neon | synthwave menyala | di sisi kanan |
| 📓 Kertas | buku catatan, tulisan tangan | daftar di kiri |
| 🌊 Aqua | segar, gradasi laut | daftar di kiri |
| 🍂 Retro 70-an | krem-cokelat-oranye | daftar di kiri |
| 🖥️ Terminal | hitam & hijau fosfor | daftar ringkas |
| 🌲 Hutan | lumut & kayu | di sisi kanan |
 
<p align="center"><img src="docs/divider.svg" alt="" width="100%"></p>
 
Ganti lewat **Pengaturan → 🎨 Tampilan** atau chat: `tema neon`, `tema kertas`, `ganti tema`.
 
<p align="center"><img src="docs/divider.svg" alt="" width="100%"></p>
 
| Kawaii (menu kiri) | Kaca (menu ikon) |
|---|---|
| ![Tema Kawaii](docs/screenshots/tema-kawaii.png) | ![Tema Kaca](docs/screenshots/tema-kaca.png) |
| **Neon (menu kanan)** | **Terminal (menu ringkas)** |
| ![Tema Neon](docs/screenshots/tema-neon.png) | ![Tema Terminal](docs/screenshots/tema-terminal.png) |
 
<p align="center"><img src="docs/divider.svg" alt="" width="100%"></p>
 
<p align="center"><img src="docs/sec_02.svg" alt="Instal (Windows)" width="100%"></p>
 
1. Pasang **Python 3.10+** dari [python.org](https://www.python.org/) (centang *Add Python to PATH*).
2. Unduh/clone repo ini, lalu klik dua kali **`run.bat`** — pertama kali ia memasang kebutuhan dasar otomatis.
 
Manual:
 
```bash
pip install -r requirements.txt
python main.py
```
 
Bila maskot tidak muncul, lihat `error.log` di folder program.
 
### Mengaktifkan chat
Klik ikon 🔑 di jendela chat (atau Pengaturan → Chat) dan tempel API key **OpenAI** (`sk-…`) atau **Google Gemini** (`AIza…`); jenisnya dikenali otomatis. Kunci disimpan lokal di `chat_settings.json` (tidak ikut git). Contoh isinya: `chat_settings.example.json`.
 
### Paket opsional (dipasang lewat tombol di Pengaturan)
<p align="center"><img src="docs/divider.svg" alt="" width="100%"></p>
 
| Fitur | Paket |
|---|---|
| Kamera & stiker gestur | `opencv-python`, `mediapipe`, `pyvirtualcam` |
| Lirik dari suara | `soundcard`, `faster-whisper` |
| Lirik dari subtitle YouTube | `youtube-transcript-api`, `uiautomation` |
| Posisi lagu akurat | `winsdk` |
| Tanya berkas PDF (mode asisten) | `pypdf` |
 
<p align="center"><img src="docs/divider.svg" alt="" width="100%"></p>
 
<p align="center"><img src="docs/sec_03.svg" alt="Contoh perintah chat" width="100%"></p>
 
```
lari            kejar Kiko            lompat dong
tema kaca       tampilan lega         lirik di bawah kanan
lirik manual: <tempel lirik>          aktifkan mode asisten
rangkum layarku                       buatkan email izin sakit ke dosen
catat beli susu                       buka youtube
apa saja yang bisa diatur lewat chat? → daftar lengkap perintah
```
 
<p align="center"><img src="docs/sec_04.svg" alt="Privasi & keamanan" width="100%"></p>
 
- Fitur yang menyentuh data pribadi **mati secara bawaan dan butuh persetujuan**: pengamat layar, pengenalan suara, mode asisten, mode mengacau.
- Layar dan isi berkas hanya dikirim ke penyedia API **saat kamu memintanya**; audio tidak pernah disimpan.
- Maskot **tidak pernah mengklik, mengetik, menghapus, atau menutup** apa pun di aplikasi lain. Mode mengacau hanya iseng visual.
- Membuka aplikasi/situs hanya dari daftar aman atau alamat http/https wajar, dengan konfirmasi.
- `chat_settings.json` (API key) dan data pribadi lain sudah ada di `.gitignore`. **Jangan pernah mengunggahnya.**
 
<p align="center"><img src="docs/sec_05.svg" alt="Struktur singkat" width="100%"></p>
 
```
main.py                 maskot (state machine) dan menu
chat_window.py          jendela chat · chat_client.py klien API
settings_window.py      jendela Pengaturan · theme.py / ui_themes.py / ui_backdrop.py  mesin tema
lyrics_*.py             lirik (layanan, mesin, tampilan, manual) · asr_*.py · yt_*.py
camera_*.py             fitur kamera · w_*.py / widget_*.py  widget desktop
assistant_*.py          mode asisten · setting_commands.py / setting_exec.py  pengaturan lewat chat
characters/<nama>/      config.json + sprites/ (tambah karakter = salin folder)
tools/make_sprites.py   pembuat sprite pixel-art
docs/CATATAN_VERSI.md   catatan lengkap per versi
```
 
Logika murni (tanpa Qt) dipisah dari UI sehingga mudah diuji. Menambah karakter: salin `characters/bobo` ke `characters/nama_baru`, ganti sprite dan `config.json`.
 
<p align="center"><img src="docs/sec_06.svg" alt="Membuat .exe" width="100%"></p>
 
Jalankan `build_exe.bat` di Windows. Hasil di `dist/`: `Mascot.exe` + folder `characters/`.
 
<p align="center"><img src="docs/sec_07.svg" alt="Lisensi" width="100%"></p>
 
[MIT](LICENSE) © 2026 elmarleci. Sprite Bobo & Kiko dibuat orisinal untuk proyek ini (`tools/make_sprites.py`).
 
Dokumentasi rinci tiap fitur dan riwayat versi: [docs/CATATAN_VERSI.md](docs/CATATAN_VERSI.md).
 
</td>
</tr>
</table>
 
<p align="center">
  <img src="docs/footer.svg" alt="Bobo dan Kiko" width="100%">
</p>
 
