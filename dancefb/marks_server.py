"""marks_server.py: the small local web server behind the marks editor page.

Started by tools/make_reference.py. It listens on 127.0.0.1 only, so no other computer can reach it.

    GET  /            the page (tools/reference_page/index.html)
    GET  /video.mp4   the web copy of the reference video, with Range requests so the browser can seek
    GET  /marks       JSON: the moves now (from marks.txt), the automatic moves, the stops, every frame time, the body speed
    POST /marks       JSON list of [start, end]: checked, then written to marks.txt
"""
import json
import re
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import folder
from .tracks import ROOT

PAGE = ROOT / "tools" / "reference_page" / "index.html"


class MarksHandler(BaseHTTPRequestHandler):
    # set by make_server: the dance folder, the reference track, the web video and the automatic moves
    dance = track = video = automatic = stops = speed = None

    def log_message(self, *args):          # keep the console quiet: only errors are printed
        pass

    # ------------------------------------------------------------ replies
    def send_bytes(self, status, body, kind, extra=None):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def send_json(self, status, data):
        self.send_bytes(status, json.dumps(data).encode("utf-8"), "application/json")

    # ------------------------------------------------------------ GET
    def do_GET(self):
        try:
            path = self.path.split("?")[0]
            port = self.server.server_address[1]
            if self.headers.get("Host", "") not in (f"127.0.0.1:{port}", f"localhost:{port}"):
                self.send_bytes(403, b"Open the page at http://127.0.0.1:%d/" % port, "text/plain")
            elif path in ("/", "/index.html"):
                self.send_bytes(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            elif path == "/video.mp4":
                self.send_video()
            elif path == "/marks":
                self.send_json(200, self.marks_data())
            else:
                self.send_bytes(404, b"Not found", "text/plain")
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            pass                            # the browser stopped reading (it does this while seeking)

    do_HEAD = do_GET

    def marks_data(self):
        marks = self.dance / "marks.txt"
        saved = marks.exists()
        try:
            moves = folder.read_moves(marks) if saved else self.automatic
        except SystemExit:                  # a marks.txt with no readable lines
            moves, saved = self.automatic, False
        times = self.track.times
        return {"moves": [list(m) for m in moves], "automatic": [list(m) for m in self.automatic], "stops": self.stops, "speed": self.speed,
                "frames": [round(float(t), 4) for t in times], "start": float(times[0]), "duration": float(times[-1]),
                "saved": saved, "name": self.track.name}

    def send_video(self):
        size = self.video.stat().st_size
        wanted = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", "").strip())
        if not self.headers.get("Range"):
            first, last, status = 0, size - 1, 200
        elif not wanted or wanted.groups() == ("", ""):
            return self.send_bytes(416, b"", "video/mp4", {"Content-Range": f"bytes */{size}"})
        else:
            a, b = wanted.groups()
            if a == "":                     # "bytes=-500": the last 500 bytes
                first, last = max(0, size - int(b)), size - 1
            else:
                first, last = int(a), min(int(b), size - 1) if b else size - 1
            if first >= size or first > last:
                return self.send_bytes(416, b"", "video/mp4", {"Content-Range": f"bytes */{size}"})
            status = 206
        self.send_response(status)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(last - first + 1))
        if status == 206:
            self.send_header("Content-Range", f"bytes {first}-{last}/{size}")
        self.end_headers()
        if self.command == "HEAD":
            return
        with open(self.video, "rb") as f:
            f.seek(first)
            left = last - first + 1
            while left > 0:
                chunk = f.read(min(256 * 1024, left))
                if not chunk:
                    break
                self.wfile.write(chunk)
                left -= len(chunk)

    # ------------------------------------------------------------ POST
    def from_this_page(self):
        """True if the request comes from the marks page itself, not from another website open in the same browser.
        A JSON content type cannot be sent cross-site without a preflight (which this server never allows), and the
        Host check stops a site that points its own name at 127.0.0.1."""
        port = self.server.server_address[1]
        host_ok = self.headers.get("Host", "") in (f"127.0.0.1:{port}", f"localhost:{port}")
        origin = self.headers.get("Origin")
        origin_ok = origin is None or origin in (f"http://127.0.0.1:{port}", f"http://localhost:{port}")
        json_ok = self.headers.get("Content-Type", "").split(";")[0].strip().lower() == "application/json"
        return host_ok and origin_ok and json_ok

    def do_POST(self):
        if self.path.split("?")[0] != "/marks":
            return self.send_bytes(404, b"Not found", "text/plain")
        if not self.from_this_page():
            return self.send_json(403, {"ok": False, "error": "Only the marks page on this computer can save marks."})
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > 1_000_000:
                raise ValueError("That is far too much data for a list of moves.")
            try:
                sent = json.loads(self.rfile.read(length).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                raise ValueError("The page sent something that is not JSON.")
            moves = folder.check_marks(sent, float(self.track.times[-1]))
        except ValueError as e:
            return self.send_json(400, {"ok": False, "error": str(e)})
        (self.dance / "marks.txt").write_text(folder.marks_text(moves), encoding="utf-8")
        print(f"  saved {len(moves)} moves to {self.dance / 'marks.txt'}", flush=True)
        self.send_json(200, {"ok": True, "message": f"Saved {len(moves)} moves to marks.txt", "moves": [list(m) for m in moves]})


class LocalServer(ThreadingHTTPServer):
    """On Windows the usual "reuse address" setting would let two servers share a port: switched off."""
    allow_reuse_address = False
    daemon_threads = True

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def make_server(dance, track, video, port, tries=20):
    """A server for this dance on 127.0.0.1, on `port` or the next free one after it."""
    handler = type("Handler", (MarksHandler,), {"dance": Path(dance), "track": track, "video": Path(video),
                                                 "automatic": folder.automatic_marks(track), "stops": folder.auto_stops(track), "speed": folder.body_speed(track)})
    for p in range(port, port + tries):
        try:
            return LocalServer(("127.0.0.1", p), handler)
        except OSError:
            print(f"  port {p} is taken, trying {p + 1}")
    raise SystemExit(f"No free port between {port} and {port + tries - 1}. Try --port with another number.")
