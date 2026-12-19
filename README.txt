Centi Wallpapers - Windows 10/11
================================

BUILD THE WINDOWS APP
---------------------
1. Install 64-bit Python 3.10+ and add Python to PATH.
2. Keep mpv.exe in this project folder (it is included in this archive).
3. Double-click build_exe.bat.
4. The portable app is created in dist\CentiWallpapers\.

BUILD THE SETUP INSTALLER
-------------------------
1. Install Inno Setup 6: https://jrsoftware.org/isinfo.php
2. Run build_installer.bat after build_exe.bat has completed.
3. The installer is created at output\CentiWallpapers_Setup.exe.
4. Test installation, desktop shortcut, launch, upgrade, and uninstall on Windows.

The installer uses a per-user location under %LOCALAPPDATA%\Programs, so it does
not require administrator permission. It creates Start Menu and desktop shortcuts.
The desktop shortcut is created automatically.

WALLPAPER PLAYBACK
------------------
MPV is bundled beside CentiWallpapers.exe and launched automatically. There is no
MPV path setting or separate MPV setup step. Keep the entire installed app folder
together; do not move or delete mpv.exe. Supported local video formats depend on
the bundled MPV build. For HTML/web wallpapers, WebView2 Runtime is required.

If a wallpaper fails to start, the app now reports the startup error and includes
the tail of %APPDATA%\CentiWallpapers\player.log. Check that the media file still
exists and that the bundled mpv.exe is present. The app resolves local media paths
before launching MPV and validates the Windows desktop host.

DATA AND UPDATES
----------------
All user data is stored separately from the program files in:
  %APPDATA%\CentiWallpapers\

This includes config.json, downloads, thumbnails, and the wallpaper library.
The installer does not delete or overwrite this folder. Reinstalling, upgrading,
or uninstalling the program leaves these files untouched. Settings are written
atomically to reduce the chance of a damaged config after an interrupted shutdown.

The updater downloads a GitHub Release asset named exactly:
  CentiWallpapers_Setup.exe

Before publishing updates, edit UPDATE_RELEASE_API in centi_wallpapers.py and
replace YOUR_GITHUB_USERNAME with the GitHub account/organization that owns the
public CentiWallpapers repository. Increase APP_VERSION in centi_wallpapers.py
and MyAppVersion in installer.iss to the same version for every release. Build
both files, then publish a release with a tag such as v1.0.1 and attach
CentiWallpapers_Setup.exe. The updater installs over the existing app directory;
user data remains in %APPDATA% and is not touched.

PROJECT FILES
-------------
centi_wallpapers.py   Windows desktop host, player, settings, updater
 downloader.py        Wallpaper downloader and thumbnail cache
ui\                  App interface and bundled artwork
mpv.exe               Bundled playback engine
installer.iss         Inno Setup installer definition
build_exe.bat         Builds the app folder
build_installer.bat   Compiles CentiWallpapers_Setup.exe
