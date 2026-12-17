"""Local desktop launcher and offline content server. Python 3.9+, standard library."""
import argparse
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import threading
import time
from urllib.parse import unquote, urlsplit
from urllib.request import urlopen
import webbrowser

ROOT = Path(__file__).resolve().parent
APP = ROOT / "app"
PORT = 37481
HEALTH = b"deutsch-local-study-v1"
LAST_ACTIVE = time.monotonic()
WINDOW_ICONS = None
LAUNCHED = False


def audio_connection():
    return sqlite3.connect((APP / "data/audio.sqlite").as_uri() + "?mode=ro", uri=True)


def media_connection():
    path = APP / "data/media.sqlite"
    if not path.is_file():
        return None
    return sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def respond(self, content, kind, cache=False):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "private, max-age=86400" if cache else "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        try:
            self.wfile.write(content)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def do_GET(self):
        global LAST_ACTIVE
        LAST_ACTIVE = time.monotonic()
        route = unquote(urlsplit(self.path).path)
        if route == "/health":
            self.respond(HEALTH, "text/plain; charset=utf-8")
            return
        if re.fullmatch(r"/audio/[0-9a-f]{16}", route):
            with audio_connection() as db:
                clip = db.execute("SELECT mime,audio FROM clips WHERE id=?", (route[7:],)).fetchone()
            if clip:
                self.respond(clip[1], clip[0], cache=True)
            else:
                self.send_error(404)
            return
        if re.fullmatch(r"/media/[0-9a-f]{16}", route):
            con = media_connection()
            if con is None:
                self.send_error(404)
                return
            with con:
                pic = con.execute("SELECT mime,data FROM images WHERE id=?", (route[7:],)).fetchone()
            if pic:
                self.respond(pic[1], pic[0], cache=True)
            else:
                self.send_error(404)
            return
        if route == "/credits.html":
            self.respond(credits().encode("utf8"), "text/html; charset=utf-8")
            return
        filenames = {"/": "index.html", "/index.html":"index.html", "/theme.css":"theme.css",
                     "/study.js":"study.js", "/data/course.json":"data/course.json",
                     "/favicon.ico":"favicon.ico", "/manifest.webmanifest":"manifest.webmanifest"}
        if route in {"/", "/index.html"} and LAUNCHED:
            apply_window_icon()
        if route in filenames:
            path = APP / filenames[route]
        elif route.startswith("/assets/fonts/") or route.startswith("/assets/icons/"):
            folder = "assets/fonts" if route.startswith("/assets/fonts/") else "assets/icons"
            path = (APP / route[1:]).resolve()
            if path.parent != (APP / folder).resolve():
                self.send_error(404)
                return
        else:
            self.send_error(404)
            return
        if not path.is_file():
            self.send_error(404)
            return
        types = {".js": "text/javascript", ".webmanifest": "application/manifest+json; charset=utf-8",
                 ".ico": "image/x-icon", ".png": "image/png"}
        kind = types.get(path.suffix) or mimetypes.guess_type(path)[0]
        self.respond(path.read_bytes(),kind or "application/octet-stream", cache=path.suffix in {".ttf",".png",".ico"})


def credits():
    with audio_connection() as db:
        rows = db.execute("SELECT credit FROM clips WHERE mime='audio/ogg' ORDER BY credit").fetchall()
    recordings = []
    for (value,) in rows:
        item = json.loads(value)
        name = escape(item["file"])
        page = escape(item["page"],quote=True)
        recordings.append(f'<li><a href="{page}">{name}</a> · {escape(item["artist"])} · {escape(item["license"])}</li>')
    photos = []
    con = media_connection()
    if con is not None:
        with con:
            photo_rows = con.execute("SELECT credit FROM images ORDER BY credit").fetchall()
        for (value,) in photo_rows:
            item = json.loads(value)
            name = escape(item["file"])
            page = escape(item.get("page", ""), quote=True)
            link = f'<a href="{page}">{name}</a>' if page else name
            photos.append(f'<li>{link} · {escape(item["artist"])} · {escape(item["license"])}</li>')
    photo_section = ('<h2 class="field-title">Photographs</h2><ul class="credit-list">' + "".join(photos) + "</ul>") if photos else ""
    return """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Deutsch · Sources</title><link rel="icon" type="image/png" sizes="48x48" href="assets/icons/icon-48.png"><link rel="icon" href="favicon.ico" sizes="any"><link rel="stylesheet" href="theme.css"><main id="app"><header class="mast"><span class="brand">Deutsch</span></header>
<div class="spread"><section class="intro"><h1>Sources</h1></section><section><ul class="credit-list">
<li>Frequency ranks derived from the FOLK study corpus using the Leibniz Institute for the German Language’s
<a href="https://www.owid.de/lexex/">Lexical Explorer</a>. Counts follow the Explorer snapshot and exclude names and transcript markers.</li>
<li>German inflections and grammatical information adapted from <a href="https://en.wiktionary.org/wiki/Wiktionary:Main_Page">Wiktionary contributors</a>
via <a href="https://kaikki.org/dictionary/German/">Kaikki</a>. The adapted course data is available under
<a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>. English study cues are edited for conversational use.</li>
<li>Generated audio uses <a href="https://huggingface.co/Thorsten-Voice/Piper">Thorsten’s German Piper voice</a>
and the Silero Team’s <a href="https://github.com/snakers4/silero-models#v3">German v3 voices Eva K. and Bernd Ungerer</a>
(<a href="https://github.com/snakers4/silero-models#licence">Silero model licence</a>).</li>
<li>Card photographs come from <a href="https://commons.wikimedia.org/">Wikimedia Commons</a> under open licenses.</li>
<li>Instrument Serif and Instrument Sans are bundled under the <a href="assets/fonts/instrumentserif-OFL.txt">SIL Open Font License</a>.</li></ul>
<h2 class="field-title">Recordings</h2><ul class="credit-list">""" + "".join(recordings) + "</ul>" + photo_section + "</section></div></main></html>"


