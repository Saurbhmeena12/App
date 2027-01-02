"""Book builder: parses the content DSL and renders the full-colour Hindi PDF."""
import os
import re
import sys
import glob
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from engine import (RLBackend, PilBackend, measure, wrap, fonts)
from layout import (Flow, NAVY, NAVY_D, NAVY_L, GOLD, GOLD_L, PAPER, INK, GREY, GREY_L, RULE,
                    BOX, PAGE_W, PAGE_H)

CONTENT_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "content"))
OUT_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "build"))


class NullBackend:
    def __init__(self, *a, **k):
        self.pageno = 0

    def show_page(self):
        self.pageno += 1

    def save(self):
        pass

    def __getattr__(self, name):
        return lambda *a, **k: None


# ---------------------------------------------------------------- parser
TAGS = ("@H1|", "@H2|", "@H3|", "@P|", "@B|", "@N|", "@BOX:", "@TABLE", "@MCQ|",
        "@PAGE", "@NOTE|", "@TL|", "@KV|", "@TWO|", "@ENDBOX", "@ENDTABLE",
        "@DIAGRAM|", "@ENDDIAGRAM")


def _is_block_end(line):
    return any(line.startswith(t) for t in TAGS)


def parse_file(path):
    """Parse a content file into a list of block dicts."""
    blocks = []
    lines = open(path, encoding="utf-8").read().split("\n")
    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.rstrip()
        if not line.strip() or line.strip().startswith("//"):
            i += 1
            continue
        if line.startswith("@H1|"):
            parts = line.split("|")
            blocks.append({"t": "h1", "num": parts[1], "title": parts[2],
                           "sub": parts[3] if len(parts) > 3 else "",
                           "list": parts[4] if len(parts) > 4 else ""})
        elif line.startswith("@H2|"):
            blocks.append({"t": "h2", "text": line[4:]})
        elif line.startswith("@H3|"):
            blocks.append({"t": "h3", "text": line[4:]})
        elif line.startswith("@P|"):
            blocks.append({"t": "p", "text": line[3:]})
        elif line.startswith("@B|"):
            blocks.append({"t": "b", "text": line[3:]})
        elif line.startswith("@N|"):
            blocks.append({"t": "n", "text": line[3:]})
        elif line.startswith("@BOX:"):
            kind = line[5:].split("|")[0].strip()
            title = line.split("|")[1] if "|" in line else ""
            body = []
            i += 1
            while i < len(lines) and not _is_block_end(lines[i]):
                t = lines[i].rstrip()
                if t.startswith("~"):
                    body.append(("b", t[1:].strip()))
                else:
                    body.append(t.strip())
                i += 1
            blocks.append({"t": "box", "kind": kind, "title": title, "body": body})
            i -= 1
        elif line.startswith("@TABLE"):
            parts = line.split("|")
            hdr = parts[1].split(";")
            widths = None
            if len(parts) > 2 and parts[2].strip():
                widths = [float(x) for x in parts[2].split(",")]
            rows = []
            i += 1
            while i < len(lines) and not _is_block_end(lines[i]):
                t = lines[i].rstrip()
                if t.strip():
                    rows.append(t.split(";"))
                i += 1
            blocks.append({"t": "table", "hdr": hdr, "widths": widths, "rows": rows})
            i -= 1
        elif line.startswith("@MCQ|"):
            parts = line.split("|")
            q = parts[1]
            opts = parts[2].split(";")
            ans = parts[3] if len(parts) > 3 else ""
            exp = parts[4] if len(parts) > 4 else ""
            blocks.append({"t": "mcq", "q": q, "opts": opts, "ans": ans, "exp": exp})
        elif line.startswith("@DIAGRAM|"):
            parts = line.split("|")
            kind = parts[1].strip() if len(parts) > 1 else "bars"
            title = parts[2].strip() if len(parts) > 2 else ""
            rows = []
            i += 1
            while i < len(lines) and not lines[i].startswith("@ENDDIAGRAM"):
                t = lines[i].rstrip()
                if t.strip():
                    rows.append(t.split("|"))
                i += 1
            blocks.append({"t": "diagram", "kind": kind, "title": title, "rows": rows})
        elif line.startswith("@PAGE"):
            blocks.append({"t": "page"})
        elif line.startswith("@NOTE|"):
            blocks.append({"t": "note", "text": line[6:]})
        elif line.startswith("@TL|"):
            # timeline entry: date|event
            parts = line.split("|")
            blocks.append({"t": "tl", "date": parts[1], "text": parts[2]})
        elif line.startswith("@KV|"):
            parts = line.split("|")
            blocks.append({"t": "kv", "k": parts[1], "v": parts[2]})
        elif line.startswith("@TWO|"):
            parts = line.split("|")
            blocks.append({"t": "two", "head1": parts[1], "head2": parts[2],
                           "body": []})
            i += 1
            while i < len(lines) and not lines[i].startswith("@ENDTWO"):
                t = lines[i].rstrip()
                if t.startswith("~"):
                    blocks[-1]["body"].append((1, t[1:].strip()))
                elif t.startswith("-"):
                    blocks[-1]["body"].append((2, t[1:].strip()))
                i += 1
        i += 1
    return blocks


