@echo off
rem Akilli Ev Arkadasi + Arduino UNO (Modul 2) - tek tikla baslat
rem
rem Takimin baslat.bat dosyasinin benzeridir; ona DOKUNMAZ. Farki: sesli asistan
rem iot\kopru\arduino_ile_baslat.py ile acilir, boylece salon isigi (serit LED), sicaklik
rem ve termostat Arduino UNO'ya (ya da donanimsiz simulatorumuze) baglanir.
rem Ayar paneli (ev_arkadasi.api) cihazlara ve COM portlarina dokunmaz; yalnizca
rem 127.0.0.1:8765 adresini kullanir. Bu yuzden ikisi cakismaz.
rem
rem Kullanim (cift tikla ya da PowerShell'de):
rem   iot\arduino_ile_baslat.bat                         donanim.json'daki secim (varsayilan: simulator)
rem   iot\arduino_ile_baslat.bat --backend arduino       gercek kart, port otomatik bulunur
rem   iot\arduino_ile_baslat.bat --backend arduino --uno COM7
chcp 65001 >nul
rem Bu dosya iot\ klasorunde; depo koku bir ust klasor.
cd /d "%~dp0.."

if not exist ".venv\Scripts\python.exe" (
    echo Sanal ortam bulunamadi. README.md icindeki Kurulum adimlarini uygulayin.
    pause
    exit /b 1
)
if not exist ".env" (
    echo .env dosyasi yok. .env.example dosyasini .env olarak kopyalayip ElevenLabs anahtarinizi yazin.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -c "import serial" >nul 2>&1
if errorlevel 1 (
    echo Uyari: pyserial kurulu degil. Gercek kart icin bir kez sunu calistirin:
    echo   .venv\Scripts\python -m pip install -r iot\kopru\requirements.txt
    echo Simulator ^(arduino_sim^) pyserial olmadan da calisir.
    echo.
)

start "Ev Arkadasi - Ayar Paneli" cmd /k ".venv\Scripts\python -m ev_arkadasi.api"
timeout /t 3 /nobreak >nul
start "" "http://127.0.0.1:8765"
start "Ev Arkadasi - Sesli Asistan (Arduino)" cmd /k ".venv\Scripts\python iot\kopru\arduino_ile_baslat.py sesli %*"
