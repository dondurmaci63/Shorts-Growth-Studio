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

python -c "import sys; sys.exit(1 if sys.version_info >= (3, 14) else 0)"
if errorlevel 1 (
  echo [UYARI] Python 3.14 cok yeni, bazi video paketleri henuz desteklemiyor.
  echo Sorun cikarsa Python 3.12 kur: https://www.python.org/downloads/release/python-3128/
)

echo.
echo [1/4] Uygulama kuruluyor...
if not exist .venv python -m venv .venv
call .venv\Scripts\python.exe -m pip install --upgrade pip >nul
call .venv\Scripts\python.exe -m pip install --prefer-binary --timeout 60 --retries 10 --log "%~dp0kurulum_log.txt" -r requirements.txt
if errorlevel 1 goto fail

echo.
echo [2/4] Video motoru (MoneyPrinterTurbo) indiriliyor (~140 MB)...
set /p MPT_SHA=<mpt_version.txt
if exist MoneyPrinterTurbo-%MPT_SHA%\main.py if not exist MoneyPrinterTurbo\main.py ren MoneyPrinterTurbo-%MPT_SHA% MoneyPrinterTurbo
if not exist MoneyPrinterTurbo\main.py (
  where curl.exe >nul 2>nul
  if not errorlevel 1 (
    curl.exe -L --fail --retry 5 --retry-delay 3 -C - -o mpt.zip https://github.com/harry0703/MoneyPrinterTurbo/archive/%MPT_SHA%.zip
  ) else (
    powershell -NoProfile -Command "$ProgressPreference='SilentlyContinue'; Invoke-WebRequest https://github.com/harry0703/MoneyPrinterTurbo/archive/%MPT_SHA%.zip -OutFile mpt.zip"
  )
  if errorlevel 1 goto fail
  echo Arsiv aciliyor...
  powershell -NoProfile -Command "$ProgressPreference='SilentlyContinue'; Expand-Archive mpt.zip -DestinationPath . -Force"
  if errorlevel 1 (
    echo Indirilen dosya bozuk gorunuyor, silip tekrar deneyecegim. install.bat'i tekrar calistir.
    del mpt.zip
    goto fail
  )
  if exist MoneyPrinterTurbo-%MPT_SHA%\main.py ren MoneyPrinterTurbo-%MPT_SHA% MoneyPrinterTurbo
  if not exist MoneyPrinterTurbo\main.py goto fail
  del mpt.zip
)

echo.
echo [3/4] Video motoru kuruluyor (birkac dakika surebilir)...
pushd MoneyPrinterTurbo
if not exist .venv\Scripts\python.exe python -m venv .venv
call .venv\Scripts\python.exe -m pip install --upgrade pip >nul
call .venv\Scripts\python.exe -m pip install --prefer-binary --timeout 60 --retries 10 --log "%~dp0kurulum_log.txt" -r requirements.txt
if errorlevel 1 (
  echo.
  echo Tam paket listesi kurulamadi. Sadece gerekli paketlerle tekrar deniyorum...
  call .venv\Scripts\python.exe -m pip install --prefer-binary --timeout 60 --retries 10 --log "%~dp0kurulum_log.txt" -r "%~dp0mpt_core_requirements.txt"
  if errorlevel 1 (popd & goto fail)
)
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
echo [HATA] Kurulum yarida kaldi.
echo Ayrinti "kurulum_log.txt" dosyasinda. O dosyayi ya da bu ekranin fotografini Claude'a gonder.
echo install.bat'i tekrar calistirirsan kaldigi yerden devam eder.
if exist kurulum_log.txt start "" notepad kurulum_log.txt
echo.
echo Pencere kapanmasin diye acik birakiyorum. Kapatmak icin X'e bas.
cmd /k
