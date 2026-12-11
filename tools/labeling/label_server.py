"""label_server.py: the small local web server behind the blind labelling page.

Usage (from the project folder)
    .venv\\Scripts\\python.exe tools\\labeling\\label_server.py dance1
    .venv\\Scripts\\python.exe tools\\labeling\\label_server.py dance1 --port 8765

Then open the address it prints (http://127.0.0.1:8765/) in a browser. Render the videos first
with render_blind.py. Only this computer can reach the server, and it uses nothing but Python's
standard library. Without --port it takes 8765, or the next free port after it if another
program already has that one: always use the address it prints.

What it serves
    GET  /                     the page (tools/labeling/page.html)
    GET  /session.json         out/blind/<dance>/session.json (where each move is, which learners)
    GET  /video/<learner>.mp4  out/blind/<dance>/<learner>.mp4 (answers Range requests, so the browser can jump around)
    GET  /labels               the answers saved so far, or {}
    POST /labels               save the answers (the whole document, as JSON)
    GET  /whoami               {"app": "blind-labels", "dance": ...}: how a second start recognises a running server

The answers go to data/labels/<dance>_blind.json. Each save writes a new file beside the videos
and then swaps it into place, so a crash in the middle of a save cannot damage the answers.
When the server starts, the answers already on disk are also copied to
out/blind/<dance>/label_backups/, one copy per start.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PAGE = HERE / "page.html"
DEFAULT_PORT = 8765
APP = "blind-labels"
MAX_BODY = 5_000_000        # bytes. The whole answers document is a few kilobytes; anything huge is a mistake.
CHUNK = 256 * 1024


class Labels:
    """The answers file of one dance: reading it, and saving it without ever leaving it half-written."""

    def __init__(self, dance, blind_folder):
        self.dance, self.folder = dance, blind_folder
        self.path = ROOT / "data" / "labels" / f"{dance}_blind.json"
        self.lock = threading.Lock()

    def read(self):
        if not self.path.exists():
            return {}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def backup(self):
        """Copy the answers already on disk into the blind folder. Returns the copy's path, or None."""
        if not self.path.exists():
            return None
        folder = self.folder / "label_backups"
        folder.mkdir(parents=True, exist_ok=True)
        copy = folder / f"{self.path.stem}_{datetime.datetime.now():%Y%m%d_%H%M%S}.json"
        shutil.copy2(self.path, copy)
        return copy

    def save(self, document, marks_file):
        saved_at = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
        out = dict(document)
        out.pop("learners", None)
        out.update(blind=True, dance=self.dance, marks_file=marks_file, saved_at=saved_at, learners=document.get("learners", {}))
        text = json.dumps(out, indent=1, ensure_ascii=False)
        with self.lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            part = self.folder / f"{self.path.name}.part"          # written beside the videos, then swapped into place
            with open(part, "w", encoding="utf-8") as f:
                f.write(text)
                f.flush()
                os.fsync(f.fileno())
            for attempt in range(5):                               # Windows refuses the swap while another program has the file open
                try:
                    os.replace(part, self.path)
                    break
                except PermissionError:
                    if attempt == 4:
                        raise
                    time.sleep(0.1)
        return saved_at


