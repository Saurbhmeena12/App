"""Block-level page layout for the Hindi current affairs book."""
import re
from engine import (Doc, RLBackend, PilBackend, measure, wrap, text_runs, fonts,
                    hexcol, mix, lighten, darken)

# ------------------------------------------------------------------ palette
NAVY = "#12305B"
NAVY_D = "#0B2244"
NAVY_L = "#1D4B87"
GOLD = "#C9A227"
GOLD_L = "#E9D48A"
PAPER = "#FFFFFF"
INK = "#16202E"
GREY = "#5B6675"
GREY_L = "#EEF1F5"
RULE = "#D8DEE7"

BOX = {
    "red":    ("#B3261E", "#FDECEA", "#8E1C15"),
    "blue":   ("#1D4B87", "#EAF1FB", "#12305B"),
    "green":  ("#1B6B3A", "#E9F6EE", "#12522B"),
    "orange": ("#B45309", "#FFF4E5", "#8A3E05"),
    "purple": ("#5B2E91", "#F3ECFB", "#43206E"),
}

PAGE_W, PAGE_H = 595.2756, 841.8898


class Flow:
    def __init__(self, backend, page_w=PAGE_W, page_h=PAGE_H, collect=False, header=""):
        self.backend = backend
        self.doc = Doc(backend, page_w, page_h)
        self._first_header = header
        self.collect = collect
        self.toc = []          # (level, text, page)
        self.body_size = 9.7
        self.leading = 14.5
        self.x = self.doc.margin["l"]
        self.w = self.doc.content_w
        self.y = self.doc.margin["t"]
        self.bottom = page_h - self.doc.margin["b"]
        self.header = ""
        self.footer = "सत्यापित स्रोतों पर आधारित वार्षिक समसामयिकी"
        self.doc.footer_text = self.footer
        self.doc.header_text = header
        self.doc.show_header = bool(header)
        self.doc.show_footer = True
        self.doc.page_no = 1
        self.doc._draw_chrome()

    # ---------------------------------------------------------------- chrome
    def page(self, header=None, show_header=True, show_footer=True):
        self.backend.show_page()
        self.doc.header_text = header if header is not None else self.header
        self.doc.show_header = show_header
        self.doc.show_footer = show_footer
        self.doc.page_no += 1
        self.doc._draw_chrome()
        self.y = self.doc.margin["t"]
        self.x = self.doc.margin["l"]

    def space_left(self):
        return self.bottom - self.y

    def ensure(self, h):
        if self.y + h > self.bottom:
            self.page()
            return True
        return False

    # ---------------------------------------------------------------- text
    def text(self, x, y, s, size=None, weight="Regular", color=INK, fk="dv", align="left",
             tracking=0.0):
        size = size or self.body_size
        w = measure(s, size, weight)
        if align == "center":
            x = x - w / 2
        elif align == "right":
            x = x - w
        self.doc._draw_text_run(x, self.doc._y(y), s, size, color, weight)
        return w

    def baseline(self, y_top, size=None, leading=None):
        size = size or self.body_size
        leading = leading or self.leading
        return y_top + leading * 0.735

    def paragraph(self, s, size=None, leading=None, color=INK, weight="Regular",
                  x=None, width=None, space_after=4.5, indent=0, first_indent=0,
                  align="left", fk="dv", keep_together=False):
        size = size or self.body_size
        leading = leading or self.leading
        x = self.x if x is None else x
        width = self.w if width is None else width
        lines = wrap(s, size, width - indent - first_indent, weight)
        h = len(lines) * leading
        if keep_together:
            self.ensure(h)
        for i, ln in enumerate(lines):
            self.ensure(leading)
            xx = x + indent + (first_indent if i == 0 else 0)
            self.text(xx, self.baseline(self.y, size, leading), ln, size, weight, color,
                      align="left" if align == "left" else align)
            self.y += leading
        self.y += space_after
        return h

    def heading(self, s, level=2, color=NAVY, space_before=6, space_after=5):
        sizes = {1: 17, 2: 12.6, 3: 10.8}
        leads = {1: 24, 2: 17, 3: 14.5}
        size = sizes[level]
        lead = leads[level]
        if level >= 2:
            self.ensure(space_before + lead + 12)
        self.y += space_before
        if level == 1:
            self.b_rect(self.x, self.y, 5, lead + 4, fill=GOLD)
            self.text(self.x + 12, self.baseline(self.y + 2, size, lead), s, size, "Bold", color)
            self.y += lead + 6
        else:
            self.text(self.x, self.baseline(self.y, size, lead), s, size,
                      "SemiBold" if level == 3 else "Bold", color)
            self.y += lead
        self.y += space_after

    def bullets(self, items, size=None, leading=None, bullet="•", color=INK,
                bullet_color=GOLD, x=None, width=None, indent=11, gap=2.2, dash=False):
        size = size or self.body_size
        leading = leading or self.leading
        x = self.x if x is None else x
        width = self.w if width is None else width
        for it in items:
            lines = wrap(it, size, width - indent, "Regular")
            for i, ln in enumerate(lines):
                self.ensure(leading)
                if i == 0:
                    self.text(x, self.baseline(self.y, size, leading), bullet, size, "Bold",
                              bullet_color)
                self.text(x + indent, self.baseline(self.y, size, leading), ln, size,
                          "Regular", color)
                self.y += leading
            self.y += gap
        self.y += 1.5

    def numbered(self, items, size=None, leading=None, color=INK, start=1, indent=15,
                 gap=2.6):
        size = size or self.body_size
        leading = leading or self.leading
        for i, it in enumerate(items):
            num = "%d." % (start + i)
            lines = wrap(it, size, self.w - indent, "Regular")
            for j, ln in enumerate(lines):
                self.ensure(leading)
                if j == 0:
                    self.text(self.x, self.baseline(self.y, size, leading), num, size, "Bold",
                              NAVY, fk="la")
                self.text(self.x + indent, self.baseline(self.y, size, leading), ln, size,
                          "Regular", color)
                self.y += leading
            self.y += gap
        self.y += 1.5

    # ---------------------------------------------------------------- shapes
    def b_rect(self, x, y, w, h, fill=None, stroke=None, lw=0.6, radius=0, dash=None):
        self.doc.rect(x, y, w, h, fill=fill, stroke=stroke, lw=lw, radius=radius, dash=dash)

    def circle(self, cx, cy, r, fill=None, stroke=None, lw=0.8):
        self.doc.circle(cx, cy, r, fill=fill, stroke=stroke, lw=lw)

    def bookmark(self, key, title, level=0):
        b = self.backend
        if hasattr(b, "bookmark"):
            b.bookmark(key, title, level)

    def link(self, key, rect):
        b = self.backend
        if hasattr(b, "link"):
            b.link(key, rect)

    def dots(self, x0, y, x1, step=3.0, r=0.9, color="#B9C1CE"):
        n = int((x1 - x0) / step)
        for i in range(n):
            self.doc.circle(x0 + i * step, y, r, fill=color)

    def rule(self, x, y, w, color=RULE, lw=0.8, dash=None):
        self.doc.line(x, y, x + w, y, color, lw, dash)

    def box(self, title, lines, kind="blue", size=None, leading=None, x=None, width=None,
            space_after=7, icon=None, title_size=None, body_color=None, bullets=False):
        size = size or 9.2
        leading = leading or 13.6
        x = self.x if x is None else x
        width = self.w if width is None else width
        fg, bg, dk = BOX[kind]
        pad_x, pad_y = 10, 7
        inner = width - pad_x * 2 - 5
        title_size = title_size or (size + 0.5)
        # measure
        tlines = wrap(title, title_size, inner, "Bold") if title else []
        blines = []
        for ln in lines:
            if isinstance(ln, tuple) and ln[0] == "b":
                blines.append(("b", wrap(ln[1], size, inner, "Regular")))
            else:
                blines.append(("p", wrap(ln, size, inner, "Regular")))
        h = pad_y
        if tlines:
            h += len(tlines) * (title_size + 4.5) + 3
        for kind_, lns in blines:
            h += len(lns) * leading + 2
        h += pad_y - 2
        if self.y + h > self.bottom:
            self.page()
        # draw background
        self.b_rect(x, self.y, width, h, fill=bg, stroke=lighten(fg, 0.55), lw=0.5, radius=3)
        self.b_rect(x, self.y, 4.2, h, fill=fg, radius=1.5)
        cy = self.y + pad_y
        if tlines:
            for ln in tlines:
                self.text(x + pad_x + 4, self.baseline(cy, title_size, title_size + 4.5), ln,
                          title_size, "Bold", fg)
                cy += title_size + 4.5
            cy += 3
        for kind_, lns in blines:
            for i, ln in enumerate(lns):
                if kind_ == "b":
                    self.text(x + pad_x + 4, self.baseline(cy, size, leading), "▪", size - 1.5,
                              "Bold", fg)
                    self.text(x + pad_x + 15, self.baseline(cy, size, leading), ln, size,
                              "Regular", body_color or INK)
                else:
                    self.text(x + pad_x + 4, self.baseline(cy, size, leading), ln, size,
                              "Regular", body_color or INK)
                cy += leading
            cy += 2
        self.y += h + space_after

    # ---------------------------------------------------------------- table
    def table(self, headers, rows, widths=None, size=8.7, leading=12.2, header_bg=NAVY,
              header_fg="#FFFFFF", zebra="#F4F7FB", grid="#C9D3E0", align=None,
              space_after=8, first_col_bold=False, title=None, header_size=None):
        """widths: relative widths (fractions or ints)."""
        n = len(headers)
        rows = [(list(r) + [""] * n)[:n] for r in rows]
        if widths is None:
            widths = [1.0 / n] * n
        tot = float(sum(widths))
        cw = [self.w * w / tot for w in widths]
        xs = [self.x]
        for c in cw[:-1]:
            xs.append(xs[-1] + c)
        hs = header_size or size
        pad_x, pad_y = 5, 3.4
        align = align or ["left"] * n

        def cell_lines(txt, i):
            return wrap(str(txt), size, cw[i] - pad_x * 2, "Regular")

        def header_lines(txt, i):
            return wrap(str(txt), hs, cw[i] - pad_x * 2, "SemiBold")

        def row_h(txts, lf):
            h = pad_y * 2
            for i, t in enumerate(txts):
                h = max(h, len(lf(i, t)) * leading)
            return h

        head_h = row_h(headers, lambda i, t: header_lines(t, i)) + 2
        heights = [row_h(r, lambda i, t: cell_lines(t, i)) for r in rows]

        # full table height for page break decision
        total_h = head_h + sum(heights) + 1
        if self.y + min(total_h, 90) > self.bottom:
            self.page()
        # draw header
        self.b_rect(self.x, self.y, self.w, head_h, fill=header_bg)
        for i, htxt in enumerate(headers):
            lns = header_lines(htxt, i)
            cy = self.y + pad_y + 1
            for ln in lns:
                self.text(xs[i] + pad_x, self.baseline(cy, hs, leading), ln, hs, "SemiBold",
                          header_fg, align=align[i])
                cy += leading
        self.y += head_h
        for r, rh in zip(rows, heights):
            if self.y + rh > self.bottom:
                self.page()
                self.b_rect(self.x, self.y, self.w, head_h, fill=header_bg)
                for i, htxt in enumerate(headers):
                    lns = header_lines(htxt, i)
                    cy = self.y + pad_y + 1
                    for ln in lns:
                        self.text(xs[i] + pad_x, self.baseline(cy, hs, leading), ln, hs,
                                  "SemiBold", header_fg, align=align[i])
                        cy += leading
                self.y += head_h
            if zebra:
                self.b_rect(self.x, self.y, self.w, rh, fill=zebra if zebra else None)
            for i, t in enumerate(r):
                lns = cell_lines(t, i)
                cy = self.y + pad_y
                for ln in lns:
                    self.text(xs[i] + pad_x, self.baseline(cy, size, leading), ln, size,
                              "SemiBold" if (first_col_bold and i == 0) else "Regular",
                              INK, align=align[i])
                    cy += leading
            self.doc.line(self.x, self.y + rh, self.x + self.w, self.y + rh, grid, 0.45)
            self.y += rh
        # vertical lines
        yy0 = self.y - sum(heights) - head_h
        for xv in xs[1:]:
            self.doc.line(xv, yy0, xv, self.y, grid, 0.45)
        self.doc.line(self.x, yy0, self.x + self.w, yy0, grid, 0.6)
        self.doc.line(self.x, yy0, self.x, self.y, grid, 0.6)
        self.doc.line(self.x + self.w, yy0, self.x + self.w, self.y, grid, 0.6)
        self.y += space_after

    # ---------------------------------------------------------------- MCQ
    def mcq(self, n, q, options, answer, expl, size=8.9, leading=12.9):
        x = self.x
        w = self.w
        qlines = wrap(q, size, w - 26, "SemiBold")
        olines = []
        for op in options:
            olines.append(wrap(op, size - 0.2, w - 42, "Regular"))
        eh = len(wrap("उत्तर: " + expl, size - 0.4, w - 34, "Regular"))
        h = len(qlines) * leading + 2
        for l in olines:
            h += len(l) * leading
        h += eh * (leading - 0.8) + 12
        if self.y + h > self.bottom:
            self.page()
        # number badge
        self.b_rect(x, self.y, 19, 13.5, fill=NAVY, radius=2.5)
        self.text(x + 9.5, self.baseline(self.y + 0.6, 7.8, 13.5), str(n), 7.8, "Bold", "#FFFFFF",
                  fk="la", align="center")
        cy = self.y + 0.4
        for ln in qlines:
            self.text(x + 25, self.baseline(cy, size, leading), ln, size, "SemiBold", INK)
            cy += leading
        cy += 1
        letters = ["(a)", "(b)", "(c)", "(d)"]
        ans_norm = (answer or "").strip()
        for i, l in enumerate(olines):
            is_ans = options[i].strip() == ans_norm
            for j, ln in enumerate(l):
                if j == 0:
                    self.text(x + 25, self.baseline(cy, size - 0.2, leading), letters[i],
                              size - 0.4, "SemiBold", "#1B6B3A" if is_ans else GREY, fk="la")
                self.text(x + 42, self.baseline(cy, size - 0.2, leading), ln, size - 0.2,
                          "Bold" if is_ans else "Regular", "#14532D" if is_ans else INK)
                cy += leading
        cy += 1.5
        ans_lines = wrap("उत्तर : " + answer + "  —  " + expl, size - 0.4, w - 34, "Regular")
        self.b_rect(x, cy, w, len(ans_lines) * (leading - 0.8) + 5, fill="#F1F8F3")
        self.b_rect(x, cy, 2.6, len(ans_lines) * (leading - 0.8) + 5, fill="#1B6B3A")
        ay = cy + 2
        for ln in ans_lines:
            self.text(x + 8, self.baseline(ay, size - 0.4, leading - 0.8), ln, size - 0.4, "Regular",
                      "#1B5E36")
            ay += leading - 0.8
        self.y = cy + len(ans_lines) * (leading - 0.8) + 5 + 6.5