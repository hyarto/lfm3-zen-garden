"""Tiny local stand-ins for the LAN services."""
import base64
import io
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from PIL import Image


def png_bytes(color=(90, 120, 100)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (32, 32), color).save(buf, "PNG")
    return buf.getvalue()


def serve(routes: dict):
    """routes: path -> callable(request_body) -> (status, content_type, bytes). Returns (base_url, server, log)."""
    log = []

    class Handler(BaseHTTPRequestHandler):
        def _go(self):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            log.append((self.path, body))
            route = routes.get(self.path.split("?")[0])
            status, ctype, data = route(body) if route else (404, "text/plain", b"no")
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.end_headers()
            self.wfile.write(data)

        do_GET = do_POST = _go

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}", server, log


def qwen_image(body: bytes):
    out = {"data": [{"b64_json": base64.b64encode(png_bytes()).decode()}]}
    return 200, "application/json", json.dumps(out).encode()
