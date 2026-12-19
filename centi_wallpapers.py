"""
Centi Wallpapers - live wallpaper manager for Windows 10/11

Needs:    Python 3.9+  and  mpv.exe (https://mpv.io)
For HTML / web-page wallpapers also:   pip install pywebview
For the tray icon (optional):          pip install pystray pillow

Run:  python centi_wallpapers.py

Wallpaper types
  Video / GIF / image   -> mpv, GPU-decoded (lowest usage)
  Folder                -> shuffled slideshow / playlist
  Video URL             -> mpv (YouTube works if yt-dlp is installed)
  HTML file             -> your own .html/.js/.css wallpaper (WebView2)
  Web page URL          -> any website / web app (WebView2)

Low usage: video is paused (~0%) when an app covers the desktop, screen is locked
or on battery. HTML/web wallpapers are FROZEN the same way (whole process tree
suspended), so they use ~0% while hidden too.
"""
import ctypes
import hashlib
import importlib.util
import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid
import urllib.request
import urllib.error
from ctypes import wintypes
from urllib.parse import urlparse

if os.name != "nt":
    sys.exit("Centi Wallpapers only runs on Windows.")

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

user32, kernel32, ntdll = ctypes.windll.user32, ctypes.windll.kernel32, ctypes.windll.ntdll

# ------------------------------------------------------------------ win32 setup
H, D = wintypes.HWND, wintypes.DWORD
user32.FindWindowW.restype = H
user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
user32.FindWindowExW.restype = H
user32.FindWindowExW.argtypes = [H, H, wintypes.LPCWSTR, wintypes.LPCWSTR]
user32.GetForegroundWindow.restype = H
user32.GetClassNameW.argtypes = [H, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowRect.argtypes = [H, ctypes.POINTER(wintypes.RECT)]
user32.GetClientRect.argtypes = [H, ctypes.POINTER(wintypes.RECT)]
user32.IsIconic.argtypes = [H]
user32.GetWindowThreadProcessId.argtypes = [H, ctypes.POINTER(D)]
user32.IsWindowVisible.argtypes = [H]
user32.MonitorFromWindow.restype = wintypes.HANDLE
user32.MonitorFromWindow.argtypes = [H, D]
user32.SendMessageTimeoutW.argtypes = [H, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
                                       wintypes.UINT, wintypes.UINT, ctypes.POINTER(wintypes.WPARAM)]
user32.OpenInputDesktop.restype = wintypes.HANDLE
user32.CloseDesktop.argtypes = [wintypes.HANDLE]
user32.SetParent.argtypes = [H, H]
user32.MoveWindow.argtypes = [H, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.BOOL]
user32.ShowWindow.argtypes = [H, ctypes.c_int]
user32.SetWindowLongPtrW.argtypes = [H, ctypes.c_int, ctypes.c_ssize_t]
user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
ENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, H, wintypes.LPARAM)
user32.EnumWindows.argtypes = [ENUMPROC, wintypes.LPARAM]
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.OpenProcess.argtypes = [D, wintypes.BOOL, D]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
kernel32.CreateToolhelp32Snapshot.argtypes = [D, D]
ntdll.NtSuspendProcess.argtypes = [wintypes.HANDLE]
ntdll.NtResumeProcess.argtypes = [wintypes.HANDLE]


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", D), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT), ("dwFlags", D)]


class POWER(ctypes.Structure):
    _fields_ = [("AC", ctypes.c_ubyte), ("Flag", ctypes.c_ubyte), ("Pct", ctypes.c_ubyte),
                ("Sys", ctypes.c_ubyte), ("Life", D), ("Full", D)]


class PE32(ctypes.Structure):
    _fields_ = [("dwSize", D), ("cnt", D), ("pid", D), ("heap", ctypes.c_void_p), ("mod", D),
                ("thr", D), ("ppid", D), ("pri", ctypes.c_long), ("flags", D), ("exe", ctypes.c_wchar * 260)]


user32.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MONITORINFO)]
kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PE32)]
kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PE32)]
SHELL = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd",
         "SHELLDLL_DefView", "XamlExplorerHostIslandWindow"}


def wallpaper_host():
    """Window that lives behind the desktop icons."""
    progman = user32.FindWindowW("Progman", None)
    res = wintypes.WPARAM()
    user32.SendMessageTimeoutW(progman, 0x052C, 0xD, 1, 0, 1000, ctypes.byref(res))
    found = []

    @ENUMPROC
    def cb(hwnd, _):
        if user32.FindWindowExW(hwnd, None, "SHELLDLL_DefView", None):
            w = user32.FindWindowExW(None, hwnd, "WorkerW", None)
            if w:
                found.append(w)
        return True

    user32.EnumWindows(cb, 0)
    return found[0] if found else (user32.FindWindowExW(progman, None, "WorkerW", None) or progman)


def desktop_covered():
    hwnd = user32.GetForegroundWindow()
    if not hwnd or not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
        return False
    buf = ctypes.create_unicode_buffer(64)
    user32.GetClassNameW(hwnd, buf, 64)
    if buf.value in SHELL:
        return False
    r = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    if not user32.GetMonitorInfoW(user32.MonitorFromWindow(hwnd, 2), ctypes.byref(mi)):
        return False
    w = mi.rcWork
    return r.left <= w.left + 1 and r.top <= w.top + 1 and r.right >= w.right - 1 and r.bottom >= w.bottom - 1


def app_in_focus():
    """True when the user is working in a normal app window (not the desktop, not this app itself)."""
    hwnd = user32.GetForegroundWindow()
    if not hwnd or not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
        return False
    buf = ctypes.create_unicode_buffer(64)
    user32.GetClassNameW(hwnd, buf, 64)
    if buf.value in SHELL:
        return False
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value != os.getpid()


def screen_locked():
    h = user32.OpenInputDesktop(0, False, 0x0100)
    if not h:
        return True
    user32.CloseDesktop(h)
    return False


def on_battery():
    p = POWER()
    kernel32.GetSystemPowerStatus(ctypes.byref(p))
    return p.AC == 0


def refresh_desktop():
    user32.SystemParametersInfoW(0x0014, 0, None, 0x02)


