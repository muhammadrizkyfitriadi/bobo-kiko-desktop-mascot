<p align="center">
  <img src="docs/banner.svg" alt="Desktop Mascot — Bobo &amp; Kiko" width="100%">
</p>

<p align="center"><img src="docs/card/intro.png" alt=". Dua maskot panda pixel-art orisinal yang hidup di desktop Windows-mu: berjalan, tidur, mengejar kursor, saling berinteraksi, dan bisa diajak ngobrol (OpenAI / Google Gemini). Dibuat dengan Python + PySide6.. | Bobo | Kiko | . Bentuk | panda bulat | panda ramping + pita merah muda | . Sifat | santai, pelan, sering tidur dan makan | hiperaktif, cepat, suka terbang dan main | . Aksi khas | berguling seperti bola | salto di udara | ." width="100%"></p>

<p align="center"><img src="docs/card/fitur.png" alt="Fitur. Hidup di layar – jalan, lari, lompat, tidur, makan bambu, terbang; bereaksi pada kursor; Bobo & Kiko saling menyapa, kejar-kejaran, dan main bareng. Pilihan gerak: melayang di layar atau hanya berjalan di bawah.. Perasaan & ngambek – suasana hati, kedekatan, dan aksesori yang bisa dipakai.. Chat – obrolan dengan persona tiap karakter; perintah singkat ('lari', 'kejar Kiko') dijalankan langsung tanpa API.. Widget desktop – jam, kalender, cuaca, timer/pomodoro, catatan & to-do, hidrasi, kurs, statistik sistem, pemutar/pengendali musik, pengingat.. Lirik melayang 🎤 – lirik tersinkron dari " width="100%"></p>

<p align="center"><img src="docs/card/tema.png" alt="Tema. Tema | Suasana | Menu Pengaturan | . 🌸 Kawaii | ramai, bulat, pastel | daftar lebar di kiri | . 🪟 Kaca | lega, tipis, bening | deretan ikon di kiri | . 👾 Pixel | kotak, hijau Game Boy | tab di atas | . 🌙 Gelap | ringkas, rapat, teknis | daftar kecil di kiri | . 🌃 Neon | synthwave menyala | di sisi kanan | . 📓 Kertas | buku catatan, tulisan tangan | daftar di kiri | . 🌊 Aqua | segar, gradasi laut | daftar di kiri | . 🍂 Retro 70-an | krem-cokelat-oranye | daftar di kiri | . 🖥️ Terminal | hitam & hijau fosfor | daftar ringkas | . 🌲 Hutan | lumut & kayu | di sisi kanan | . Ganti lewat Pengat" width="100%"></p>

<p align="center"><img src="docs/card/instal.png" alt="Instal (Windows). Pasang Python 3.10+ dari python.org (centang Add Python to PATH).. Unduh/clone repo ini, lalu klik dua kali run.bat — pertama kali ia memasang kebutuhan dasar otomatis.. Manual (salin perintah di bawah):." width="100%"></p>

```bash
pip install -r requirements.txt
python main.py
```

<p align="center"><img src="docs/card/chat.png" alt=". Bila maskot tidak muncul, lihat error.log di folder program.. Mengaktifkan chat. Klik ikon 🔑 di jendela chat (atau Pengaturan → Chat) dan tempel API key OpenAI (sk-…) atau Google Gemini (AIza…); jenisnya dikenali otomatis. Kunci disimpan lokal di chat_settings.json (tidak ikut git). Contoh isinya: chat_settings.example.json.. Paket opsional (dipasang lewat tombol di Pengaturan). Fitur | Paket | . Kamera & stiker gestur | opencv-python, mediapipe, pyvirtualcam | . Lirik dari suara | soundcard, faster-whisper | . Lirik dari subtitle YouTube | youtube-transcript-api, uiautomation | . Posisi lag" width="100%"></p>

<p align="center"><img src="docs/card/perintah.png" alt="Contoh perintah chat. Ketik langsung di jendela chat maskot (salin contoh di bawah):." width="100%"></p>

```
lari            kejar Kiko            lompat dong
tema kaca       tampilan lega         lirik di bawah kanan
lirik manual: <tempel lirik>          aktifkan mode asisten
rangkum layarku                       buatkan email izin sakit ke dosen
catat beli susu                       buka youtube
apa saja yang bisa diatur lewat chat? → daftar lengkap perintah
```

<p align="center"><img src="docs/card/privasi.png" alt="Privasi & keamanan. Fitur yang menyentuh data pribadi mati secara bawaan dan butuh persetujuan: pengamat layar, pengenalan suara, mode asisten, mode mengacau.. Layar dan isi berkas hanya dikirim ke penyedia API saat kamu memintanya; audio tidak pernah disimpan.. Maskot tidak pernah mengklik, mengetik, menghapus, atau menutup apa pun di aplikasi lain. Mode mengacau hanya iseng visual.. Membuka aplikasi/situs hanya dari daftar aman atau alamat http/https wajar, dengan konfirmasi.. chat_settings.json (API key) dan data pribadi lain sudah ada di .gitignore. Jangan pernah mengunggahnya.." width="100%"></p>

<p align="center"><img src="docs/card/struktur.png" alt="Struktur singkat. Ringkasan isi folder proyek (salin di bawah):." width="100%"></p>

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

<p align="center"><img src="docs/card/penutup.png" alt="Membuat .exe & Lisensi. Jalankan build_exe.bat di Windows. Hasil di dist/: Mascot.exe + folder characters/.. Logika murni (tanpa Qt) dipisah dari UI sehingga mudah diuji. Menambah karakter: salin characters/bobo ke characters/nama_baru, ganti sprite dan config.json.. Lisensi: MIT © 2026 elmarleci. Sprite Bobo & Kiko dibuat orisinal untuk proyek ini (tools/make_sprites.py). Teks lengkap ada di berkas LICENSE.." width="100%"></p>

<p align="center">
  <img src="docs/footer.svg" alt="Bobo dan Kiko" width="100%">
</p>

<p align="center"><sub>Riwayat versi lengkap: <a href="docs/CATATAN_VERSI.md">docs/CATATAN_VERSI.md</a> · Lisensi: <a href="LICENSE">MIT</a></sub></p>
