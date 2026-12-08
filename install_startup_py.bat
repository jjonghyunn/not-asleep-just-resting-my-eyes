@echo off
REM install_startup_py.bat - Python version: register Startup shortcut (pythonw.exe keep_awake.py) and start now
REM 2026-12-08  Jonghyun Park w/ Claude
REM usage: install_startup_py.bat [keep_awake options, e.g. --no-display --interval 30]
REM use this when running a new .exe is blocked but python.exe is allowed (e.g. scheduled python jobs already run)
setlocal
cd /d "%~dp0"

set PYW=
for /f "delims=" %%P in ('where pythonw.exe 2^>nul') do if not defined PYW set PYW=%%P
if not defined PYW (
  echo [ERROR] pythonw.exe not found in PATH. Set it manually, e.g.:
  echo   set PYW=C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python312\pythonw.exe
  echo   then run this script again in the same window.
  exit /b 1
)
echo [..] pythonw: %PYW%

set LNK=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\keep_awake.lnk
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%LNK%'); $s.TargetPath='%PYW%'; $s.Arguments='\"%~dp0keep_awake.py\" %*'; $s.WorkingDirectory='%~dp0'; $s.WindowStyle=7; $s.Description='keep_awake (python) - prevent sleep'; $s.Save()"
if errorlevel 1 (
  echo [ERROR] could not create the shortcut. Manual: Win+R, shell:startup, then create a shortcut to
  echo   "%PYW%" "%~dp0keep_awake.py" %*
  echo   or a logon task:
  echo   schtasks /create /tn keep_awake /sc onlogon /tr "\"%PYW%\" \"%~dp0keep_awake.py\" %*" /f
  exit /b 1
)
echo [OK] Startup shortcut: %LNK%
if not "%~1"=="" echo      arguments: %*

"%PYW%" "%~dp0keep_awake.py" --stop
timeout /t 1 /nobreak >nul
start "" "%PYW%" "%~dp0keep_awake.py" %*
echo [OK] keep_awake (python) started.  verify: tasklist /fi "imagename eq pythonw.exe"
endlocal
