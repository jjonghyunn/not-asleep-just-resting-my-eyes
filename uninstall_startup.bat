@echo off
REM uninstall_startup.bat - stop keep_awake (python) and remove autostart (files are kept)
REM 2026-12-08  Jonghyun Park w/ Claude
setlocal
cd /d "%~dp0"

set PYW=
for /f "delims=" %%P in ('where pythonw.exe 2^>nul') do if not defined PYW set PYW=%%P
if defined PYW "%PYW%" "%~dp0keep_awake.py" --stop

set LNK=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\keep_awake.lnk
if exist "%LNK%" (
  del "%LNK%"
  echo [OK] removed %LNK%
) else (
  echo [--] no Startup shortcut found
)
schtasks /query /tn keep_awake >nul 2>&1 && schtasks /delete /tn keep_awake /f
echo [OK] keep_awake stopped.
endlocal
