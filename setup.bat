@echo off
cd /d "%~dp0"
python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
if not exist config.json copy config.example.json config.json
echo.
echo Kurulum tamam. Simdi config.json dosyasini duzenleyin ve client_secret.json dosyasini bu klasore koyun.
echo Sonra: run_auth.bat
pause
