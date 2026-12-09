"""Small LAN-only diagnostic view of the latest Leap stereo frame."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import time


PAGE = b"""<!doctype html>
<html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Neuro-Fly Leap Live</title>
<style>body{background:#121923;color:#edf2f7;font:16px sans-serif;margin:2rem auto;max-width:1000px;padding:0 1rem}
img{width:100%;height:auto;background:#202936;border-radius:8px}p{color:#bdc9d6}</style></head>
<body><h1>Leap IR Live</h1><p>Links und rechts zeigen die mittleren Bildbereiche der IR-Kameras.</p>
<img id="frame" alt="Warte auf ein Bild vom Leap"><p id="status">Verbinde ...</p>
<script>
const frame = document.getElementById('frame'), status = document.getElementById('status');
async function refresh() {
  try {
    const response = await fetch('/frame.jpg', {cache:'no-store'});
    if (!response.ok) throw new Error('Kein aktuelles Bild');
    const blob = await response.blob(), next = URL.createObjectURL(blob), previous = frame.src;
    frame.src = next;
    if (previous.startsWith('blob:')) URL.revokeObjectURL(previous);
    status.textContent = 'Live';
  } catch (error) {
    if (frame.src.startsWith('blob:')) URL.revokeObjectURL(frame.src);
    frame.removeAttribute('src');
    status.textContent = 'Warte auf aktuelle Bilder ...';
  }
  setTimeout(refresh, 300);
}
refresh();
</script></body></html>"""


class LiveView:
    """Serve the most recent JPEG without retaining a recording."""

    def __init__(self, port: int):
        self.lock = threading.Lock()
        self.image = None
        self.captured_at = 0.0
        view = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                path = self.path.split("?", 1)[0]
                if path == "/":
                    self.respond(200, "text/html; charset=utf-8", PAGE)
                elif path == "/frame.jpg":
                    with view.lock:
                        frame = view.image if time.monotonic() - view.captured_at <= 2 else None
                    if frame is None:
                        self.respond(503, "text/plain", b"No current frame")
                    else:
                        self.respond(200, "image/jpeg", frame)
                else:
                    self.respond(404, "text/plain", b"Not found")

            def respond(self, status, content_type, body):
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                try:
                    self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError):
                    pass

            def log_message(self, format, *args):
                pass

        self.server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
        self.server.daemon_threads = True
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def publish(self, jpeg: bytes, timestamp: float) -> None:
        with self.lock:
            self.image = jpeg
            self.captured_at = timestamp

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
