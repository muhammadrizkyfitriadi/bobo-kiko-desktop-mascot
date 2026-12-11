@echo off
setlocal
cd /d "%~dp0"

rem --- cari Python yang benar-benar terpasang (bukan jalan pintas Microsoft Store) ---
set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY (
    python --version >nul 2>&1 && set "PY=python"
)
if not exist ".venv\Scripts\python.exe" (
    if not defined PY (
        echo.
        echo [!] Python belum terpasang di komputer ini.
        echo     1. Unduh Python 3.10 atau lebih baru dari https://www.python.org/downloads/
        echo     2. Saat memasang, CENTANG "Add python.exe to PATH"
        echo     3. Tutup jendela ini, lalu klik dua kali run.bat lagi.
        echo.
        echo     Jika Python sudah dipasang tapi tetap muncul pesan Microsoft Store:
        echo     Pengaturan ^> Apps ^> Pengaturan aplikasi lanjutan ^> Alias eksekusi aplikasi
        echo     lalu matikan "python.exe" dan "python3.exe".
        echo.
        pause
        exit /b 1
    )
    echo Membuat virtual environment...
    if exist ".venv" rmdir /s /q ".venv"
    %PY% -m venv .venv
    if not exist ".venv\Scripts\python.exe" (
        echo [!] Gagal membuat virtual environment. Pastikan Python 3.10+ terpasang dengan benar.
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [!] Gagal memasang kebutuhan. Periksa koneksi internet lalu jalankan run.bat lagi.
        rmdir /s /q ".venv"
        pause
        exit /b 1
    )
)

rem Paket opsional (tombol Lewati iklan & mode mengacau pada folder). Gagal dipasang = tidak apa-apa.
".venv\Scripts\python.exe" -c "import uiautomation" 2>nul || ".venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check --timeout 10 --retries 1 uiautomation
echo Memulai maskot... (jika tidak muncul, lihat file error.log)
start "" ".venv\Scripts\pythonw.exe" main.py
