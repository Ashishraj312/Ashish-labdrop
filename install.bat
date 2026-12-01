@echo off
rem LabDrop installer: bas double-click karo. Secret key aur naam ye khud poochhega.
title LabDrop Installer

where pythonw >nul 2>&1
if errorlevel 1 (
  echo.
  echo Python nahi mila. Pehle Python install karo: python.org se download karo
  echo aur install karte waqt "Add python.exe to PATH" tick karo.
  echo.
  pause
  exit /b 1
)

set "DEST=%LOCALAPPDATA%\LabDrop"
mkdir "%DEST%" 2>nul
copy /Y "%~dp0labdrop.py" "%DEST%\" >nul
copy /Y "%~dp0send.bat" "%DEST%\" >nul

if exist "%DEST%\secret.txt" goto have_secret
echo.
echo Lab ki SECRET KEY daalo. Lab ke SAARE computers par bilkul EK JAISI honi chahiye.
echo Kam se kam 8 characters. Kisi ko batana mat.
powershell -NoProfile -Command "do { $s = Read-Host 'Secret key' } while ($s.Length -lt 8); Set-Content -Path (Join-Path $env:DEST 'secret.txt') -Value $s -NoNewline -Encoding UTF8"
:have_secret

if exist "%DEST%\name.txt" goto have_name
echo.
echo Apna naam daalo. Dusre computer par "Accept from <naam>?" aisa dikhega.
powershell -NoProfile -Command "$n = Read-Host 'Aapka naam'; if (-not $n) { $n = $env:USERNAME }; Set-Content -Path (Join-Path $env:DEST 'name.txt') -Value $n -NoNewline -Encoding UTF8"
:have_name

rem login karte hi apne aap chalu ho
reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v LabDrop /t REG_SZ /d "pythonw \"%DEST%\labdrop.py\" receive" /f >nul

rem firewall rule: admin chahiye. Na ho to Windows pehli baar popup dikhayega, tab Allow dabana.
netsh advfirewall firewall add rule name="LabDrop TCP" dir=in action=allow protocol=TCP localport=5001 profile=any >nul 2>&1
netsh advfirewall firewall add rule name="LabDrop UDP" dir=in action=allow protocol=UDP localport=5002 profile=any >nul 2>&1

start "" pythonw "%DEST%\labdrop.py" receive

echo.
echo ===============================================
echo  LabDrop install ho gaya aur chalu hai.
echo  Bhejne ke liye: file ko send.bat par drag karo.
echo  send.bat yahan hai: %DEST%
echo ===============================================
echo.
pause