def process_tree(root):
    snap = kernel32.CreateToolhelp32Snapshot(2, 0)
    procs, e = {}, PE32()
    e.dwSize = ctypes.sizeof(PE32)
    ok = kernel32.Process32FirstW(snap, ctypes.byref(e))
    while ok:
        procs[e.pid] = e.ppid
        ok = kernel32.Process32NextW(snap, ctypes.byref(e))
    kernel32.CloseHandle(snap)
    out, grew = [root], True
    while grew:
        grew = False
        for pid, ppid in procs.items():
            if ppid in out and pid not in out:
                out.append(pid)
                grew = True
    return out


def suspend_pids(pids, suspend):
    for pid in pids:
        h = kernel32.OpenProcess(0x0800, False, pid)  # PROCESS_SUSPEND_RESUME
        if h:
            (ntdll.NtSuspendProcess if suspend else ntdll.NtResumeProcess)(h)
            kernel32.CloseHandle(h)


# ------------------------------------------------------------------ HTML host (child process)
def html_host(target):
    """Runs a frameless WebView2 window and embeds it behind the desktop icons."""
    import webview
    url = os.path.abspath(target) if os.path.exists(target) else target
    title = f"LiveWallHtml{os.getpid()}"
    webview.create_window(title, url, frameless=True, width=800, height=600, x=-30000, y=-30000)

    def attach():
        hwnd = None
        for _ in range(100):
            hwnd = user32.FindWindowW(None, title)
            if hwnd:
                break
            time.sleep(0.1)
        if not hwnd:
            return
        host = wallpaper_host()
        user32.SetWindowLongPtrW(hwnd, -16, 0x40000000 | 0x10000000)  # WS_CHILD | WS_VISIBLE
        user32.SetParent(hwnd, host)
        rc = wintypes.RECT()
        user32.GetClientRect(host, ctypes.byref(rc))
        user32.MoveWindow(hwnd, 0, 0, rc.right, rc.bottom, True)
        user32.ShowWindow(hwnd, 5)

    webview.start(attach)


# ------------------------------------------------------------------ config & library
FROZEN = getattr(sys, "frozen", False)
APP_DIR = os.path.dirname(sys.executable) if FROZEN else os.path.dirname(os.path.abspath(__file__))
APPDIR = os.path.join(os.environ.get("APPDATA", "."), "CentiWallpapers")
_OLD = os.path.join(os.environ.get("APPDATA", "."), "LiveWall")
if os.path.isdir(_OLD) and not os.path.exists(APPDIR):   # keep library/downloads from the old name
    try:
        os.rename(_OLD, APPDIR)
    except OSError:
        pass
THUMBDIR = os.path.join(APPDIR, "thumbs")
CFG_PATH = os.path.join(APPDIR, "config.json")
LOG_PATH = os.path.join(APPDIR, "player.log")
PIPE = r"\\.\pipe\centi-wallpapers-mpv"
DLDIR = os.path.join(APPDIR, "downloads")
os.makedirs(THUMBDIR, exist_ok=True)
os.makedirs(DLDIR, exist_ok=True)

DEFAULTS = {"library": [], "current": None, "history": [], "pause_fullscreen": True, "pause_lock": True,
            "pause_battery": False, "mute": True, "mute_in_apps": True, "animations": True, "banner": "",
            "volume": 50, "scale": "Fill", "dl_quality": "HD", "playback": "Loop", "perf": "Balanced",
            "autostart": False, "mpv_path": "", "update_skipped": ""}
MEDIA_EXT = {".mp4", ".mkv", ".webm", ".mov", ".avi", ".gif", ".jpg", ".jpeg", ".png", ".webp", ".bmp"}
IMG_EXT = {".gif", ".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def load_cfg():
    cfg = dict(DEFAULTS)
    try:
        with open(CFG_PATH, encoding="utf-8") as f:
            cfg.update(json.load(f))
    except Exception:
        pass
    cfg["library"] = [as_item(i) for i in cfg["library"]]
    cfg["current"] = as_item(cfg["current"]) if cfg["current"] else None
    return cfg


def save_cfg(cfg):
    """Write settings atomically so an interrupted update/shutdown cannot truncate them."""
    tmp = CFG_PATH + ".tmp"
    try:
        os.makedirs(APPDIR, exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=1, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, CFG_PATH)
    except OSError:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass


def as_item(x):
    """Accept old-style entries (plain strings / dicts without a type)."""
    if isinstance(x, str):
        x = {"src": x, "name": os.path.basename(x)}
    if "type" not in x:
        s = x["src"]
        x["type"] = "folder" if os.path.isdir(s) else "stream" if s.startswith("http") else "media"
    x.setdefault("id", uuid.uuid4().hex[:8])
    x.setdefault("cat", "Anime")
    x.setdefault("fav", False)
    return x


def set_autostart(on):
    import winreg
    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run",
                         0, winreg.KEY_SET_VALUE)
    try:
        if on:
            exe = sys.executable
            if FROZEN:
                cmd = f'"{exe}" --autostart'
            else:
                if exe.lower().endswith("python.exe"):
                    exe = exe[:-10] + "pythonw.exe"
                cmd = f'"{exe}" "{os.path.abspath(__file__)}" --autostart'
            winreg.SetValueEx(key, "CentiWallpapers", 0, winreg.REG_SZ, cmd)
        else:
            for name in ("CentiWallpapers", "LiveWallStudio"):
                try:
                    winreg.DeleteValue(key, name)
                except FileNotFoundError:
                    pass
    finally:
        winreg.CloseKey(key)


