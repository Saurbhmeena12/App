"""Sanity-check the content DSL files."""
import sys, glob, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import parse_file, CONTENT_DIR
files = sorted(glob.glob(os.path.join(CONTENT_DIR, "*.txt")))
bad = 0
tot = 0
mcq = 0
dia = 0
for f in files:
    blocks = parse_file(f)
    from collections import Counter
    c = Counter(b["t"] for b in blocks)
    print(os.path.basename(f), "blocks", len(blocks), dict(c))
    for b in blocks:
        if b["t"] == "table":
            nh = len(b["hdr"])
            for r in b["rows"]:
                if len(r) != nh:
                    print("  !! row width", len(r), "vs hdr", nh, r[:2]); bad += 1
        if b["t"] == "mcq":
            if len(b["opts"]) != 4:
                print("  !! mcq opts", len(b["opts"]), b["q"][:40]); bad += 1
            if b["ans"] not in b["opts"]:
                print("  !! mcq answer not in options:", b["q"][:40]); bad += 1
            mcq += 1
        if b["t"] == "diagram":
            dia += 1
            if not b["rows"]:
                print("  !! empty diagram", b["kind"]); bad += 1
            for r in b["rows"]:
                if len(r) < 2 and b["kind"] in ("bars", "cols", "donut", "timeline", "mind", "stats"):
                    print("  !! diagram row too short", b["kind"], r); bad += 1
        if b["t"] == "box":
            for ln in b["body"]:
                if isinstance(ln, str) and ln.strip() == "":
                    bad += 1
    tot += len(blocks)
print("files", len(files), "blocks", tot, "mcq", mcq, "diagrams", dia, "problems", bad)
