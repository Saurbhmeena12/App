"""
Hindi PDF book engine.
Shapes Devanagari text with HarfBuzz and draws glyph outlines as vector paths,
so the output PDF has correctly formed conjuncts, matras and ligatures.
"""
import os
import re
import uharfbuzz as hb
from fontTools.ttLib import TTFont as FTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.qu2cuPen import Qu2CuPen


def expand_quadratic(ops):
    """Convert TrueType qCurveTo (with implied on-curve points) to cubic beziers."""
    out = []
    cur = None
    for op in ops:
        if op[0] == "qCurveTo":
            pts = list(op[1])
            offs, end = pts[:-1], pts[-1]
            if not offs:
                out.append(("lineTo", (end,)))
                cur = end
                continue
            prev = cur
            for i, p in enumerate(offs):
                if i < len(offs) - 1:
                    nxt = ((p[0] + offs[i + 1][0]) / 2.0, (p[1] + offs[i + 1][1]) / 2.0)
                else:
                    nxt = end
                c1 = (prev[0] + 2.0 / 3.0 * (p[0] - prev[0]), prev[1] + 2.0 / 3.0 * (p[1] - prev[1]))
                c2 = (nxt[0] + 2.0 / 3.0 * (p[0] - nxt[0]), nxt[1] + 2.0 / 3.0 * (p[1] - nxt[1]))
                out.append(("curveTo", (c1, c2, nxt)))
                prev = nxt
            cur = end
        else:
            out.append(op)
            if op[0] in ("moveTo", "lineTo"):
                cur = op[1][0]
            elif op[0] == "curveTo":
                cur = op[1][-1]
            elif op[0] == "closePath":
                cur = None
    return out

FONT_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "fonts"))

# ---------------------------------------------------------------- fonts
FONT_FILES = {
    ("dv", "Regular"): "NotoSansDevanagari-Regular.ttf",
    ("dv", "Medium"): "NotoSansDevanagari-Medium.ttf",
    ("dv", "SemiBold"): "NotoSansDevanagari-SemiBold.ttf",
    ("dv", "Bold"): "NotoSansDevanagari-Bold.ttf",
    ("dv", "Black"): "NotoSansDevanagari-Black.ttf",
    ("la", "Regular"): "NotoSans-Regular.ttf",
    ("la", "Medium"): "NotoSans-Medium.ttf",
    ("la", "SemiBold"): "NotoSans-SemiBold.ttf",
    ("la", "Bold"): "NotoSans-Bold.ttf",
    ("la", "Black"): "NotoSans-Black.ttf",
    ("sym", "Regular"): "DejaVuSans.ttf",
    ("sym", "Bold"): "DejaVuSans-Bold.ttf",
}
WEIGHT_ALIAS = {"light": "Regular", "reg": "Regular", "normal": "Regular",
                "med": "Medium", "semi": "SemiBold", "bold": "Bold", "black": "Black"}


class Font:
    def __init__(self, path, key):
        self.key = key
        self.path = path
        self.ft = FTFont(path, lazy=False)
        self.cmap = self.ft.getBestCmap()
        self.upem = self.ft["head"].unitsPerEm
        self.glyphset = self.ft.getGlyphSet()
        self.order = self.ft.getGlyphOrder()
        self._outlines = {}
        blob = hb.Blob.from_file_path(path)
        self.hbfont = hb.Font(hb.Face(blob))
        self.hbfont.scale = (self.upem, self.upem)
        self.ascent = self.ft["hhea"].ascent
        self.descent = self.ft["hhea"].descent
        self._adv_cache = {}

    def has(self, ch):
        return ord(ch) in self.cmap

    def shape(self, text, script, lang):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        buf.script = script
        buf.language = lang
        buf.direction = "ltr"
        hb.shape(self.hbfont, buf)
        order = self.order
        res = []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            res.append((order[info.codepoint], pos.x_advance, pos.x_offset, pos.y_offset))
        return res

    def outline(self, gname):
        cached = self._outlines.get(gname)
        if cached is None:
            rec = DecomposingRecordingPen(self.glyphset)
            self.glyphset[gname].draw(rec)
            cached = expand_quadratic(rec.value)
            self._outlines[gname] = cached
        return cached