def find_mpv(cfg=None):
    # MPV is bundled with Centi Wallpapers. Never ask the user to configure it.
    here = APP_DIR
    candidates = [
        os.path.join(here, "mpv.exe"),
        os.path.join(os.path.dirname(sys.executable), "mpv.exe") if FROZEN else "",
        os.path.join(here, "mpv", "mpv.exe"),
        shutil.which("mpv"),
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            return os.path.abspath(path)
    return None


# ------------------------------------------------------------------ thumbnails
def thumb_path(item):
    src = item["src"]
    try:
        stamp = str(os.path.getmtime(src))
    except OSError:
        stamp = ""
    return os.path.join(THUMBDIR, hashlib.sha1((src + stamp).encode()).hexdigest()[:16] + ".jpg")


def make_thumb(mpv, item, out):
    """Grab one frame with mpv and scale it to 512px wide (JPEG)."""
    src = item["src"]
    if os.path.isdir(src):
        files = sorted(f for f in os.listdir(src) if os.path.splitext(f)[1].lower() in MEDIA_EXT)
        if not files:
            return False
        src = os.path.join(src, files[0])
    tmp = tempfile.mkdtemp(dir=THUMBDIR)
    try:
        cmd = [mpv, src, "--no-config", "--no-audio", "--hwdec=no", "--vo=image", "--vo-image-format=jpg", "--vo-image-jpeg-quality=80",
               f"--vo-image-outdir={tmp}", "--frames=1", "--vf=scale=512:-2", "--terminal=no"]
        if os.path.splitext(src)[1].lower() not in IMG_EXT:
            cmd.append("--start=10%")
        subprocess.run(cmd, timeout=30, creationflags=0x08000000,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        pngs = [f for f in os.listdir(tmp) if f.endswith(".jpg")]
        if pngs:
            shutil.move(os.path.join(tmp, sorted(pngs)[0]), out)
            return True
    except Exception:
        pass
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return False


# ------------------------------------------------------------------ player engine
PERF = {"Battery Saver": ["--vd-lavc-fast", "--vd-lavc-skiploopfilter=nonref"],
        "Balanced": [],
        "High Quality": ["--scale=spline36", "--cscale=spline36", "--dscale=mitchell",
                         "--correct-downscaling=yes", "--sigmoid-upscaling=yes", "--dither-depth=auto"]}


def playback_args(item, cfg):
    pb, folder = cfg.get("playback", "Loop"), item["type"] == "folder"
    if pb == "Play once":
        return (["--loop-playlist=no", "--image-display-duration=30", "--keep-open=yes"] if folder
                else ["--loop-file=no", "--keep-open=yes", "--image-display-duration=inf"])
    base = (["--loop-playlist=inf", "--image-display-duration=30"] if folder
            else ["--loop-file=inf", "--image-display-duration=inf"])
    return base + (["--shuffle"] if folder and pb == "Shuffle" else [])


class Engine:
    def __init__(self):
        self.proc, self.kind, self.paused, self.log, self.frozen, self.muted = None, None, False, None, [], False

    def running(self):
        return self.proc is not None and self.proc.poll() is None

    def _open_log(self):
        self.log = open(LOG_PATH, "w", encoding="utf-8", errors="replace")

    def start_mpv(self, mpv, item, cfg):
        self.stop(repaint=False)
        src = item["src"]
        if not (src.startswith(("http://", "https://"))):
            src = os.path.abspath(os.path.expanduser(src))
            if not os.path.exists(src):
                raise FileNotFoundError(f"Wallpaper file does not exist: {src}")
        host = int(wallpaper_host())
        if not host:
            raise RuntimeError("Windows desktop wallpaper host could not be found. Restart Windows Explorer and try again.")
        args = [mpv, src, f"--wid={host}", f"--input-ipc-server={PIPE}",
                "--hwdec=auto-safe", "--vo=gpu", "--gpu-context=d3d11",
                "--scale=bilinear", "--dscale=bilinear", "--cscale=bilinear",
                "--interpolation=no", "--deband=no", "--dither-depth=no",
                "--correct-downscaling=no", "--sigmoid-upscaling=no",
                "--video-sync=audio", "--framedrop=vo", "--cache=no",
                "--demuxer-readahead-secs=2", "--vd-lavc-threads=2",
                "--no-osc", "--no-osd-bar", "--osd-level=0", "--no-input-default-bindings",
                "--no-input-cursor", "--cursor-autohide=always", "--no-border", "--ontop=no",
                "--idle=no", "--keep-open=no", "--audio-buffer=0.1", "--no-config", "--msg-level=all=warn", "--terminal=no"]
        args += playback_args(item, cfg)
        args += ["--no-audio"] if cfg["mute"] else [f"--volume={int(cfg['volume'])}"]
        args += {"Fill": ["--panscan=1.0"], "Fit": ["--panscan=0"],
                 "Stretch": ["--keepaspect=no"]}.get(cfg["scale"], ["--panscan=1.0"])
        args += PERF.get(cfg.get("perf"), [])
        self._open_log()
        try:
            self.proc = subprocess.Popen(args, stdout=self.log, stderr=subprocess.STDOUT,
                                         creationflags=0x08000000 | 0x00004000,
                                         cwd=os.path.dirname(mpv))
        except Exception:
            if self.log:
                self.log.close()
                self.log = None
            raise
        self.kind, self.paused, self.muted = "mpv", False, False

    def start_html(self, item):
        self.stop(repaint=False)
        base = [sys.executable] if FROZEN else [sys.executable, os.path.abspath(__file__)]
        self._open_log()
        self.proc = subprocess.Popen(base + ["--html-host", item["src"]], stdout=self.log,
                                     stderr=subprocess.STDOUT, creationflags=0x08000000 | 0x00004000)
        self.kind, self.paused, self.frozen = "html", False, []

    def send(self, *commands):
        try:
            with open(PIPE, "wb", buffering=0) as f:
                for c in commands:
                    f.write((json.dumps({"command": c}) + "\n").encode())
            return True
        except OSError:
            return False

    def set_pause(self, state):
        if not self.running() or state == self.paused:
            return
        if self.kind == "mpv":
            if self.send(["set_property", "pause", bool(state)]):
                self.paused = bool(state)
        elif state:
            self.frozen = process_tree(self.proc.pid)
            suspend_pids(self.frozen, True)
            self.paused = True
        else:
            suspend_pids(self.frozen, False)
            self.frozen, self.paused = [], False

    def set_mute(self, state):
        if self.running() and self.kind == "mpv" and state != self.muted:
            if self.send(["set_property", "mute", bool(state)]):
                self.muted = bool(state)

    def set_scale(self, mode):
        if self.kind == "mpv":
            pan, keep = {"Fill": (1.0, True), "Fit": (0.0, True), "Stretch": (0.0, False)}[mode]
            self.send(["set_property", "panscan", pan], ["set_property", "keepaspect", keep])

    def stop(self, repaint=True):
        if self.proc is not None:
            if self.kind == "html":
                if self.paused:
                    suspend_pids(self.frozen, False)
                subprocess.run(["taskkill", "/PID", str(self.proc.pid), "/T", "/F"], creationflags=0x08000000,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            elif self.running():
                self.proc.terminate()
                try:
                    self.proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
        self.proc, self.paused, self.frozen = None, False, []
        if self.log:
            self.log.close()
            self.log = None
        if repaint:
            refresh_desktop()

    @staticmethod
    def log_tail(n=12):
        try:
            with open(LOG_PATH, encoding="utf-8", errors="replace") as f:
                return "".join(f.readlines()[-n:]).strip()
        except OSError:
            return ""


# ------------------------------------------------------------------ backend for the web UI
import base64
import mimetypes
import re

import downloader

try:
    import webview
except ImportError:
    webview = None

UI_DIR = os.path.join(getattr(sys, "_MEIPASS", APP_DIR), "ui")
DESC = {"media": "Video / image", "folder": "Slideshow folder", "stream": "Video URL",
        "html": "HTML wallpaper", "web": "Web page"}
BOOL_KEYS = {"pause_fullscreen", "pause_lock", "pause_battery", "mute_in_apps", "animations", "autostart"}
CATS = {"Anime", "Nature", "Gaming", "Abstract"}
MEDIA_TYPES = ("Video / images (*.mp4;*.mkv;*.webm;*.mov;*.avi;*.gif;*.jpg;*.jpeg;*.png;*.webp;*.bmp)",
                "All files (*.*)")


def pick_media_files(initial_dir=""):
    """Open the standard Windows file picker without relying on WebView dialogs."""
    from ctypes import wintypes

    class OPENFILENAMEW(ctypes.Structure):
        _fields_ = [
            ("lStructSize", wintypes.DWORD), ("hwndOwner", wintypes.HWND),
            ("hInstance", wintypes.HINSTANCE), ("lpstrFilter", wintypes.LPCWSTR),
            ("lpstrCustomFilter", wintypes.LPWSTR), ("nMaxCustFilter", wintypes.DWORD),
            ("nFilterIndex", wintypes.DWORD), ("lpstrFile", wintypes.LPWSTR),
            ("nMaxFile", wintypes.DWORD), ("lpstrFileTitle", wintypes.LPWSTR),
            ("nMaxFileTitle", wintypes.DWORD), ("lpstrInitialDir", wintypes.LPCWSTR),
            ("lpstrTitle", wintypes.LPCWSTR), ("Flags", wintypes.DWORD),
            ("nFileOffset", wintypes.WORD), ("nFileExtension", wintypes.WORD),
            ("lpstrDefExt", wintypes.LPCWSTR), ("lCustData", wintypes.LPARAM),
            ("lpfnHook", ctypes.c_void_p), ("lpTemplateName", wintypes.LPCWSTR),
            ("pvReserved", ctypes.c_void_p), ("dwReserved", wintypes.DWORD),
            ("FlagsEx", wintypes.DWORD),
        ]

    file_buffer = ctypes.create_unicode_buffer(32768)
    filter_text = (
        "Video and image files\0*.mp4;*.mkv;*.webm;*.mov;*.avi;*.wmv;*.m4v;"
        "*.gif;*.jpg;*.jpeg;*.png;*.webp;*.bmp\0All files\0*.*\0\0"
    )
    ofn = OPENFILENAMEW()
    ofn.lStructSize = ctypes.sizeof(OPENFILENAMEW)
    ofn.lpstrFilter = filter_text
    ofn.nFilterIndex = 1
    ofn.lpstrFile = ctypes.cast(file_buffer, wintypes.LPWSTR)
    ofn.nMaxFile = len(file_buffer)
    ofn.lpstrInitialDir = initial_dir if initial_dir and os.path.isdir(initial_dir) else None
    ofn.lpstrTitle = "Select video, GIF or image wallpapers"
    # Explorer-style multi-select, existing files only, and don't change process CWD.
    ofn.Flags = 0x00080000 | 0x00000200 | 0x00001000 | 0x00000800 | 0x00000008
    if not ctypes.windll.comdlg32.GetOpenFileNameW(ctypes.byref(ofn)):
        error = ctypes.windll.comdlg32.CommDlgExtendedError()
        if error:
            raise OSError("Windows file picker failed (dialog error %s)." % error)
        return []
    parts = list(file_buffer[:].split("\0"))
    parts = [part for part in parts if part]
    if len(parts) > 1 and os.path.isdir(parts[0]):
        return [os.path.join(parts[0], name) for name in parts[1:]]
    return [parts[0]] if parts else []


class FT(ctypes.Structure):
    _fields_ = [("lo", wintypes.DWORD), ("hi", wintypes.DWORD)]


class PMC(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD), ("peak", ctypes.c_size_t),
                ("ws", ctypes.c_size_t), ("a", ctypes.c_size_t), ("b", ctypes.c_size_t),
                ("c", ctypes.c_size_t), ("d", ctypes.c_size_t), ("pf", ctypes.c_size_t),
                ("ppf", ctypes.c_size_t)]


kernel32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(FT)] * 4
kernel32.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]


