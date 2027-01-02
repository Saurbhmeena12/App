"""Convert the Hindi DSL chapters in content/*.txt into the JSON bundle the Android app ships.

Output: app/src/main/assets/current_affairs_2026.json
"""
import glob
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "pdfbook"))

from build import CONTENT_DIR, parse_file  # noqa: E402

OUT = os.path.join(ROOT, "app", "src", "main", "assets", "current_affairs_2026.json")

PLAIN = ("p", "b", "n", "note")


def clean(s):
    if not isinstance(s, str):
        return s
    for tag in ("<b>", "</b>", "<s>", "</s>", "<m>", "</m>"):
        s = s.replace(tag, "")
    return s.strip()


def block_out(b):
    t = b["t"]
    if t in ("h1", "h2", "h3", "page"):
        return None
    if t in PLAIN:
        return {"type": t, "text": clean(b["text"])}
    if t == "box":
        body = []
        for ln in b["body"]:
            if isinstance(ln, (list, tuple)):
                body.append({"type": ln[0], "text": clean(ln[1])})
            else:
                body.append({"type": "p", "text": clean(ln)})
        return {"type": "box", "kind": b["kind"], "title": clean(b["title"]), "body": body}
    if t == "table":
        return {"type": "table", "hdr": [clean(x) for x in b["hdr"]],
                "rows": [[clean(c) for c in r] for r in b["rows"]],
                "widths": b.get("widths") or []}
    if t == "mcq":
        return {"type": "mcq", "q": clean(b["q"]), "opts": [clean(o) for o in b["opts"]],
                "ans": clean(b["ans"]), "exp": clean(b["exp"])}
    if t == "diagram":
        return {"type": "diagram", "kind": b["kind"], "title": clean(b["title"]),
                "rows": [[clean(c) for c in r] for r in b["rows"]]}
    if t == "tl":
        return {"type": "tl", "date": clean(b["date"]), "text": clean(b["text"])}
    if t == "kv":
        return {"type": "kv", "k": clean(b["k"]), "v": clean(b["v"])}
    if t == "two":
        return {"type": "two", "head1": clean(b["head1"]), "head2": clean(b["head2"]),
                "body": [{"side": s, "text": clean(t2)} for s, t2 in b["body"]]}
    return {"type": "p", "text": ""}


def main():
    chapters = []
    mcq_total = 0
    for path in sorted(glob.glob(os.path.join(CONTENT_DIR, "*.txt"))):
        blocks = parse_file(path)
        ch = None
        sec = None
        for b in blocks:
            if b["t"] == "h1":
                ch = {"num": b["num"], "title": clean(b["title"]), "sub": clean(b.get("sub") or ""),
                      "intro": clean(b.get("list") or ""), "sections": []}
                chapters.append(ch)
                sec = None
                continue
            if ch is None:
                continue
            if b["t"] == "h2":
                sec = {"title": clean(b["text"]), "blocks": []}
                ch["sections"].append(sec)
                continue
            out = block_out(b)
            if out is None:
                continue
            if sec is None:
                sec = {"title": "", "blocks": []}
                ch["sections"].append(sec)
            sec["blocks"].append(out)
            if out["type"] == "mcq":
                mcq_total += 1
    payload = {
        # Edition tag is anchored to the *book year* (2026), not the build year,
        # so a 2027 rebuild does not label a 2026 book as "2027.x".
        "version": "2026.%d.%d" % (time.gmtime().tm_mon, time.gmtime().tm_mday),
        "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "title": "समसामयिकी 2026",
        "subtitle": "वार्षिक समसामयिकी — SSC • रेलवे NTPC • RPSC • UPSC • बैंकिंग • पुलिस • रक्षा",
        "chapters": chapters,
        "stats": {"chapters": len(chapters), "mcq": mcq_total,
                  "sections": sum(len(c["sections"]) for c in chapters)},
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, separators=(",", ":"))
    print("wrote", OUT, os.path.getsize(OUT) // 1024, "KB",
          payload["stats"])


if __name__ == "__main__":
    main()