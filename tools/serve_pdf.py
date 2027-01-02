"""Tiny static server for the built book: download card at /, resumable PDF at /samasyiki-2026-v2.pdf.

Usage:  python3 tools/serve_pdf.py [port] [dir]
"""
import os
import re
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
ROOT = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "build", "download"))
PDF = "samasyiki-2026-v2.pdf"


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _serve_pdf(self, head=False):
        path = os.path.join(ROOT, PDF)
        if not os.path.exists(path):
            self.send_error(404, "PDF not built yet")
            return
        size = os.path.getsize(path)
        start, end = 0, size - 1
        status = 200
        rng = self.headers.get("Range")
        if rng:
            m = re.match(r"bytes=(\d*)-(\d*)", rng.strip())
            if m and (m.group(1) or m.group(2)):
                if m.group(1):
                    start = int(m.group(1))
                    end = int(m.group(2)) if m.group(2) else size - 1
                else:  # suffix range
                    start = max(0, size - int(m.group(2)))
                end = min(end, size - 1)
                if start > end or start >= size:
                    self.send_response(416)
                    self.send_header("Content-Range", "bytes */%d" % size)
                    self.end_headers()
                    return
                status = 206
        length = end - start + 1
        self.send_response(status)
        self.send_header("Content-Type", "application/pdf")
        self.send_header("Content-Length", str(length))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Disposition",
                         'attachment; filename="%s"' % PDF)
        if status == 206:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if head:
            return
        with open(path, "rb") as fh:
            fh.seek(start)
            remaining = length
            while remaining > 0:
                chunk = fh.read(min(1 << 16, remaining))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    return
                remaining -= len(chunk)

    def do_GET(self):
        if self.path.split("?")[0] in ("/" + PDF, "/download", "/download/" + PDF):
            return self._serve_pdf()
        return super().do_GET()

    def do_HEAD(self):
        if self.path.split("?")[0] in ("/" + PDF, "/download", "/download/" + PDF):
            return self._serve_pdf(head=True)
        return super().do_HEAD()


if __name__ == "__main__":
    os.makedirs(ROOT, exist_ok=True)
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print("serving %s on 0.0.0.0:%d (pdf: /%s)" % (ROOT, PORT, PDF), flush=True)
    srv.serve_forever()