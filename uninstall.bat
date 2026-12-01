@echo off
rem LabDrop hatao. Dhyan: chal rahe saare pythonw programs band ho jaate hain.
taskkill /F /IM pythonw.exe >nul 2>&1
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v LabDrop /f >nul 2>&1
netsh advfirewall firewall delete rule name="LabDrop TCP" >nul 2>&1
netsh advfirewall firewall delete rule name="LabDrop UDP" >nul 2>&1
rmdir /S /Q "%LOCALAPPDATA%\LabDrop" 2>nul
echo LabDrop hata diya.
timeout /t 3 >nul