_FONTS = None


def fonts():
    global _FONTS
    if _FONTS is None:
        _FONTS = {}
        for (fk, wt), fn in FONT_FILES.items():
            _FONTS[(fk, wt)] = Font(os.path.join(FONT_DIR, fn), (fk, wt))
    return _FONTS


DEV_RANGES = [(0x0900, 0x097F), (0xA8E0, 0xA8FF), (0x1CD0, 0x1CFF)]
DEV_EXTRA = {0x0964, 0x0965, 0x200C, 0x200D, 0x25CC, 0xFE00, 0xFE0F, 0x20B9, 0x2018,
             0x2019, 0x201C, 0x201D, 0x2013, 0x2014, 0x2026, 0x00A0, 0x2212}


def _is_dev(ch):
    cp = ord(ch)
    for a, b in DEV_RANGES:
        if a <= cp <= b:
            return True
    return cp in DEV_EXTRA


def pick_font(ch, fk):
    """Return (fontkey, weight) fallback chain resolution for a char."""
    F = fonts()
    if _is_dev(ch):
        return "dv"
    if ("la", "Regular") in F and F[("la", "Regular")].has(ch):
        return "la"
    if F[("dv", "Regular")].has(ch):
        return "dv"
    if F[("sym", "Regular")].has(ch):
        return "sym"
    if F[("la", "Regular")].has(ch):
        return "la"
    return "dv"


def _script_for(fk):
    return ("Deva", "hi") if fk == "dv" else ("Latn", "en")


def shape_text(text, fk, weight="Regular"):
    """Shape a run of text that is homogeneous in font kind."""
    F = fonts()
    f = F[(fk, weight)]
    script, lang = _script_for(fk)
    shaped = f.shape(text, script, lang)
    return f, shaped


def split_spans(text):
    """Split text into [(chunk, weight)] honoring <b>..</b> and <s>..</s> (semi)."""
    parts = re.split(r"(<b>|</b>|<s>|</s>|<m>|</m>)", text)
    weight = "Regular"
    out = []
    for p in parts:
        if p == "<b>":
            weight = "Bold"
        elif p == "<s>":
            weight = "SemiBold"
        elif p == "<m>":
            weight = "Medium"
        elif p in ("</b>", "</s>", "</m>"):
            weight = "Regular"
        elif p:
            out.append((p, weight))
    return out


def text_runs(text):
    """Split text into list of (chunk, fk, weight) runs by script+weight."""
    runs = []
    for chunk, weight in split_spans(text):
        cur = ""
        curf = None
        for ch in chunk:
            fk = pick_font(ch, None)
            if curf is None or fk == curf:
                cur += ch
                curf = fk
            else:
                runs.append((cur, curf, weight))
                cur = ch
                curf = fk
        if cur:
            runs.append((cur, curf, weight))
    return runs


def measure(text, size, weight="Regular"):
    """Width of text in points."""
    F = fonts()
    total = 0.0
    for chunk, fk, wt in text_runs(text):
        w = WEIGHT_ALIAS.get(weight, weight)
        if wt != "Regular" and (fk, wt) not in F:
            wt = "Regular"
        f = F[(fk, wt if wt != "Regular" else "Regular")]
        script, lang = _script_for(fk)
        if not chunk:
            continue
        buf = hb.Buffer()
        buf.add_str(chunk)
        buf.guess_segment_properties()
        buf.script = script
        buf.language = lang
        buf.direction = "ltr"
        hb.shape(f.hbfont, buf)
        total += sum(p.x_advance for p in buf.glyph_positions) * size / f.upem
    return total


def tokenize(text):
    """Split into words keeping spaces as separate tokens."""
    return re.findall(r"\s+|[^\s]+", text)


