@echo off
setlocal
cd /d "%~dp0"
title Shorts Growth Studio - Kurulum
set "LOG=%~dp0kurulum_log.txt"
set "UV=%~dp0tools\uv.exe"
set "UV_LINK_MODE=copy"
set "UV_PYTHON_PREFERENCE=only-managed"
echo ==============================================
echo   Shorts Growth Studio - Kurulum
echo ==============================================
echo Bilgisayarindaki Python'a dokunulmaz. Uygulama kendi Python 3.12'sini kurar.
echo Kurulum yarida kalirsa bu dosyayi tekrar calistir: kaldigi yerden devam eder.
echo.
echo Kurulum %date% %time% > "%LOG%"

echo [1/5] Kurulum araci (uv) hazirlaniyor...
if not exist "%UV%" (
  if not exist tools mkdir tools
  curl.exe -L --fail --retry 5 --retry-delay 3 -o tools\uv.zip https://github.com/astral-sh/uv/releases/download/0.14.0/uv-x86_64-pc-windows-msvc.zip
  if errorlevel 1 (
    powershell -NoProfile -Command "$ProgressPreference='SilentlyContinue'; Invoke-WebRequest https://github.com/astral-sh/uv/releases/download/0.14.0/uv-x86_64-pc-windows-msvc.zip -OutFile tools\uv.zip"
  )
  powershell -NoProfile -Command "$ProgressPreference='SilentlyContinue'; Expand-Archive tools\uv.zip -DestinationPath tools -Force"
  del tools\uv.zip 2>nul
)
if not exist "%UV%" (
  echo uv indirilemedi. Internet baglantini kontrol et. >> "%LOG%"
  goto fail
)

echo.
echo [2/5] Python 3.12 ve uygulama paketleri kuruluyor...
call :ensure_venv "%~dp0.venv"
if errorlevel 1 goto fail
"%UV%" pip install --python .venv\Scripts\python.exe -r requirements.txt
if errorlevel 1 (
  "%UV%" pip install --python .venv\Scripts\python.exe -r requirements.txt >> "%LOG%" 2>&1
  if errorlevel 1 goto fail
)

echo.
echo [3/5] Video motoru (MoneyPrinterTurbo) indiriliyor (~140 MB)...
set /p MPT_SHA=<mpt_version.txt
if exist MoneyPrinterTurbo-%MPT_SHA%\main.py if not exist MoneyPrinterTurbo\main.py ren MoneyPrinterTurbo-%MPT_SHA% MoneyPrinterTurbo
if not exist MoneyPrinterTurbo\main.py (
  curl.exe -L --fail --retry 5 --retry-delay 3 -C - -o mpt.zip https://github.com/harry0703/MoneyPrinterTurbo/archive/%MPT_SHA%.zip
  if errorlevel 1 (
    powershell -NoProfile -Command "$ProgressPreference='SilentlyContinue'; Invoke-WebRequest https://github.com/harry0703/MoneyPrinterTurbo/archive/%MPT_SHA%.zip -OutFile mpt.zip"
  )
  echo Arsiv aciliyor...
  powershell -NoProfile -Command "$ProgressPreference='SilentlyContinue'; Expand-Archive mpt.zip -DestinationPath . -Force"
  if errorlevel 1 (
    echo Indirilen motor arsivi bozuk, silindi. Tekrar calistir. >> "%LOG%"
    del mpt.zip 2>nul
    goto fail
  )
  if exist MoneyPrinterTurbo-%MPT_SHA%\main.py ren MoneyPrinterTurbo-%MPT_SHA% MoneyPrinterTurbo
  if not exist MoneyPrinterTurbo\main.py goto fail
  del mpt.zip 2>nul
)

echo.
echo [4/5] Video motoru paketleri kuruluyor (ilk seferde birkac dakika surer)...
call :ensure_venv "%~dp0MoneyPrinterTurbo\.venv"
if errorlevel 1 goto fail
set "MPY=MoneyPrinterTurbo\.venv\Scripts\python.exe"
"%UV%" pip install --python %MPY% -r MoneyPrinterTurbo\requirements.txt
if errorlevel 1 (
  echo.
  echo Tam paket listesi kurulamadi, sadece gerekli paketlerle deniyorum...
  "%UV%" pip install --python %MPY% -r MoneyPrinterTurbo\requirements.txt >> "%LOG%" 2>&1
  "%UV%" pip install --python %MPY% -r mpt_core_requirements.txt
  if errorlevel 1 (
    "%UV%" pip install --python %MPY% -r mpt_core_requirements.txt >> "%LOG%" 2>&1
    goto fail
  )
)
if not exist MoneyPrinterTurbo\config.toml copy MoneyPrinterTurbo\config.example.toml MoneyPrinterTurbo\config.toml >nul

echo.
echo [5/5] Masaustu kisayolu olusturuluyor...
.venv\Scripts\python.exe create_shortcuts.py
if errorlevel 1 (
  .venv\Scripts\python.exe create_shortcuts.py >> "%LOG%" 2>&1
  goto fail
)

echo.
echo ==============================================
echo   Kurulum tamam! Masaustundeki "Shorts Growth Studio" simgesine tikla.
echo ==============================================
echo Kurulum basarili %date% %time% >> "%LOG%"
pause
exit /b 0

:ensure_venv
rem Creates a Python 3.12 environment; replaces one made with another Python version.
if exist "%~1\Scripts\python.exe" (
  "%~1\Scripts\python.exe" -c "import sys; sys.exit(0 if sys.version_info[:2] == (3, 12) else 1)" >nul 2>nul
  if not errorlevel 1 exit /b 0
  echo Eski Python ortami bulundu, 3.12 ile yeniden kuruluyor...
  rmdir /s /q "%~1"
)
"%UV%" venv --seed --python 3.12 "%~1"
if errorlevel 1 (
  "%UV%" venv --seed --python 3.12 "%~1" >> "%LOG%" 2>&1
  exit /b 1
)
exit /b 0

:fail
echo.
echo [HATA] Kurulum yarida kaldi.
echo Ayrinti "kurulum_log.txt" dosyasinda, simdi Not Defteri'nde aciliyor.
echo O dosyayi ya da bu ekranin fotografini Claude'a gonder.
echo install.bat'i tekrar calistirirsan kaldigi yerden devam eder.
start "" notepad "%LOG%"
echo.
echo Pencere acik kalacak. Kapatmak icin sag ustteki X'e bas.
cmd /k
