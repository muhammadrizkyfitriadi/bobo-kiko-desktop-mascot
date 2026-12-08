@echo off
rem Membuat satu file .exe (jalankan di Windows). Folder characters (sprite + config
rem tiap karakter) disalin di samping .exe supaya tetap bisa diganti tanpa build ulang.
cd /d "%~dp0"
if not exist .venv (
    python -m venv .venv
    call .venv\Scripts\activate.bat
    python -m pip install -r requirements.txt
) else (
    call .venv\Scripts\activate.bat
)
python -m pip install pyinstaller
pyinstaller --noconsole --onefile --name Mascot main.py
xcopy /E /I /Y characters dist\characters
echo.
echo Selesai. Hasil ada di folder dist\ (Mascot.exe + folder characters)
pause
