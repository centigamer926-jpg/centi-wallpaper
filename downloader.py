"""Download helper for LiveWall Studio (no Windows-only code, so it is easy to test).

Featured wallpapers live on motionbgs.com. Each wallpaper page has plain download links like
    /dl/hd/1397   (1920x1080 mp4)
    /dl/4k/1397   (3840x2160 mp4)
resolve() reads the page and picks one; fetch() saves it to disk with progress.
"""
import mimetypes
import os
import re
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/124.0 Safari/537.36")
VIDEO_EXT = {".mp4", ".mkv", ".webm", ".mov", ".avi", ".gif"}


def _open(url, referer, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": referer, "Accept": "*/*"})
    return urllib.request.urlopen(req, timeout=timeout)


def resolve(page_url, quality="HD"):
    """Return (direct download url, label) for a wallpaper page."""
    with _open(page_url, page_url) as r:
        html = r.read().decode("utf-8", "replace")
    found = {}
    for m in re.finditer(r"""["'(]((?:https?://[^"'\s)]+)?/dl/(4k|hd)/\d+)""", html):
        found.setdefault(m.group(2), urljoin(page_url, m.group(1)))
    want = "4k" if str(quality).upper() == "4K" else "hd"
    other = "hd" if want == "4k" else "4k"
    for q in (want, other):
        if q in found:
            return found[q], q.upper()
    # fallbacks: the 960x540 preview video the page itself plays
    m = re.search(r"""<meta[^>]+og:video[^>]*content=["']([^"']+)""", html) or \
        re.search(r"""content=["']([^"']+)["'][^>]*og:video""", html) or \
        re.search(r"""(https?://[^"'\s>]+/media/\d+/[^"'\s>]+\.mp4)""", html)
    if m:
        return urljoin(page_url, m.group(1)), "preview"
    raise RuntimeError("No download link found on the wallpaper page")


def fetch(url, referer, dest_base, progress=None):
    """Download url to dest_base + extension. progress(done_bytes, total_bytes). Returns the path."""
    tmp = dest_base + ".part"
    try:
        with _open(url, referer, 60) as r:
            ctype = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
            if ctype.startswith("text/"):
                raise RuntimeError("The site returned a web page instead of a video file")
            total = int(r.headers.get("Content-Length") or 0)
            ext = ""
            cd = r.headers.get("Content-Disposition") or ""
            m = re.search(r"""filename\*?=(?:UTF-8'')?"?([^";]+)""", cd, re.I)
            if m:
                ext = os.path.splitext(m.group(1).strip())[1].lower()
            if ext not in VIDEO_EXT:
                ext = (mimetypes.guess_extension(ctype) or "").lower()
            if ext not in VIDEO_EXT:
                ext = os.path.splitext(r.geturl().split("?")[0])[1].lower()
            if ext not in VIDEO_EXT:
                ext = ".mp4"
            done = 0
            with open(tmp, "wb") as f:
                while True:
                    chunk = r.read(256 * 1024)
                    if not chunk:
                        break
                    f.write(chunk)
                    done += len(chunk)
                    if progress:
                        progress(done, total)
        if done < 20_000 or (total and done < total):
            raise RuntimeError("Download was incomplete")
        final = dest_base + ext
        os.replace(tmp, final)
        return final
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def fetch_thumb(page_url, dest):
    """Cache a wallpaper preview image locally so it remains available offline."""
    class MetaImages(HTMLParser):
        def __init__(self):
            super().__init__()
            self.images = []

        def handle_starttag(self, tag, attrs):
            if tag.lower() != "meta":
                return
            a = {str(k).lower(): str(v) for k, v in attrs if k and v}
            key = (a.get("property") or a.get("name") or "").lower()
            if key in ("og:image", "twitter:image", "twitter:image:src") and a.get("content"):
                self.images.append(a["content"])

    with _open(page_url, page_url) as r:
        html = r.read().decode("utf-8", "replace")

    parser = MetaImages()
    parser.feed(html)
    candidates = [urljoin(page_url, u) for u in parser.images]

    # Keep compatibility with sites that use a non-standard Open Graph tag.
    if not candidates:
        m = re.search(r"""<meta[^>]+(?:property|name)=["'](?:og:image|twitter:image)["'][^>]+content=["']([^"']+)""", html, re.I)
        if m:
            candidates.append(urljoin(page_url, m.group(1)))

    for img in candidates:
        small = re.sub(r"^(https?://[^/]+)/media/", r"\1/i/c/640x360/media/", img)
        for u in ([small, img] if small != img else [img]):
            try:
                with _open(u, page_url) as r:
                    data = r.read()
                if len(data) > 2000 and not data.lstrip()[:1] == b"<":
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    with open(dest, "wb") as f:
                        f.write(data)
                    return True
            except Exception:
                continue
    return False