def apply_window_icon():
    """Apply the multi-resolution ICO directly to the Windows app window so
    taskbar and Alt-Tab never upscale Edge's 16-DIP tab favicon."""
    global WINDOW_ICONS
    if os.name != "nt":
        return
    ico = APP / "favicon.ico"
    if not ico.is_file():
        return
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        user32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
        user32.LoadImageW.restype = wintypes.HANDLE
        user32.SendMessageTimeoutW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM, wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t)]
        user32.SendMessageTimeoutW.restype = wintypes.LPARAM
        user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        user32.IsWindowVisible.argtypes = [wintypes.HWND]

        if WINDOW_ICONS is None:
            try:
                user32.SetProcessDPIAware()
            except Exception:
                pass
            cx_sm = max(16, user32.GetSystemMetrics(49))
            cy_sm = max(16, user32.GetSystemMetrics(50))
            h_big = user32.LoadImageW(None, str(ico.resolve()), 1, 256, 256, 0x0010)
            h_sm = user32.LoadImageW(None, str(ico.resolve()), 1, cx_sm, cy_sm, 0x0010)
            if not h_big or not h_sm:
                return
            WINDOW_ICONS = (h_big, h_sm)
        h_big, h_sm = WINDOW_ICONS

        WM_SETICON, WM_GETICON = 0x0080, 0x007F
        ICON_SMALL, ICON_BIG = 0, 1
        SMTO_ABORTIFHUNG = 0x0002
        enum_cb = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def sync():
            cls_buf = ctypes.create_unicode_buffer(64)
            title_buf = ctypes.create_unicode_buffer(128)
            def visit(hwnd, _lp):
                if not user32.IsWindowVisible(hwnd):
                    return True
                user32.GetClassNameW(hwnd, cls_buf, 64)
                if cls_buf.value != "Chrome_WidgetWin_1":
                    return True
                user32.GetWindowTextW(hwnd, title_buf, 128)
                title = title_buf.value
                if title == "Deutsch" or title.startswith("Deutsch · "):
                    res = ctypes.c_size_t()
                    user32.SendMessageTimeoutW(hwnd, WM_GETICON, ICON_BIG, 0, SMTO_ABORTIFHUNG, 300, ctypes.byref(res))
                    if res.value != h_big:
                        user32.SendMessageTimeoutW(hwnd, WM_SETICON, ICON_BIG, h_big, SMTO_ABORTIFHUNG, 500, ctypes.byref(res))
                        user32.SendMessageTimeoutW(hwnd, WM_SETICON, ICON_SMALL, h_sm, SMTO_ABORTIFHUNG, 500, ctypes.byref(res))
                return True
            cb = enum_cb(visit)
            for _ in range(20):
                user32.EnumWindows(cb, 0)
                time.sleep(0.4)

        threading.Thread(target=sync, daemon=True).start()
    except Exception:
        pass


def open_window(url):
    for base, executable in [(os.getenv("ProgramFiles(x86)"),"Microsoft/Edge/Application/msedge.exe"),
                             (os.getenv("ProgramFiles"),"Google/Chrome/Application/chrome.exe"),
                             (os.getenv("LOCALAPPDATA"),"Google/Chrome/Application/chrome.exe")]:
        if base and (Path(base)/executable).is_file():
            profile = Path(os.environ["LOCALAPPDATA"]) / "DeutschStudy" / "Browser"
            return subprocess.Popen([str(Path(base)/executable),"--app="+url,"--user-data-dir="+str(profile),
                                     "--no-first-run","--no-default-browser-check","--disable-background-mode"],
                                    stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    webbrowser.open(url)


def serve(port, launch=True, pilot=False):
    # Always reopen the same origin so saved ranges persist between visits.
    for candidate in range(port,port+10):
        url = f"http://127.0.0.1:{candidate}/"
        try:
            server = ThreadingHTTPServer(("127.0.0.1",candidate),Handler)
        except OSError:
            try:
                with urlopen(url+"health",timeout=1) as response:
                    if response.read(80)==HEALTH and launch:
                        open_window(url+("?pilot" if pilot else ""))
                        return
            except OSError:
                pass
            continue
        break
    else:
        raise RuntimeError("No local study port is available.")
    if launch:
        global LAUNCHED
        LAUNCHED = True
        window = open_window(url+("?pilot" if pilot else ""))
        def idle_shutdown():
            while (window is not None and window.poll() is None) or time.monotonic()-LAST_ACTIVE < 180:
                time.sleep(30)
            server.shutdown()
        threading.Thread(target=idle_shutdown,daemon=True).start()
    else:
        print(url,flush=True)
    with server:
        server.serve_forever()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=PORT)
    parser.add_argument("--serve-only",action="store_true")
    parser.add_argument("--pilot",action="store_true")
    opts=parser.parse_args()
    serve(opts.port,not opts.serve_only,opts.pilot)