def proc_usage(pids):
    """(total cpu seconds, working-set bytes) of the given processes."""
    cpu, ram = 0.0, 0
    for pid in pids:
        h = kernel32.OpenProcess(0x1410, False, pid)
        if not h:
            continue
        c, e, k, u = FT(), FT(), FT(), FT()
        if kernel32.GetProcessTimes(h, ctypes.byref(c), ctypes.byref(e), ctypes.byref(k), ctypes.byref(u)):
            cpu += (((k.hi << 32) | k.lo) + ((u.hi << 32) | u.lo)) / 1e7
        pm = PMC()
        pm.cb = ctypes.sizeof(PMC)
        if kernel32.K32GetProcessMemoryInfo(h, ctypes.byref(pm), pm.cb):
            ram += pm.ws
        kernel32.CloseHandle(h)
    return cpu, ram


def foreground_state():
    """-> (user is in a normal app, that app covers the desktop). One cheap call set."""
    hwnd = user32.GetForegroundWindow()
    if not hwnd or not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
        return False, False
    buf = ctypes.create_unicode_buffer(64)
    user32.GetClassNameW(hwnd, buf, 64)
    if buf.value in SHELL:
        return False, False
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    r = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    covered = False
    if user32.GetMonitorInfoW(user32.MonitorFromWindow(hwnd, 2), ctypes.byref(mi)):
        w = mi.rcWork
        covered = r.left <= w.left + 1 and r.top <= w.top + 1 and r.right >= w.right - 1 and r.bottom >= w.bottom - 1
    return pid.value != os.getpid(), covered


