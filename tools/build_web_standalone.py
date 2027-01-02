#!/usr/bin/env python3
"""Build web/standalone.html — the whole app in ONE file (no server needed).

index.html + app.js + book.json are inlined, so the file can be copied to a phone
and opened straight from the file manager / WhatsApp, fully offline.
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
OUT = WEB / "standalone.html"

html = (WEB / "index.html").read_text(encoding="utf-8")
js = (WEB / "app.js").read_text(encoding="utf-8")
book = json.loads((WEB / "book.json").read_text(encoding="utf-8"))

# drop the external manifest / sw references (they do nothing on file://)
html = html.replace('<link rel="manifest" href="manifest.webmanifest">\n', '')
html = html.replace('<link rel="icon" href="icons/icon-192.png">', '')
html = html.replace('<link rel="apple-touch-icon" href="icons/icon-192.png">', '')

payload = "window.__BOOK__ = " + json.dumps(book, ensure_ascii=False, separators=(",", ":")) + ";"
html = html.replace(
    '<script src="app.js"></script>',
    "<script>\n" + payload + "\n</script>\n<script>\n" + js + "\n</script>",
)

OUT.write_text(html, encoding="utf-8")
print("wrote", OUT, f"{OUT.stat().st_size/1024:.0f} KB",
      book["stats"], "version", book["version"])
