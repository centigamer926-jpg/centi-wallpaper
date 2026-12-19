@echo off
setlocal
cd /d "%~dp0"
if not exist "dist\CentiWallpapers\CentiWallpapers.exe" (
  echo Build the app first by running build_exe.bat.
  pause
  exit /b 1
)
set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (
  echo Inno Setup 6 was not found.
  echo Install it from https://jrsoftware.org/isinfo.php, then run this file again.
  pause
  exit /b 1
)
"%ISCC%" installer.iss
if errorlevel 1 goto fail
if exist "output\CentiWallpapers_Setup.exe" (
  echo.
  echo SUCCESS: %CD%\output\CentiWallpapers_Setup.exe
  explorer "output"
  pause
  exit /b 0
)
:fail
echo Installer compilation failed. Check the Inno Setup output above.
pause
exit /b 1
