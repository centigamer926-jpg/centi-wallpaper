@echo off
setlocal
 title Build Centi Wallpapers
cd /d "%~dp0"

echo [1/3] Installing build tools...
python -m pip install --upgrade pyinstaller pywebview pystray pillow
if errorlevel 1 goto fail

if not exist "mpv.exe" (
  echo ERROR: mpv.exe is missing from the project folder.
  goto fail
)

echo [2/3] Building CentiWallpapers.exe...
python -m PyInstaller --noconfirm --clean --noconsole --onedir --name CentiWallpapers --icon icon.ico ^
  --add-data "ui;ui" --collect-all webview --hidden-import pystray._win32 ^
  centi_wallpapers.py
if errorlevel 1 goto fail

copy /y "mpv.exe" "dist\CentiWallpapers\mpv.exe" >nul
if errorlevel 1 goto fail
if not exist "dist\CentiWallpapers\mpv.exe" goto fail

echo [3/3] App build complete.
echo App folder: %CD%\dist\CentiWallpapers
echo Next: run build_installer.bat to create CentiWallpapers_Setup.exe.
explorer "dist\CentiWallpapers"
pause
exit /b 0
:fail
echo.
echo BUILD FAILED. Check Python, pip, and the error above.
pause
exit /b 1
