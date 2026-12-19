@echo off
setlocal
cd /d "%~dp0"
echo ==============================================
echo   Shorts Growth Studio - Kurulum
echo ==============================================

where python >nul 2>nul
if errorlevel 1 (
  echo [HATA] Python bulunamadi. https://www.python.org/downloads/ adresinden Python 3.12 kur.
  echo Kurarken "Add python.exe to PATH" kutusunu isaretlemeyi unutma.
  pause
  exit /b 1
)

python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
if errorlevel 1 (
  echo [HATA] Python 3.11 veya daha yenisi gerekli. Python 3.12 kurmani oneririm.
  pause
  exit /b 1
)

echo.
echo [1/4] Uygulama kuruluyor...
if not exist .venv python -m venv .venv
call .venv\Scripts\python.exe -m pip install --upgrade pip >nul
call .venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail

echo.
echo [2/4] Video motoru (MoneyPrinterTurbo) indiriliyor...
set MPT_SHA=0cf43870f54b0b67e5e1b78c9e374ec0861bb641
if not exist MoneyPrinterTurbo\main.py (
  powershell -NoProfile -Command "Invoke-WebRequest https://github.com/harry0703/MoneyPrinterTurbo/archive/%MPT_SHA%.zip -OutFile mpt.zip"
  if errorlevel 1 goto fail
  powershell -NoProfile -Command "Expand-Archive mpt.zip -DestinationPath . -Force"
  ren MoneyPrinterTurbo-%MPT_SHA% MoneyPrinterTurbo
  del mpt.zip
)

echo.
echo [3/4] Video motoru kuruluyor (birkac dakika surebilir)...
pushd MoneyPrinterTurbo
if not exist .venv python -m venv .venv
call .venv\Scripts\python.exe -m pip install --upgrade pip >nul
call .venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (popd & goto fail)
if not exist config.toml copy config.example.toml config.toml >nul
popd

echo.
echo [4/4] Masaustu kisayolu olusturuluyor...
call .venv\Scripts\python.exe create_shortcuts.py

echo.
echo Kurulum tamam! Masaustundeki "Shorts Growth Studio" simgesine tikla.
pause
exit /b 0

:fail
echo.
echo [HATA] Kurulum yarida kaldi. Yukaridaki hata mesajini Claude'a gonder.
pause
exit /b 1
