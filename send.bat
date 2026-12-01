@echo off
rem Files isi par drag-and-drop karo, ya: send.bat file1 file2
rem Sirf ek computer ko: send.bat --to PC-07 file.py   |   text: send.bat --text "hello"
python "%LOCALAPPDATA%\LabDrop\labdrop.py" send %*
echo.
pause