def style_titlebar(title):
    """Dark title bar so the window frame matches the design."""
    try:
        for _ in range(40):
            hwnd = user32.FindWindowW(None, title)
            if hwnd:
                break
            time.sleep(0.15)
        else:
            return
        dwm = ctypes.windll.dwmapi
        v = ctypes.c_int(1)
        dwm.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(v), 4)
        col = ctypes.c_int(0x11090B)  # BGR of #0b0911
        dwm.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(col), 4)
    except Exception:
        pass


TITLE = "Centi Wallpapers"
APP_VERSION = "1.0.1"
# Set this to the public GitHub repository that hosts your Releases.
# Example: "https://api.github.com/repos/yourname/CentiWallpapers/releases/latest"
UPDATE_RELEASE_API = "https://api.github.com/repos/centigamer926-jpg/centi-wallpaper/releases/latest"
UPDATE_ASSET_NAME = "CentiWallpapers_Setup.exe"
DOWNLOADS = os.path.join(os.path.expanduser("~"), "Downloads")


class Core:
    """Everything the UI can do. Held privately by Api so pywebview does not inspect it."""

    def __init__(self):
        self.cfg = load_cfg()
        self.engine = Engine()
        self.window, self.tray = None, None
        self.ready, self.ui_visible, self.quitting = False, True, False
        self.manual_pause, self._lock, self._batt = False, False, False
        self.status = ("Ready to set live wallpaper", "ready")
        self.uris, self.queued, self.q = {}, set(), queue.Queue()
        self._stat, self._stats_txt, self._banner = None, "", (None, None)
        self.downloading, self.feat_busy = set(), set()
        self.dl_slots = threading.Semaphore(2)

    # ---- helpers
    def push(self, fn, *args):
        if not (self.ready and self.window):
            return
        try:
            self.window.evaluate_js(f"window.{fn}&&window.{fn}({','.join(json.dumps(a) for a in args)})")
        except Exception:
            pass

    def find(self, iid):
        return next((i for i in self.cfg["library"] if i["id"] == iid), None)

    def thumb_uri(self, it):
        if it["id"] in self.uris:
            return self.uris[it["id"]]
        p = thumb_path(it)
        if os.path.exists(p):
            with open(p, "rb") as f:
                uri = "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()
            self.uris[it["id"]] = uri
            return uri
        if it["type"] in ("media", "folder") and it["id"] not in self.queued:
            self.queued.add(it["id"])
            self.q.put(it)
        return None

    def view(self, it):
        return {"id": it["id"], "name": it["name"], "type": it["type"], "cat": it.get("cat", "Anime"),
                "fav": bool(it.get("fav")), "desc": DESC[it["type"]], "thumb": self.thumb_uri(it)}

    def banner_uri(self):
        path = self.cfg.get("banner")
        if not path or not os.path.exists(path):
            return None
        if self._banner[0] != path:
            mime = mimetypes.guess_type(path)[0] or "image/jpeg"
            with open(path, "rb") as f:
                self._banner = (path, f"data:{mime};base64," + base64.b64encode(f.read()).decode())
        return self._banner[1]

    def history_ids(self):
        lib = self.cfg["library"]
        out = []
        for s in self.cfg["history"]:
            it = next((i for i in lib if i["src"] == s), None)
            if it:
                out.append(it["id"])
        return out

    def state(self):
        c, lib = self.cfg, self.cfg["library"]
        cur = c.get("current")
        cur_item = next((i for i in lib if cur and i["src"] == cur["src"]), None)
        return {
            "library": [self.view(i) for i in lib],
            "history": self.history_ids(),
            "owned": [i["origin"] for i in lib if i.get("origin")],
            "current": cur_item["id"] if cur_item else None,
            "playing": self.engine.running(),
            "status": {"text": self.status[0], "kind": self.status[1]},
            "stats": self._stats_txt,
            "banner": self.banner_uri(),
            "settings": {**{k: c[k] for k in BOOL_KEYS}, "sound": not c["mute"], "playback": c["playback"],
                         "perf": c["perf"], "scale": c["scale"], "volume": c["volume"], "dl_quality": c["dl_quality"],
                         },
        }

    def set_status(self, text, kind):
        if (text, kind) != self.status:
            self.status = (text, kind)
            if self.ui_visible:
                self.push("onStatus", text, kind)

    # ---- library
    def add(self, src, kind, name=None, cat=None, origin=None):
        if any(i["src"] == src for i in self.cfg["library"]):
            return None
        name = name or os.path.basename(src.rstrip("\\/")) or src
        item = as_item({"src": src, "type": kind, "name": name, "cat": cat if cat in CATS else "Anime", "fav": False})
        if origin:
            item["origin"] = origin
        self.cfg["library"].append(item)
        return item

    # ---- featured thumbnails (cached forever in the thumbs folder)
    @staticmethod
    def feat_thumb_path(url):
        return os.path.join(THUMBDIR, "f-" + hashlib.sha1(url.encode()).hexdigest()[:16] + ".jpg")

    def feat_uri(self, url):
        p = self.feat_thumb_path(url)
        if os.path.exists(p):
            with open(p, "rb") as f:
                return "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()
        return None

    def prefetch_featured(self, items):
        """Return thumbnails already cached; fetch the missing ones in the background."""
        have, missing = {}, []
        for w in items:
            uri = self.feat_uri(w["url"])
            if uri:
                have[w["id"]] = uri
            else:
                missing.append(w)
        if missing:
            threading.Thread(target=self._feat_worker, args=(missing,), daemon=True).start()
        return have

    def _feat_worker(self, items):
        for w in items:
            if w["id"] in self.feat_busy:
                continue
            self.feat_busy.add(w["id"])
            try:
                if downloader.fetch_thumb(w["url"], self.feat_thumb_path(w["url"])):
                    self.push("onFeatThumb", w["id"], self.feat_uri(w["url"]))
            except Exception:
                pass
            finally:
                self.feat_busy.discard(w["id"])

    # ---- download a featured wallpaper and add it to the library
    def download(self, w):
        if w["id"] in self.downloading:
            return
        self.downloading.add(w["id"])
        threading.Thread(target=self._download_worker, args=(w,), daemon=True).start()

    def _download_worker(self, w):
        wid, url, new_id = w["id"], w["url"], None
        self.push("onDownload", wid, 0, "Waiting…")
        self.dl_slots.acquire()
        try:
            self.push("onDownload", wid, 0, "Finding the file…")
            file_url, label = downloader.resolve(url, self.cfg.get("dl_quality", "HD"))
            slug = re.sub(r"[^a-z0-9]+", "-", urlparse(url).path.lower()).strip("-") or wid
            base = os.path.join(DLDIR, f"{slug}-{label.lower()}")
            path = next((base + e for e in MEDIA_EXT if os.path.exists(base + e)), None)
            if not path:
                last = [0.0, -1]

                def progress(done, total):
                    pct = int(done * 100 / total) if total else 0
                    now = time.time()
                    if pct != last[1] and now - last[0] > 0.3:
                        last[0], last[1] = now, pct
                        self.push("onDownload", wid, pct, f"Downloading {pct}%")

                path = downloader.fetch(file_url, url, base, progress)
            item = self.add(os.path.normpath(path), "media", w["name"], w["cat"], origin=url)
            if item is None:
                item = next((i for i in self.cfg["library"] if i["src"] == os.path.normpath(path)), None)
                if item is not None:
                    item["origin"] = url
            if item is not None:      # reuse the cached preview picture as the library thumbnail
                try:
                    if os.path.exists(self.feat_thumb_path(url)):
                        shutil.copyfile(self.feat_thumb_path(url), thumb_path(item))
                except OSError:
                    pass
            save_cfg(self.cfg)
            new_id = item["id"] if item else None
            self.push("onState", self.state())
        except Exception as e:  # network down, site changed, disk full...
            self.push("toast", f"Could not download “{w['name']}”:\n{e}")
        finally:
            self.dl_slots.release()
            self.downloading.discard(wid)
            self.push("onDownload", wid, -1, "")
            if new_id:
                self.push("onDownloaded", new_id, w["name"])

    def dialog(self, kind, **kw):
        FD = getattr(webview, "FileDialog", None)
        t = {"open": FD.OPEN if FD else webview.OPEN_DIALOG, "folder": FD.FOLDER if FD else webview.FOLDER_DIALOG}[kind]
        return self.window.create_file_dialog(t, **kw)

    # ---- playback
    def apply_item(self, item):
        kind, src = item["type"], item["src"]
        mpv = None
        if kind not in ("html", "web"):
            mpv = find_mpv(self.cfg)
            if not mpv:
                return {"ok": False, "need_mpv": False,
                        "error": "The bundled wallpaper playback engine is missing. Re-extract the complete Centi Wallpapers package, including mpv.exe."}
        if kind in ("media", "folder", "html") and not os.path.exists(src):
            return {"ok": False, "error": f"File not found: {src}"}
        self.cfg["current"] = dict(item)
        self.cfg["history"] = ([src] + [s for s in self.cfg["history"] if s != src])[:30]
        save_cfg(self.cfg)
        self.manual_pause = False
        try:
            if mpv:
                self.engine.start_mpv(mpv, item, self.cfg)
            else:
                self.engine.start_html(item)
        except Exception as exc:
            self.set_status("Could not start wallpaper", "error")
            return {"ok": False, "error": f"Could not start wallpaper: {exc}. Details: {self.engine.log_tail(8) or 'No player log was created.'}"}
        self.set_status(f"Starting {item['name']}…", "playing")
        threading.Timer(2.5, self._check_started).start()
        return {"ok": True, "history": self.history_ids()}

    def _check_started(self):
        if self.engine.proc is not None and not self.engine.running():
            self.push("toast", "The player stopped right after starting:\n" +
                      (self.engine.log_tail(6) or "(no log output)"))

    def restart(self):
        if self.engine.running() and self.engine.kind == "mpv" and self.cfg.get("current"):
            self.apply_item(self.cfg["current"])

    # ---- watcher: 5x/second while a wallpaper plays (very cheap), slow work every 2 s
    def watch(self):
        slow_t = 0.0
        while not self.quitting:
            e, now, delay = self.engine, time.time(), 1.0
            if now - slow_t > 2:
                slow_t = now
                self._lock = self.cfg["pause_lock"] and e.running() and screen_locked()
                self._batt = self.cfg["pause_battery"] and e.running() and on_battery()
                if self.ui_visible:
                    self._update_stats(now)
            if e.running():
                in_app, covered = foreground_state()
                reasons = []
                if self.manual_pause:
                    reasons.append("paused by you")
                if self.cfg["pause_fullscreen"] and covered:
                    reasons.append("app covers desktop")
                if self._lock:
                    reasons.append("screen locked")
                if self._batt:
                    reasons.append("on battery")
                e.set_pause(bool(reasons))
                if not self.cfg["mute"]:
                    e.set_mute(self.cfg["mute_in_apps"] and in_app)
                name = (self.cfg.get("current") or {}).get("name", "")
                if e.paused:
                    self.set_status(f"Paused ({', '.join(reasons)})", "paused")
                else:
                    self.set_status(f"Playing: {name}", "playing")
                delay = 0.2
            elif e.proc is not None:
                e.proc = None
                self.set_status("Stopped (player closed)", "stopped")
            time.sleep(delay)

    def _update_stats(self, now):
        pids = [os.getpid()] + (process_tree(self.engine.proc.pid) if self.engine.running() else [])
        cpu, ram = proc_usage(pids)
        if self._stat:
            dt = now - self._stat[0]
            pct = max(0.0, min(100.0, (cpu - self._stat[1]) / dt / (os.cpu_count() or 1) * 100)) if dt > 0 else 0
            txt = f"CPU: {pct:.1f}%   |   RAM: {ram / 1048576:.0f} MB"
            if txt != self._stats_txt:
                self._stats_txt = txt
                self.push("onStats", txt)
        self._stat = (now, cpu)

    def thumb_worker(self):
        while True:
            item = self.q.get()
            out, mpv = thumb_path(item), find_mpv(self.cfg)
            if not os.path.exists(out) and mpv:
                make_thumb(mpv, item, out)
            if os.path.exists(out):
                self.push("onThumb", item["id"], self.thumb_uri(item))
            else:
                self.queued.discard(item["id"])

    # ---- tray & lifecycle
    def setup_tray(self):
        try:
            import pystray
            from PIL import Image, ImageDraw
        except ImportError:
            return
        img = Image.new("RGB", (64, 64), "#0b0911")
        d = ImageDraw.Draw(img)
        d.ellipse((8, 8, 56, 56), fill="#963cff")
        d.polygon([(26, 20), (26, 44), (46, 32)], fill="#ffffff")
        menu = pystray.Menu(pystray.MenuItem("Open Centi Wallpapers", lambda *_: self.show(), default=True),
                            pystray.MenuItem("Pause / Resume", lambda *_: self.toggle_pause()),
                            pystray.MenuItem("Stop wallpaper", lambda *_: self.stop()),
                            pystray.MenuItem("Quit", lambda *_: self.quit()))
        self.tray = pystray.Icon("CentiWallpapers", img, TITLE, menu)
        self.tray.run_detached()

    def show(self):
        if self.window:
            self.window.show()
            self.ui_visible = True
            self.push("onState", self.state())

    def on_closing(self):
        if self.tray and not self.quitting:
            self.window.hide()
            self.ui_visible = False
            return False

    def toggle_pause(self):
        self.manual_pause = not self.manual_pause
        return self.manual_pause

    def stop(self):
        self.engine.stop()
        self.set_status("Stopped", "stopped")

    def quit(self):
        self.quitting = True
        self.shutdown()
        if self.window:
            self.window.destroy()

    def shutdown(self):
        try:
            if self.tray:
                self.tray.stop()
        except Exception:
            pass
        self.engine.stop()

    def on_start(self, autostart):
        style_titlebar(TITLE)
        if autostart and self.cfg.get("current"):
            time.sleep(0.8)
            self.apply_item(self.cfg["current"])


