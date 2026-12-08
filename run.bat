@echo off
cd /d "%~dp0"
if not exist .venv (
    echo Membuat virtual environment...
    python -m venv .venv
    call .venv\Scripts\activate.bat
    python -m pip install -r requirements.txt
) else (
    call .venv\Scripts\activate.bat
)
rem Paket opsional (tombol Lewati iklan & mode mengacau pada folder). Gagal dipasang = tidak apa-apa.
python -c "import uiautomation" 2>nul || python -m pip install -q --disable-pip-version-check --timeout 10 --retries 1 uiautomation
echo Memulai maskot... (jika tidak muncul, lihat file error.log)
start "" pythonw main.py