def load_content():
    files = sorted(glob.glob(os.path.join(CONTENT_DIR, "*.txt")))
    all_blocks = []
    for f in files:
        all_blocks.extend(parse_file(f))
    return all_blocks


# ---------------------------------------------------------------- render
class Book:
    def __init__(self, backend, toc_entries=None, page_offset=0, verbose=False):
        self.backend = backend
        self.f = Flow(backend)
        self.toc_entries = toc_entries or []
        self.page_offset = page_offset
        self.outline_entries = []   # (level, title, page)
        self.first_content_page = None
        self.verbose = verbose
        self.mcq_no = 0

    # ---- front matter
    def cover(self):
        f = self.f
        W, H = PAGE_W, PAGE_H
        f.b_rect(0, 0, W, H, fill=NAVY_D)
        f.b_rect(0, 0, W, 330, fill=NAVY)
        # decorative bars (right side, below the feature strip)
        for i in range(10):
            f.b_rect(W - 60 - i * 22, 430, 5, 120 - i * 9, fill=mixc(NAVY_L, GOLD, 0.30 - 0.025 * i))
        f.b_rect(0, 430, 120, 3, fill=GOLD)
        # tricolour bar
        f.b_rect(0, H - 44, W / 3.0, 44, fill="#FF9933")
        f.b_rect(W / 3.0, H - 44, W / 3.0, 44, fill="#FFFFFF")
        f.b_rect(2 * W / 3.0, H - 44, W / 3.0, 44, fill="#138808")
        f.circle(W / 2.0, H - 22, 10, fill="#000080")
        f.circle(W / 2.0, H - 22, 3.0, fill="#FFFFFF")
        # title block
        f.text(W / 2, 96, "वार्षिक समसामयिकी पुस्तिका", 12.5, "SemiBold", GOLD_L, align="center")
        f.text(W / 2, 162, "समसामयिकी 2026", 42, "Black", "#FFFFFF", align="center")
        f.text(W / 2, 196, "ANNUAL CURRENT AFFAIRS  ·  HINDI EDITION", 11.5, "Medium", GOLD, align="center")
        f.rule(W / 2 - 160, 216, 320, GOLD, 1.2)
        f.text(W / 2, 242, "1 जनवरी 2026 – 31 दिसंबर 2026", 14.5, "Bold", "#FFFFFF", align="center")
        f.text(W / 2, 266, "पूर्ण वर्ष  •  12 माह  •  27 विषय  •  राजस्थान विशेष", 9.6, "Regular",
               "#C9D6EA", align="center")
        f.text(W / 2, 290, "300+ MCQ  •  500 एक-पंक्ति तथ्य  •  200 आंकड़े", 9.6, "SemiBold", GOLD_L,
               align="center")
        # feature strip
        y0 = 330
        items = [("₹53.5 लाख करोड़", "बजट 2026-27"), ("131", "पद्म पुरस्कार"),
                 ("85", "एशियाई खेल पदक"), ("6.00%", "RBI रेपो दर")]
        cw = 128
        for i, (big, small) in enumerate(items):
            x = 42 + i * (cw + 7.6)
            f.b_rect(x, y0, cw, 50, fill=mixc(NAVY_L, "#FFFFFF", 0.10), stroke=GOLD, lw=0.5, radius=3)
            f.text(x + cw / 2, y0 + 21, big, 11.2, "Bold", GOLD_L, align="center")
            f.text(x + cw / 2, y0 + 36, small, 7.8, "Medium", "#C9D6EA", align="center")
        # info block
        f.text(42, 470, "इस पुस्तिका में", 10.5, "Bold", GOLD)
        f.text(42, 488, "जनवरी–जून 2026 विस्तृत  |  जुलाई–दिसंबर 2026 संपूर्ण  |  राजस्थान विशेष अध्याय",
               8.8, "Regular", "#E6ECF6")
        f.text(42, 502, "विषय-वार: अर्थव्यवस्था, विज्ञान व अंतरिक्ष, रक्षा, खेल, पुरस्कार, नियुक्तियां, दिवस,",
               8.8, "Regular", "#E6ECF6")
        f.text(42, 516, "रिपोर्ट व रैंकिंग, पर्यावरण, चुनाव, संविधान, संस्कृति, योजनाएं + 22 इन्फोग्राफिक्स",
               8.8, "Regular", "#E6ECF6")
        f.text(42, 556, "परीक्षा हेतु उपयोगी", 10.5, "Bold", GOLD)
        f.text(42, 574, "SSC (CGL/CHSL/MTS) • रेलवे (NTPC/Group D) • RPSC • UPSC • बैंकिंग • पुलिस",
               8.8, "Regular", "#E6ECF6")
        f.text(42, 588, "रक्षा सेनाएं • राज्य PSC • सभी प्रतियोगी परीक्षाएं", 8.8, "Regular", "#E6ECF6")
        f.text(42, 628, "सत्यापित स्रोत : PIB • RBI • ISRO • DRDO • MoD • MHA • MoSPI • ECI • UN • UNESCO •",
               8.0, "Regular", "#9FB2CC")
        f.text(42, 641, "Welthungerhilfe • IEP • Oxford WRC • IMD • राजस्थान सरकार • Wikipedia",
               8.0, "Regular", "#9FB2CC")
        f.text(W - 42, 762, "संस्करण 1.0  |  जनवरी 2027", 8.4, "Medium", "#7E93B0", align="right")
        self.f.page()

    def about_page(self):
        f = self.f
        f.doc.show_header = False
        f.doc.show_footer = True
        f.doc._draw_chrome()
        f.y = f.doc.margin["t"]
        f.heading("इस पुस्तिका का उपयोग", 2, space_before=0)
        f.paragraph("यह पुस्तिका 1 जनवरी 2026 से 31 दिसंबर 2026 तक की घटनाओं, नीतियों, आंकड़ों और "
                    "निर्णयों का व्यवस्थित संकलन है। प्रत्येक अध्याय में घटना का <b>दिनांक, स्थान, संबंधित "
                    "संस्था, महत्व, Static GK जुड़ाव और स्रोत</b> दिया गया है, जिससे परीक्षा में तथ्य "
                    "स्मरण करना आसान हो।")
        f.box("पुस्तिका की विशेषताएं", [
            ("b", "12 माह का विस्तृत कालक्रम — जनवरी से जून 2026 अधिक विस्तार से, जुलाई से दिसंबर तक सभी प्रमुख घटनाएं"),
            ("b", "27 विषय-वार अनुभाग + राजस्थान विशेष अध्याय + 500 एक-पंक्ति तथ्य + 200 आंकड़े + 300+ MCQ"),
            ("b", "लाल = अत्यंत महत्वपूर्ण तथ्य, नीला = Static GK, हरा = याद रखने की ट्रिक, नारंगी = महत्वपूर्ण आंकड़े, बैंगनी = संभावित प्रश्न"),
            ("b", "प्रत्येक MCQ के साथ चार विकल्प, सही उत्तर और व्याख्या"),
        ], kind="blue", size=9.0)
        f.box("सत्यापन और स्रोत", [
            "तथ्य आधिकारिक स्रोतों से सत्यापित किए गए हैं : PIB (Press Information Bureau), भारतीय रिज़र्व बैंक, "
            "ISRO, DRDO, रक्षा मंत्रालय, गृह मंत्रालय, MoSPI, चुनाव आयोग, संसद, UNFCCC, UNESCO, "
            "Welthungerhilfe, IEP, Oxford Wellbeing Research Centre, IMD तथा राजस्थान सरकार।",
            "जहां दो स्रोतों में मतभेद था (जैसे GSLV-F18/NVS-03 का लॉन्च दिनांक 28 अथवा 30 अक्टूबर 2026), "
            "पुस्तिका में दोनों संभावनाएं टिप्पणी के रूप में दी गई हैं। अनिश्चित या असत्यापित जानकारी "
            "जानबूझकर सम्मिलित नहीं की गई है।",
            "मुद्रित संस्करण में प्रत्येक तालिका के साथ इकाई, अवधि और स्रोत दिया गया है; अस्थायी (provisional) "
            "और अंतिम आंकड़ों को अलग रखा गया है।",
        ], kind="green", size=9.0)
        f.box("परीक्षा रणनीति", [
            ("b", "पहला चक्र : मासिक कालक्रम पढ़ें और हर माह के अंत में दिए गए MCQ हल करें।"),
            ("b", "दूसरा चक्र : विषय-वार अध्याय (अर्थव्यवस्था, विज्ञान, रक्षा, खेल, राजस्थान) दोहराएं।"),
            ("b", "तीसरा चक्र : अंतिम संशोधन कैप्सूल — 500 एक-पंक्ति तथ्य और 200 आंकड़े।"),
        ], kind="purple", size=9.0)
        f.page()

    def toc_pages(self):
        """Render TOC; returns number of pages used."""
        f = self.f
        f.doc.show_header = True
        f.doc.show_footer = True
        f.doc._draw_chrome()
        f.y = f.doc.margin["t"]
        f.heading("विषय-सूची", 1, space_before=0, space_after=2)
        f.paragraph("कुल 27 अध्याय • 366 बहुविकल्पीय प्रश्न • 22 इन्फोग्राफिक्स • 500 एक-पंक्ति तथ्य • 200 आंकड़े",
                    size=8.6, color=GREY, space_after=8)
        x0 = f.x
        colw = f.w
        y = f.y
        pages = 1
        for lvl, title, page, key in self.toc_entries:
            if lvl == 0:
                size, lead, wt = 9.7, 15.6, "Bold"
            else:
                size, lead, wt = 8.5, 11.8, "Regular"
            if y + lead > f.bottom - 4:
                f.page()
                y = f.y
                pages += 1
            tx = x0 + (0 if lvl == 0 else 14)
            ty = f.baseline(y, size, lead)
            if lvl == 0:
                f.b_rect(x0, y + 2.0, 3.2, lead - 4.2, fill=GOLD)
                tx = x0 + 10
            wtitle = f.text(tx, ty, title, size, wt, NAVY if lvl == 0 else INK)
            px = x0 + colw
            f.text(px, ty, str(page), size - 0.3, "Bold" if lvl == 0 else "Regular",
                   NAVY if lvl == 0 else GREY, fk="la", align="right")
            try:
                k2 = key if lvl == 0 else ("s%d" % page)
                f.link(k2, (x0 + 6, f.doc._y(ty + 3.5), x0 + colw + 2, f.doc._y(ty - 9)))
            except Exception:
                pass
            # dotted leader
            dx = tx + wtitle + 4
            dxmax = px - 16
            if dxmax - dx > 12:
                f.dots(dx, ty - 1.0, dxmax, 2.9, 0.9, "#B9C1CE")
            y += lead + (2.2 if lvl == 0 else 0.4)
        self.f.y = y
        return pages

    # ---- body rendering
    def render_blocks(self, blocks):
        f = self.f
        for blk in blocks:
            t = blk["t"]
            if t == "h1":
                self.chapter_page(blk)
            elif t == "h2":
                self.h2(blk["text"])
            elif t == "h3":
                f.heading(blk["text"], 3, space_before=4, space_after=3)
            elif t == "p":
                f.paragraph(blk["text"], space_after=4.2)
            elif t == "b":
                f.bullets([blk["text"]], gap=1.6)
            elif t == "n":
                f.bullets([blk["text"]], bullet="›", bullet_color=NAVY_L, gap=1.6)
            elif t == "note":
                f.paragraph(blk["text"], size=8.0, color=GREY, space_after=5)
            elif t == "box":
                f.box(blk["title"], blk["body"], kind=blk["kind"])
            elif t == "table":
                f.table(blk["hdr"], blk["rows"], widths=blk["widths"])
            elif t == "mcq":
                self.mcq_no += 1
                f.mcq(self.mcq_no, blk["q"], blk["opts"], blk["ans"], blk["exp"])
            elif t == "page":
                f.page()
            elif t == "tl":
                self.timeline_row(blk["date"], blk["text"])
            elif t == "kv":
                self.kv_row(blk["k"], blk["v"])
            elif t == "two":
                self.two_col(blk)
            elif t == "diagram":
                f.diagram(blk["kind"], blk["title"], blk["rows"])

    def timeline_row(self, date, text):
        f = self.f
        size = 8.8
        lead = 12.4
        lines = wrap(text, size, f.w - 86, "Regular")
        h = max(len(lines) * lead, lead) + 2
        f.ensure(h + 2)
        f.b_rect(f.x, f.y + 2, 74, h - 2, fill="#EAF1FB", radius=2)
        f.text(f.x + 37, f.baseline(f.y + 2, 7.9, lead), date, 7.9, "Bold", NAVY, fk="la",
               align="center")
        cy = f.y + 2
        for ln in lines:
            f.text(f.x + 82, f.baseline(cy, size, lead), ln, size, "Regular", INK)
            cy += lead
        f.y += h + 1.5

    def kv_row(self, k, v):
        f = self.f
        size = 8.9
        lead = 12.6
        klines = wrap(k, size, 150, "Bold")
        vlines = wrap(v, size, f.w - 165, "Regular")
        n = max(len(klines), len(vlines))
        h = n * lead + 4
        f.ensure(h)
        cy = f.y
        for i in range(n):
            if i < len(klines):
                f.text(f.x, f.baseline(cy, size, lead), klines[i], size, "Bold", NAVY)
            if i < len(vlines):
                f.text(f.x + 158, f.baseline(cy, size, lead), vlines[i], size, "Regular", INK)
            cy += lead
        f.rule(f.x, f.y + h - 1.5, f.w, "#E6EAF1", 0.5)
        f.y += h

    def two_col(self, blk):
        f = self.f
        gap = 12
        cw = (f.w - gap) / 2.0
        size = 8.5
        lead = 12.0
        # measure
        def render(side, head, x):
            items = [t for s, t in blk["body"] if s == side]
            wrapped = [wrap(t, size, cw - 10, "Regular") for t in items]
            return wrapped
        left = render(1, blk["head1"], f.x)
        right = render(2, blk["head2"], f.x + cw + gap)
        hl = 1 + sum(len(w) + 0.35 for w in left)
        hr = 1 + sum(len(w) + 0.35 for w in right)
        h = max(hl, hr) * lead + 14
        f.ensure(h + 4)
        for i, (head, x, wrapped) in enumerate([(blk["head1"], f.x, left),
                                                (blk["head2"], f.x + cw + gap, right)]):
            col = NAVY if i == 0 else "#1B6B3A"
            bg = "#EEF3FA" if i == 0 else "#EDF7F0"
            f.b_rect(x, f.y, cw, h, fill=bg, stroke=mixc(col, "#FFFFFF", 0.5), lw=0.5, radius=3)
            f.b_rect(x, f.y, cw, 15, fill=col, radius=3)
            f.text(x + 7, f.baseline(f.y + 1, 8.4, 13), head, 8.4, "Bold", "#FFFFFF")
            cy = f.y + 19
            for w in wrapped:
                for ln in w:
                    f.text(x + 7, f.baseline(cy, size, lead), ln, size, "Regular", INK)
                    cy += lead
                cy += lead * 0.35
        f.y += h + 7

    def h2(self, text):
        f = self.f
        f.ensure(46)
        f.y += 5
        f.b_rect(f.x, f.y, f.w, 15.5, fill=mixc(NAVY, "#FFFFFF", 0.90), radius=2)
        f.b_rect(f.x, f.y, 4, 15.5, fill=GOLD)
        f.text(f.x + 10, f.baseline(f.y + 0.8, 10.2, 14.5), text, 10.2, "Bold", NAVY)
        f.y += 15.5 + 5
        self.outline_entries.append((1, text, self.f.doc.page_no + self.page_offset, "s%d" % self.f.doc.page_no))
        self.f.bookmark("s%d" % self.f.doc.page_no, text, 1)

    def chapter_page(self, blk):
        f = self.f
        f.header = blk["title"]
        f.page(header=blk["title"])
        if self.first_content_page is None:
            self.first_content_page = self.f.doc.page_no
        doc = f.doc
        # chapter opener design
        W, H = PAGE_W, PAGE_H
        f.b_rect(f.x, f.y, f.w, 96, fill=NAVY, radius=4)
        f.b_rect(f.x, f.y + 96, f.w, 3, fill=GOLD)
        f.text(f.x + 18, f.y + 26, "अध्याय " + blk["num"], 10, "Bold", GOLD)
        tsize = 22.0
        avail = f.w - 96
        while tsize > 14.0 and measure(blk["title"], tsize, "Black") > avail:
            tsize -= 0.6
        f.text(f.x + 18, f.y + 62, blk["title"], tsize, "Black", "#FFFFFF")
        if blk["sub"]:
            f.text(f.x + 18, f.y + 84, blk["sub"], 9.4, "Medium", "#C9D6EA")
        # big number watermark
        f.text(f.x + f.w - 20, f.y + 80, blk["num"], 52, "Black", mixc(NAVY, "#FFFFFF", 0.16),
               align="right")
        f.y += 104
        if blk["list"]:
            f.box("इस अध्याय में", [blk["list"]], kind="blue", size=8.8, space_after=6)
        self.outline_entries.append((0, blk["title"], doc.page_no + self.page_offset, "c%s" % blk["num"]))
        self.f.bookmark("c%s" % blk["num"], blk["title"], 0)

    def finish(self):
        self.backend.save()