class UpdateManager:
    """GitHub Releases updater. User data remains in %APPDATA% and is not touched."""
    @staticmethod
    def _configured():
        return "YOUR_GITHUB_USERNAME" not in UPDATE_RELEASE_API and "api.github.com/repos/" in UPDATE_RELEASE_API

    @staticmethod
    def check(skipped=""):
        if not UpdateManager._configured():
            return {"configured": False, "available": False, "current": APP_VERSION}
        req = urllib.request.Request(UPDATE_RELEASE_API, headers={
            "Accept": "application/vnd.github+json", "User-Agent": "CentiWallpapers-Updater"
        })
        try:
            with urllib.request.urlopen(req, timeout=8) as response:
                release = json.loads(response.read().decode("utf-8"))
            tag = str(release.get("tag_name", "")).strip().lstrip("vV")
            def parts(v):
                try: return tuple(int(x) for x in v.split("-")[0].split("."))
                except Exception: return (0,)
            asset = next((a for a in release.get("assets", []) if a.get("name") == UPDATE_ASSET_NAME), None)
            available = bool(tag and parts(tag) > parts(APP_VERSION) and asset and asset.get("browser_download_url"))
            return {"configured": True, "available": available, "current": APP_VERSION,
                    "version": tag, "url": asset.get("browser_download_url") if asset else None,
                    "release_url": release.get("html_url", ""), "notes": str(release.get("body", ""))[:1800],
                    "skipped": bool(tag and tag == skipped)}
        except Exception as exc:
            return {"configured": True, "available": False, "current": APP_VERSION,
                    "error": str(exc)[:220]}

    @staticmethod
    def install(url):
        if not (isinstance(url, str) and url.startswith("https://github.com/")):
            return {"ok": False, "error": "Invalid update URL. Updates must be downloaded from GitHub Releases."}
        update_dir = os.path.join(APPDIR, "updates")
        os.makedirs(update_dir, exist_ok=True)
        installer = os.path.join(update_dir, UPDATE_ASSET_NAME)
        req = urllib.request.Request(url, headers={"User-Agent": "CentiWallpapers-Updater"})
        try:
            with urllib.request.urlopen(req, timeout=30) as response, open(installer, "wb") as out:
                shutil.copyfileobj(response, out)
            if os.path.getsize(installer) < 1024 * 1024:
                raise ValueError("The downloaded installer looks incomplete.")
            # Wait for this app to exit, silently update the same install folder, then relaunch.
            exe = sys.executable if FROZEN else ""
            if not FROZEN:
                raise RuntimeError("Automatic installation is available in the installed Windows build only.")
            batch = os.path.join(update_dir, "install_update.cmd")
            pid = os.getpid()
            with open(batch, "w", encoding="utf-8") as f:
                f.write("@echo off\r\n")
                f.write(f":wait_app\r\ntimeout /t 1 /nobreak >nul\r\ntasklist /FI \"PID eq {pid}\" 2>nul | find \"{pid}\" >nul\r\nif not errorlevel 1 goto wait_app\r\n")
                f.write(f'"{installer}" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /DIR="{APP_DIR}"\r\n')
                f.write(f'if exist "{exe}" start "" "{exe}"\r\n')
                f.write('del "%~f0"\r\n')
            subprocess.Popen(["cmd.exe", "/c", batch], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                             close_fds=True)
            return {"ok": True}
        except Exception as exc:
            try:
                if os.path.exists(installer): os.remove(installer)
            except OSError: pass
            return {"ok": False, "error": str(exc)[:300]}