def wrap(text, size, width, weight="Regular"):
    """Greedy wrap; returns list of lines (strings)."""
    words = tokenize(text)
    lines = []
    cur = ""
    for w in words:
        if w.isspace():
            if cur:
                cur += " "
            continue
        cand = cur + w
        if measure(cand, size, weight) <= width or not cur:
            cur = cand
        else:
            lines.append(cur.rstrip())
            cur = w
            # break over-long single word
            while measure(cur, size, weight) > width and len(cur) > 1:
                lo, hi = 1, len(cur)
                while lo < hi:
                    mid = (lo + hi + 1) // 2
                    if measure(cur[:mid], size, weight) <= width:
                        lo = mid
                    else:
                        hi = mid - 1
                lines.append(cur[:lo])
                cur = cur[lo:]
    if cur.strip():
        lines.append(cur.rstrip())
    return lines


# ---------------------------------------------------------------- colours
def hexcol(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def mix(c1, c2, t):
    a, b = hexcol(c1), hexcol(c2)
    return "#%02X%02X%02X" % tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def lighten(c, t):
    return mix(c, "#FFFFFF", t)


def darken(c, t):
    return mix(c, "#000000", t)


# ---------------------------------------------------------------- PDF text layer
def _tight_path_precision(digits=2):
    """Round glyph-path coordinates to `digits` decimals (0.01 pt is invisible)."""
    try:
        import reportlab.pdfgen.pathobject as _po
        fmt = "%%.%df" % digits

        def _fp(*args):
            out = []
            for v in args:
                t = fmt % float(v)
                if "." in t:
                    t = t.rstrip("0").rstrip(".")
                out.append(t if t not in ("", "-0") else "0")
            return " ".join(out)

        _po.fp_str = _fp
    except Exception:
        pass


_SEARCH_FONTS = None


def search_fonts():
    """Register a ToUnicode-capable TTF pair for the invisible search layer."""
    global _SEARCH_FONTS
    if _SEARCH_FONTS is not None:
        return _SEARCH_FONTS
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    out = {}
    for key, fn in (("dv", "NotoSansDevanagari-Regular.ttf"), ("la", "DejaVuSans.ttf")):
        name = "SRCH-" + key
        try:
            pdfmetrics.registerFont(TTFont(name, os.path.join(FONT_DIR, fn)))
            out[key] = name
        except Exception:
            pass
    _SEARCH_FONTS = out
    return out


# ---------------------------------------------------------------- backends
class RLBackend:
    """ReportLab backend: everything is vector."""

    def __init__(self, path, page_w, page_h):
        from reportlab.pdfgen import canvas as _canvas
        from reportlab.lib.colors import HexColor
        self._canvas = _canvas
        self.HexColor = HexColor
        self.c = _canvas.Canvas(path, pagesize=(page_w, page_h), invariant=0)
        self.c.setTitle("भारत समसामयिकी 2026")
        self.c.setAuthor("समसामयिकी 2026 — वार्षिक समसामयिकी")
        self.c.setSubject("भारत समसामयिकी 2026 — SSC / RRB NTPC / RPSC / UPSC")
        self.c.setKeywords("समसामयिकी 2026, current affairs 2026, Hindi, SSC, RRB NTPC")
        self.W, self.H = page_w, page_h
        self._path = None
        self.searchable = True
        _tight_path_precision(int(os.environ.get("PDFBOOK_PRECISION", "2")))

    def show_page(self):
        self.c.showPage()

    def bookmark(self, key, title, level=0):
        """Register a destination key (no visible outline) for internal links."""
        try:
            self.c.bookmarkPage(key)
        except Exception:
            pass

    def link(self, key, rect, color=None):
        try:
            self.c.linkRect("", key, Rect=tuple(rect), relative=0, thickness=0,
                            color=color)
        except Exception:
            pass

    def save(self):
        self.c.save()

    def fill(self, color):
        self.c.setFillColor(self.HexColor(color))

    def stroke(self, color, width=0.6, dash=None):
        self.c.setStrokeColor(self.HexColor(color))
        self.c.setLineWidth(width)
        self.c.setDash(dash or [])

    def rect(self, x, y, w, h, fill=None, stroke=None, lw=0.6, radius=0, dash=None):
        c = self.c
        if fill:
            c.setFillColor(self.HexColor(fill))
        if stroke:
            c.setStrokeColor(self.HexColor(stroke))
            c.setLineWidth(lw)
            c.setDash(dash or [])
        if radius and radius > 0:
            c.roundRect(x, y, w, h, radius, stroke=1 if stroke else 0, fill=1 if fill else 0)
        else:
            c.rect(x, y, w, h, stroke=1 if stroke else 0, fill=1 if fill else 0)
        if stroke:
            c.setDash([])

    def line(self, x1, y1, x2, y2, color, lw=0.6, dash=None):
        c = self.c
        c.setStrokeColor(self.HexColor(color))
        c.setLineWidth(lw)
        c.setDash(dash or [])
        c.line(x1, y1, x2, y2)
        c.setDash([])

    def circle(self, cx, cy, r, fill=None, stroke=None, lw=0.8):
        c = self.c
        if fill:
            c.setFillColor(self.HexColor(fill))
        if stroke:
            c.setStrokeColor(self.HexColor(stroke))
            c.setLineWidth(lw)
        c.circle(cx, cy, r, stroke=1 if stroke else 0, fill=1 if fill else 0)

    def wedge(self, cx, cy, r, a0, a1, fill=None):
        """Pie slice. Angles in degrees, clockwise from 12 o'clock, page space."""
        c = self.c
        if fill:
            c.setFillColor(self.HexColor(fill))
        c.wedge(cx - r, cy - r, cx + r, cy + r, 90 - a1, a1 - a0,
                stroke=0, fill=1 if fill else 0)

    def poly(self, pts, fill=None):
        c = self.c
        if fill:
            c.setFillColor(self.HexColor(fill))
        p = c.beginPath()
        p.moveTo(*pts[0])
        for q in pts[1:]:
            p.lineTo(*q)
        p.close()
        c.drawPath(p, stroke=0, fill=1 if fill else 0)

    # --- vector glyph path drawing
    def begin_path(self):
        self._path = self.c.beginPath()

    def add_ops(self, ops, x, y, scale):
        p = self._path
        for op in ops:
            if op[0] == "moveTo":
                px, py = op[1][0]
                p.moveTo(x + px * scale, y + py * scale)
            elif op[0] == "lineTo":
                px, py = op[1][0]
                p.lineTo(x + px * scale, y + py * scale)
            elif op[0] == "curveTo":
                (ax, ay), (bx, by), (cx2, cy2) = op[1]
                p.curveTo(x + ax * scale, y + ay * scale,
                          x + bx * scale, y + by * scale,
                          x + cx2 * scale, y + cy2 * scale)
            elif op[0] == "closePath":
                p.close()

    def end_path(self, color, evenodd=False):
        self.c.setFillColor(self.HexColor(color))
        self.c.drawPath(self._path, stroke=0, fill=1, fillMode=1 if evenodd else 0)


class PilBackend:
    """Preview backend: rasterises the same layout to PNG for visual checks."""

    def __init__(self, outdir, page_w, page_h, scale=1.6):
        from PIL import Image, ImageDraw
        self.Image = Image
        self.ImageDraw = ImageDraw
        self.outdir = outdir
        self.W, self.H = page_w, page_h
        self.s = scale
        self.pageno = 0
        os.makedirs(outdir, exist_ok=True)
        self.img = Image.new("RGB", (int(page_w * scale), int(page_h * scale)), "white")
        self.d = ImageDraw.Draw(self.img)
        self._contours = []

    def show_page(self):
        self.img.save(os.path.join(self.outdir, "page_%02d.png" % (self.pageno + 1)))
        self.pageno += 1
        from PIL import Image
        self.img = Image.new("RGB", (int(self.W * self.s), int(self.H * self.s)), "white")
        self.d = self.ImageDraw.Draw(self.img)

    def save(self):
        self.img.save(os.path.join(self.outdir, "page_%02d.png" % (self.pageno + 1)))

    def _rgb(self, color):
        return tuple(int(color.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))

    def _sy(self, y):
        return self.H - y

    def wedge(self, cx, cy, r, a0, a1, fill=None):
        cy_img = self._sy(cy)
        self.d.pieslice([(cx - r) * self.s, (cy_img - r) * self.s,
                         (cx + r) * self.s, (cy_img + r) * self.s],
                        a0 - 90, a1 - 90, fill=self._rgb(fill) if fill else None)

    def poly(self, pts, fill=None):
        self.d.polygon([(x * self.s, self._sy(y) * self.s) for x, y in pts],
                       fill=self._rgb(fill) if fill else None)

    def rect(self, x, y, w, h, fill=None, stroke=None, lw=0.6, radius=0, dash=None):
        x0, y0 = x * self.s, (self._sy(y) - h) * self.s
        x1, y1 = (x + w) * self.s, self._sy(y) * self.s
        if fill:
            self.d.rectangle([x0, y0, x1, y1], fill=self._rgb(fill))
        if stroke:
            self.d.rectangle([x0, y0, x1, y1], outline=self._rgb(stroke), width=max(1, int(lw * self.s)))

    def line(self, x1, y1, x2, y2, color, lw=0.6, dash=None):
        self.d.line([x1 * self.s, self._sy(y1) * self.s, x2 * self.s, self._sy(y2) * self.s],
                    fill=self._rgb(color), width=max(1, int(lw * self.s)))

    def circle(self, cx, cy, r, fill=None, stroke=None, lw=0.8):
        box = [(cx - r) * self.s, (self._sy(cy) - r) * self.s, (cx + r) * self.s, (self._sy(cy) + r) * self.s]
        self.d.ellipse(box, fill=self._rgb(fill) if fill else None,
                       outline=self._rgb(stroke) if stroke else None, width=max(1, int(lw * self.s)))

    def begin_path(self):
        self._contours = []

    def add_ops(self, ops, x, y, scale):
        cur = None
        for op in ops:
            if op[0] == "moveTo":
                if cur:
                    self._contours.append(cur)
                px, py = op[1][0]
                cur = [(x + px * scale, y + py * scale)]
            elif op[0] == "lineTo":
                px, py = op[1][0]
                cur.append((x + px * scale, y + py * scale))
            elif op[0] == "curveTo":
                (ax, ay), (bx, by), (cx2, cy2) = op[1]
                p0 = cur[-1]
                x1, y1 = x + ax * scale, y + ay * scale
                x2, y2 = x + bx * scale, y + by * scale
                x3, y3 = x + cx2 * scale, y + cy2 * scale
                for i in range(1, 7):
                    t = i / 6.0
                    mt = 1 - t
                    bx = mt ** 3 * p0[0] + 3 * mt * mt * t * x1 + 3 * mt * t * t * x2 + t ** 3 * x3
                    by = mt ** 3 * p0[1] + 3 * mt * mt * t * y1 + 3 * mt * t * t * y2 + t ** 3 * y3
                    cur.append((bx, by))
            elif op[0] == "closePath":
                if cur:
                    self._contours.append(cur)
                cur = None
        if cur:
            self._contours.append(cur)

    def end_path(self, color, evenodd=False):
        rgb = self._rgb(color)
        for cont in self._contours:
            if len(cont) < 3:
                continue
            pts = [(px * self.s, self._sy(py) * self.s) for px, py in cont]
            self.d.polygon(pts, fill=rgb)


# ---------------------------------------------------------------- document
class Doc:
    """High level document: page flow, headers, footers, text and shapes."""

    def __init__(self, backend, width=595.2756, height=841.8898):
        self.b = backend
        self.W = width
        self.H = height
        self.page_no = 0
        self.margin = {"l": 42, "r": 42, "t": 60, "b": 46}
        self.content_w = self.W - self.margin["l"] - self.margin["r"]
        self.header_text = ""
        self.footer_text = ""
        self.header_color = "#12305B"
        self.rule_color = "#C9A227"
        self._prev_page_rule = False

    # ---- coordinates: everything is specified in top-down page coords
    def _y(self, y_top):
        return self.H - y_top

    def new_page(self, header=None, show_header=True, show_footer=True, chapter_color=None):
        if self.page_no > 0:
            self.b.show_page()
        self.page_no += 1
        self.page_no_now = self.page_no
        self.show_header = show_header
        self.show_footer = show_footer
        if header is not None:
            self.header_text = header
        self._draw_chrome()

    def _draw_chrome(self):
        if self.show_header:
            self.b.rect(self.margin["l"], self._y(44), self.content_w, 1.0, fill=self.rule_color)
            self._text(self.margin["l"], 37, self.header_text, "dv", "Medium", 7.6, self.header_color)
            self._text(self.margin["l"] + self.content_w, 37, "समसामयिकी 2026", "dv", "Regular", 7.6,
                       "#8A93A3", align="right")
        if self.show_footer:
            self.b.line(self.margin["l"], self.H - 44, self.W - self.margin["r"], self.H - 44,
                        "#DCE1EA", 0.7)
            self._text(self.margin["l"], self.H - 30, self.footer_text, "dv", "Regular", 7.0, "#8A93A3")
            self._text(self.margin["l"] + self.content_w, self.H - 30, str(self.page_no), "la",
                       "SemiBold", 8.2, self.header_color, align="right")

    # ---- primitives -------------------------------------------------
    def _text(self, x_top, y_top, text, fk="dv", weight="Regular", size=10, color="#111827",
              align="left", baseline="alphabetic"):
        """Draw a single line of text with (x_top, y_top) as the anchor.
        y_top is the baseline position measured from the top of the page."""
        w = measure(text, size, weight)
        if align == "center":
            x_top = x_top - w / 2.0
        elif align == "right":
            x_top = x_top - w
        self._draw_text_run(x_top, self._y(y_top), text, size, color, weight)
        return w

    def _draw_text_run(self, x, y, text, size, color, weight="Regular"):
        F = fonts()
        cx = x
        prev_end = None
        for chunk, fk, wt in text_runs(text):
            if not chunk:
                continue
            if (prev_end is not None and not chunk.startswith(" ")
                    and cx - prev_end > 0.32 * size):
                self._search_text(cx, y, " ", size, fk)
            self._search_text(cx, y, chunk, size, fk)
            w = wt if wt != "Regular" else weight
            w = WEIGHT_ALIAS.get(w, w)
            if (fk, w) not in F:
                w = "Bold" if w == "Black" else "Regular"
            if (fk, w) not in F:
                w = "Regular"
            f = F[(fk, w)]
            script, lang = _script_for(fk)
            buf = hb.Buffer()
            buf.add_str(chunk)
            buf.guess_segment_properties()
            buf.script = script
            buf.language = lang
            buf.direction = "ltr"
            hb.shape(f.hbfont, buf)
            scale = size / f.upem
            self.b.begin_path()
            order = f.order
            for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
                gname = order[info.codepoint]
                if gname not in (".notdef", "space", "nbspace"):
                    ops = f.outline(gname)
                    if ops:
                        self.b.add_ops(ops, cx + pos.x_offset * scale, y + pos.y_offset * scale, scale)
                cx += pos.x_advance * scale
            prev_end = cx
            self.b.end_path(color)

    def _search_text(self, x, y, s, size, fk):
        """Invisible (Tr 3) text so the vector-drawn Devanagari stays searchable."""
        if not getattr(self.b, "searchable", False):
            return
        if not s.strip():
            return
        try:
            key = "dv" if fk == "dv" else "la"
            name = search_fonts().get(key)
            if not name:
                return
            c = self.b.c
            t = c.beginText(x, y)
            t.setFont(name, size)
            t._code.append("3 Tr")
            t.textOut(s)
            c.drawText(t)
        except Exception:
            pass

    # ---- blocks ------------------------------------------------------
    def rect(self, x_top, y_top, w, h, fill=None, stroke=None, lw=0.6, radius=0, dash=None):
        self.b.rect(x_top, self._y(y_top + h), w, h, fill=fill, stroke=stroke, lw=lw,
                    radius=radius, dash=dash)

    def line(self, x1, y1, x2, y2, color, lw=0.6, dash=None):
        self.b.line(x1, self._y(y1), x2, self._y(y2), color, lw, dash)

    def circle(self, cx, cy, r, fill=None, stroke=None, lw=0.8):
        self.b.circle(cx, self._y(cy), r, fill=fill, stroke=stroke, lw=lw)