def mixc(c1, c2, t):
    from engine import mix
    return mix(c1, c2, t)


def _front_and_body(book, toc_entries):
    book.cover()
    book.about_page()
    n = book.toc_pages()
    book.render_blocks(BLOCKS)
    book.finish()
    return n


def build(out_path, preview_dir=None, verbose=True):
    global BLOCKS
    BLOCKS = load_content()
    if verbose:
        print("blocks:", len(BLOCKS))

    # --- pass 0: full render into a null backend to measure real page numbers
    b0 = NullBackend()
    book0 = Book(b0)
    toc_pages = _front_and_body(book0, None)

    def collect(bk):
        out = []
        for lvl, title, page, key in bk.outline_entries:
            k = key if lvl == 0 else ("s%d" % page)
            out.append((lvl, title, page, k))
        return out

    entries = collect(book0)

    # --- pass 1: confirm the TOC length is stable with these page numbers
    b1 = NullBackend()
    book1 = Book(b1, toc_entries=entries)
    n1 = _front_and_body(book1, entries)
    if n1 != toc_pages or [e[2] for e in collect(book1)] != [e[2] for e in entries]:
        toc_pages = n1
        entries = collect(book1)

    # --- final render
    backend = RLBackend(out_path, PAGE_W, PAGE_H)
    book = Book(backend, toc_entries=entries)
    _front_and_body(book, entries)
    print("TOC pages:", toc_pages, "total pages:", backend.c.getPageNumber()
          if hasattr(backend.c, 'getPageNumber') else '?')
    if preview_dir:
        pb = PilBackend(preview_dir, PAGE_W, PAGE_H, scale=2.6)
        book2 = Book(pb, toc_entries=entries)
        _front_and_body(book2, entries)
    return len(entries)


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, "current_affairs_2026.pdf")
    build(out, preview_dir=os.path.join(OUT_DIR, "png") if "--png" in sys.argv else None)