class Api:
    """Methods callable from the web UI as pywebview.api.<name>()."""

    def __init__(self, core):
        self._c = core

    def ready(self):
        self._c.ready = True
        return self._c.state()

    def apply(self, iid):
        item = self._c.find(iid)
        return self._c.apply_item(item) if item else {"ok": False, "error": "Wallpaper not found"}

    def stop(self):
        self._c.stop()
        return True

    def toggle_pause(self):
        return self._c.toggle_pause()

    def add_files(self, cat=None):
        c = self._c
        start = DOWNLOADS if os.path.isdir(DOWNLOADS) else ""
        for p in pick_media_files(start):
            c.add(os.path.normpath(p), "media", None, cat)
        save_cfg(c.cfg)
        return c.state()

    def add_folder(self, cat=None):
        c = self._c
        res = c.dialog("folder")
        if res:
            p = os.path.normpath(res[0])
            c.add(p, "folder", "[Slideshow] " + os.path.basename(p), cat)
            save_cfg(c.cfg)
        return c.state()

    def add_html(self, cat=None):
        c = self._c
        res = c.dialog("open", file_types=("HTML (*.html;*.htm)",))
        if res:
            p = os.path.normpath(res[0])
            c.add(p, "html", "[HTML] " + os.path.basename(p), cat)
            save_cfg(c.cfg)
        return c.state()

    def add_url(self, kind, url, cat=None):
        c, url = self._c, (url or "").strip()
        if url:
            if kind == "web":
                url = url if url.startswith("http") else "https://" + url
                c.add(url, "web", "[Web] " + (urlparse(url).netloc or url), cat)
            elif url.startswith("http"):
                c.add(url, "stream", "[URL] " + url[:40], cat)
            save_cfg(c.cfg)
        return c.state()

    def remove(self, iid):
        c = self._c
        it = c.find(iid)
        if it:
            c.cfg["library"].remove(it)
            save_cfg(c.cfg)
        return c.state()
    def rename(self, iid, name):
        c = self._c
        it, name = c.find(iid), (name or "").strip()[:80]
        if it and name:
            it["name"] = name
            cur = c.cfg.get("current")
            if cur and cur.get("id") == iid:
                cur["name"] = name  # keeps the "Playing: ..." status text in sync
            save_cfg(c.cfg)
        return c.state()
    def toggle_fav(self, iid):
        it = self._c.find(iid)
        if it:
            it["fav"] = not it.get("fav")
            save_cfg(self._c.cfg)
        return bool(it and it["fav"])

    def set_category(self, iid, cat):
        it = self._c.find(iid)
        if it and cat in CATS:
            it["cat"] = cat
            save_cfg(self._c.cfg)
        return True

    def set_setting(self, key, val):
        c = self._c
        cfg = c.cfg
        if key in BOOL_KEYS:
            cfg[key] = bool(val)
            if key == "autostart":
                try:
                    set_autostart(cfg[key])
                except OSError:
                    pass
        elif key == "sound":
            cfg["mute"] = not bool(val)
            save_cfg(cfg)
            c.restart()
        elif key in ("playback", "perf"):
            cfg[key] = str(val)
            save_cfg(cfg)
            c.restart()
        elif key == "dl_quality" and val in ("HD", "4K"):
            cfg[key] = val
        elif key == "scale" and val in ("Fill", "Fit", "Stretch"):
            cfg["scale"] = val
            c.engine.set_scale(val)
        elif key == "volume":
            cfg["volume"] = int(val)
            if c.engine.running() and c.engine.kind == "mpv" and not cfg["mute"]:
                c.engine.send(["set_property", "volume", cfg["volume"]])
        save_cfg(cfg)
        return True

    @staticmethod
    def _clean_featured(items):
        return [{"id": str(w["id"]), "url": w["url"], "name": str(w["name"])[:80],
                 "cat": w["cat"] if w.get("cat") in CATS else "Anime"}
                for w in items or [] if str(w.get("url", "")).startswith("https://motionbgs.com/")]

    def prefetch_featured(self, items):
        return self._c.prefetch_featured(self._clean_featured(items))

    def download_all(self, items):
        n = 0
        for w in self._clean_featured(items):
            if w["id"] not in self._c.downloading:
                self._c.download(w)
                n += 1
        return n

    def download_featured(self, wid, url, name, cat):
        """Download a featured wallpaper (motionbgs.com only) and add it to the library."""
        if not (isinstance(url, str) and url.startswith("https://motionbgs.com/")):
            return False
        self._c.download({"id": str(wid), "url": url, "name": str(name)[:80],
                          "cat": cat if cat in CATS else "Anime"})
        return True

    def check_update(self):
        return UpdateManager.check(self._c.cfg.get("update_skipped", ""))

    def skip_update(self, version):
        self._c.cfg["update_skipped"] = str(version or "")[:40]
        save_cfg(self._c.cfg)
        return True

    def install_update(self, url):
        result = UpdateManager.install(url)
        if result.get("ok"):
            threading.Thread(target=self._c.quit, daemon=True).start()
        return result

    def quit_app(self):
        threading.Thread(target=self._c.quit, daemon=True).start()


def main():
    if "--html-host" in sys.argv:
        html_host(sys.argv[sys.argv.index("--html-host") + 1])
        return
    if webview is None:
        user32.MessageBoxW(0, "pywebview is missing.\n\nOpen a terminal and run:\n    pip install pywebview",
                           TITLE, 0x10)
        return
    auto = "--autostart" in sys.argv
    core = Core()
    core.setup_tray()
    win = webview.create_window(TITLE, url=os.path.join(UI_DIR, "index.html"), js_api=Api(core),
                                width=1400, height=900, min_size=(1100, 700), background_color="#0b0911",
                                hidden=bool(auto and core.tray), minimized=bool(auto and not core.tray))
    core.window = win
    win.events.closing += core.on_closing
    win.events.minimized += lambda: setattr(core, "ui_visible", False)
    win.events.restored += lambda: (setattr(core, "ui_visible", True), core.push("onState", core.state()))
    threading.Thread(target=core.watch, daemon=True).start()
    threading.Thread(target=core.thumb_worker, daemon=True).start()
    webview.start(core.on_start, (auto,))
    core.shutdown()


if __name__ == "__main__":
    main()
