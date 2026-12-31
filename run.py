import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from main import run_bot


class Health(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

    def log_message(self, format, *args):
        pass


def serve_health():
    port = int(os.getenv("PORT", 8000))
    HTTPServer(("0.0.0.0", port), Health).serve_forever()


if __name__ == "__main__":
    threading.Thread(target=serve_health, daemon=True).start()
    run_bot()