def parse_range(header, size):
    """The first and last byte asked for by a Range header.

    Returns (first, last), or None if there is no usable Range header (send the whole file),
    or "bad" if the range lies outside the file.
    """
    m = re.fullmatch(r"\s*bytes\s*=\s*(\d*)\s*-\s*(\d*)\s*", header or "")
    if not m or (not m.group(1) and not m.group(2)):
        return None
    if not m.group(1):                                             # "bytes=-500": the last 500 bytes
        n = int(m.group(2))
        return "bad" if n == 0 or size == 0 else (max(0, size - n), size - 1)
    first = int(m.group(1))
    last = min(int(m.group(2)), size - 1) if m.group(2) else size - 1
    return "bad" if first >= size or first > last else (first, last)


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"      # on Windows "reuse" would let a second server take the same port without a word
    daemon_threads = True


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "BlindLabels"

    def log_message(self, fmt, *args):                             # keep the window quiet: only problems are printed
        if args and str(args[1] if len(args) > 1 else "").startswith(("4", "5")):
            sys.stderr.write("  " + (fmt % args) + "\n")

    # -- small helpers ---------------------------------------------------------------------
    def allowed(self):
        """Only this computer's own browser, on this server's own address, may talk to the server."""
        port = self.server.server_address[1]
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        if self.headers.get("Host", "") not in hosts:
            return False
        origin = self.headers.get("Origin")
        return origin is None or origin in {f"http://{h}" for h in hosts}

    def send_bytes(self, status, body, ctype, head_only=False):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if not head_only:
            self.wfile.write(body)

    def send_json(self, status, value, head_only=False):
        self.send_bytes(status, json.dumps(value, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8", head_only)

    def send_file(self, path, ctype, head_only=False):
        try:
            size = path.stat().st_size
            f = open(path, "rb")
        except OSError:
            return self.send_json(404, {"error": "not found"}, head_only)
        with f:
            span = parse_range(self.headers.get("Range"), size)
            if span == "bad":
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            first, last = span or (0, size - 1)
            self.send_response(206 if span else 200)
            self.send_header("Content-Type", ctype)
            self.send_header("Accept-Ranges", "bytes")
            if span:
                self.send_header("Content-Range", f"bytes {first}-{last}/{size}")
            self.send_header("Content-Length", str(last - first + 1))
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Last-Modified", self.date_time_string(path.stat().st_mtime))
            self.end_headers()
            if head_only:
                return
            f.seek(first)
            left = last - first + 1
            while left > 0:
                piece = f.read(min(CHUNK, left))
                if not piece:
                    break
                self.wfile.write(piece)
                left -= len(piece)

    # -- the routes ------------------------------------------------------------------------
    def route(self, head_only=False):
        s = self.server
        if not self.allowed():
            return self.send_json(403, {"error": "this server only answers its own page on this computer"}, head_only)
        path = self.path.split("?", 1)[0].split("#", 1)[0]
        if path == "/favicon.ico":                                 # browsers ask for an icon; there is none
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if path in ("/", "/index.html"):
            return self.send_file(PAGE, "text/html; charset=utf-8", head_only)
        if path == "/whoami":
            return self.send_json(200, {"app": APP, "dance": s.labels.dance}, head_only)
        if path == "/session.json":
            return self.send_file(s.folder / "session.json", "application/json; charset=utf-8", head_only)
        if path == "/labels":
            try:
                return self.send_json(200, s.labels.read(), head_only)
            except (OSError, ValueError) as e:
                return self.send_json(500, {"error": f"could not read the saved answers: {e}"}, head_only)
        m = re.fullmatch(r"/video/([A-Za-z0-9_-]+)\.mp4", path)        # a plain name only: nothing that could leave the folder
        if m:
            video = (s.folder / f"{m.group(1)}.mp4").resolve()
            if video.parent == s.folder and video.is_file():
                return self.send_file(video, "video/mp4", head_only)
        return self.send_json(404, {"error": "not found"}, head_only)

    def guarded(self, action):
        try:
            action()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            self.close_connection = True                           # the browser stopped listening (it does that with videos): not an error

    def do_GET(self):
        self.guarded(self.route)

    def do_HEAD(self):
        self.guarded(lambda: self.route(head_only=True))

    def do_POST(self):
        self.guarded(self.post)

    def post(self):
        s = self.server
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            self.close_connection = True
            return self.send_json(411, {"error": "Content-Length needed"})
        if not self.allowed() or self.path.split("?", 1)[0] != "/labels" or not 0 < length <= MAX_BODY:
            self.close_connection = True                           # the body is not read, so this connection cannot be used again
            status = 403 if not self.allowed() else 404 if self.path.split("?", 1)[0] != "/labels" else 413
            return self.send_json(status, {"error": "not accepted"})
        body = self.rfile.read(length)
        try:
            document = json.loads(body.decode("utf-8"))
            if not isinstance(document, dict) or not isinstance(document.get("learners"), dict):
                raise ValueError('the answers must be a JSON object with a "learners" object in it')
        except ValueError as e:
            return self.send_json(400, {"error": str(e)})
        try:
            saved_at = s.labels.save(document, s.marks_file)
        except OSError as e:
            sys.stderr.write(f"  COULD NOT SAVE the answers: {e}\n")
            return self.send_json(500, {"error": f"could not save: {e}"})
        self.send_json(200, {"ok": True, "saved_at": saved_at})


def already_serving(port, dance):
    """Is the program on this port a labelling server for this same dance?"""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/whoami", timeout=1.5) as r:
            who = json.loads(r.read(2000).decode("utf-8"))
        return isinstance(who, dict) and who.get("app") == APP and who.get("dance") == dance
    except Exception:                                          # anything else on that port: not ours
        return False


def open_server(dance, wanted):
    """Start listening. With no port asked for: 8765, or the next free port after it."""
    ports = [wanted] if wanted else list(range(DEFAULT_PORT, DEFAULT_PORT + 10))
    for port in ports:
        try:
            return Server(("127.0.0.1", port), Handler)
        except OSError:
            if already_serving(port, dance):                   # two servers would both write the same answers file
                raise SystemExit(f"The labelling server for {dance} is already running (in another window).\n"
                                 f"Open this address in your browser:\n\n    http://127.0.0.1:{port}/\n")
    if wanted:
        raise SystemExit(f"Port {wanted} is being used by another program. Leave --port out and a free one is found for you.")
    raise SystemExit(f"Ports {ports[0]} to {ports[-1]} are all being used by other programs. Pick another one with --port.")


def main():
    ap = argparse.ArgumentParser(description="Serve the blind labelling page for one dance (this computer only).")
    ap.add_argument("dance")
    ap.add_argument("--port", type=int, help=f"port to listen on (default: {DEFAULT_PORT}, or the next free port after it)")
    args = ap.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.dance):
        raise SystemExit("The dance name may only contain letters, digits, - and _.")
    folder = (ROOT / "out" / "blind" / args.dance).resolve()
    render = f".venv\\Scripts\\python.exe tools\\labeling\\render_blind.py {args.dance}"

    # Are the videos there?
    try:
        session = json.loads((folder / "session.json").read_text(encoding="utf-8"))
        learners = session["learners"]
        marks_file = session["marks_file"]
    except (OSError, ValueError, KeyError):
        raise SystemExit(f"The videos for {args.dance} have not been rendered yet (no usable {folder / 'session.json'}).\n"
                         f"Render them first, from the project folder:\n    {render}")
    missing = [x["video"] for x in learners if not (folder / x["video"]).is_file()]
    if not learners or missing:
        raise SystemExit(f"The videos for {args.dance} are not all there" + (f" (missing: {', '.join(missing)})" if missing else "") + ".\n"
                         f"Render them again, from the project folder:\n    {render}")
    if not PAGE.is_file():
        raise SystemExit(f"The page is missing: {PAGE}")

    # Are answers already on disk, and do they belong to these videos?
    labels = Labels(args.dance, folder)
    try:
        saved = labels.read()
    except (OSError, ValueError) as e:
        raise SystemExit(f"The saved answers in {labels.path} cannot be read ({e}).\nMove that file away, or repair it, before starting.")
    if saved and saved.get("marks_file") not in (None, marks_file):
        raise SystemExit(f"The saved answers in {labels.path} were given for {saved.get('marks_file')}, but the videos now use {marks_file}.\n"
                         "Move number 5 would not mean the same move. Move the old answers file away (keep it), then start again.")

    server = open_server(args.dance, args.port)
    server.folder, server.labels, server.marks_file = folder, labels, marks_file
    port = server.server_address[1]
    copy = labels.backup()

    done = sum(len((who or {}).get("moves", {})) for who in saved.get("learners", {}).values()) if saved else 0
    print(f"Blind labelling: {args.dance}, {len(learners)} learners ({', '.join(x['id'] for x in learners)}), "
          f"{len(session.get('moves', []))} moves each, marks {marks_file}")
    print(f"  answers are saved in {labels.path.relative_to(ROOT)}" + (f" ({done} moves already have answers)" if done else " (none yet)"))
    if copy:
        print(f"  a copy of the answers as they were just now: {copy.relative_to(ROOT)}")
    if not args.port and port != DEFAULT_PORT:
        print(f"  (port {DEFAULT_PORT} is used by another program on this computer, so this runs on port {port})")
    print(f"\nOpen this address in your browser:\n\n    http://127.0.0.1:{port}/\n")
    print("Leave this window open while you work. To stop: press Ctrl+C here.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped. Everything that showed as Saved on the page is in the answers file.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
