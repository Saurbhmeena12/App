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
DIAG_COLORS = ["#1D4B87", "#12305B", "#C9A227", "#1B6B3A", "#B3261E", "#B45309",
               "#5B2E91", "#0E7490"]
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

    # ---------------------------------------------------------- diagram helpers
    def wedge(self, cx, cy, r, a0, a1, fill=None):
        fn = getattr(self.doc.b, "wedge", None)
        if fn:
            fn(cx, self.doc._y(cy), r, a0, a1, fill)

    def poly(self, pts, fill=None):
        fn = getattr(self.doc.b, "poly", None)
        if fn:
            fn([(px, self.doc._y(py)) for px, py in pts], fill)

    def _clip(self, s, size, weight, maxw):
        if measure(s, size, weight) <= maxw:
            return s
        while len(s) > 1 and measure(s + "…", size, weight) > maxw:
            s = s[:-1]
        return s + "…"

    # ---------------------------------------------------------- diagrams
    def diagram(self, kind, title, rows, width=None):
        """Render a vector infographic. Returns nothing; advances self.y."""
        x = self.x
        w = width or self.w
        fn = getattr(self, "_dg_" + kind, None)
        if fn is None:
            return
        h = fn(x, w, title, rows, dry=True)
        self.ensure(h + 4)
        self.y += 1
        fn(x, w, title, rows, dry=False)
        self.y += h + 8

    def _dg_head(self, x, w, title, y):
        if not title:
            return y
        self.b_rect(x, y, w, 14, fill=mix(NAVY, "#FFFFFF", 0.92), radius=2)
        self.b_rect(x, y, 3.5, 14, fill=GOLD)
        self.text(x + 8, self.baseline(y + 0.6, 8.6, 12.5), title, 8.6, "Bold", NAVY)
        return y + 17

    def _dg_bars(self, x, w, title, rows, dry=False):
        data = []
        for r in rows:
            parts = [p.strip() for p in r]
            if len(parts) < 2:
                continue
            try:
                v = float(parts[1].replace(",", ""))
            except ValueError:
                continue
            data.append((parts[0], v, parts[2] if len(parts) > 2 else ""))
        if not data:
            return 0
        lw = min(148, max(70, w * 0.30))
        rowh = 15.0
        h = (17 if title else 0) + len(data) * rowh + 2
        if dry:
            return h
        y = self._dg_head(x, w, title, self.y)
        x0 = x + lw + 6
        x1 = x + w - 46
        vmax = max(v for _, v, _ in data) or 1.0
        for i, (lab, val, col) in enumerate(data):
            c = col or DIAG_COLORS[i % len(DIAG_COLORS)]
            self.text(x, self.baseline(y + 1, 8.0, rowh), self._clip(lab, 8.0, "Regular", lw),
                      8.0, "Regular", INK)
            bw = max(2.0, (x1 - x0) * (val / vmax))
            self.b_rect(x0, y + 2.4, x1 - x0, 8.6, fill="#EFF2F7", radius=2)
            self.b_rect(x0, y + 2.4, bw, 8.6, fill=c, radius=2)
            self.text(x + w, self.baseline(y + 1, 7.9, rowh), ("%g" % val), 7.9, "Bold",
                      NAVY, fk="la", align="right")
            y += rowh
        return h

    def _dg_cols(self, x, w, title, rows, dry=False):
        data = []
        for r in rows:
            parts = [p.strip() for p in r]
            if len(parts) < 2:
                continue
            try:
                v = float(parts[1].replace(",", ""))
            except ValueError:
                continue
            data.append((parts[0], v, parts[2] if len(parts) > 2 else ""))
        if not data:
            return 0
        n = len(data)
        gap = 7
        cw = (w - (n - 1) * gap) / float(n)
        chart_h = 86.0
        lab_h = 26.0
        h = (17 if title else 0) + chart_h + 8 + lab_h
        if dry:
            return h
        y0 = self._dg_head(x, w, title, self.y)
        base = y0 + chart_h
        vmax = max(v for _, v, _ in data) or 1.0
        for i, (lab, val, col) in enumerate(data):
            c = col or DIAG_COLORS[i % len(DIAG_COLORS)]
            bx = x + i * (cw + gap)
            bh = max(2.0, chart_h * (val / vmax))
            self.b_rect(bx + cw * 0.18, base - bh, cw * 0.64, bh, fill=c, radius=2)
            self.text(bx + cw / 2.0, base - bh - 9.5, "%g" % val, 7.6, "Bold", NAVY,
                      fk="la", align="center")
            lines = wrap(lab, 7.3, cw - 2, "Regular")[:2]
            ly = base + 3
            for ln in lines:
                self.text(bx + cw / 2.0, self.baseline(ly, 7.3, 9.2), ln, 7.3, "Regular",
                          INK, align="center")
                ly += 9.2
        self.rule(x, base + 0.5, w, "#C9D2DF", 0.8)
        return h

    def _dg_donut(self, x, w, title, rows, dry=False):
        data = []
        for r in rows:
            parts = [p.strip() for p in r]
            if len(parts) < 2:
                continue
            try:
                v = float(parts[1].replace(",", ""))
            except ValueError:
                continue
            data.append((parts[0], v, parts[2] if len(parts) > 2 else ""))
        if not data:
            return 0
        R = 44.0
        total = sum(v for _, v, _ in data) or 1.0
        rowh = 13.0
        h = (17 if title else 0) + max(2 * R + 4, len(data) * rowh) + 2
        if dry:
            return h
        y = self._dg_head(x, w, title, self.y)
        cx = x + R + 4
        cy = y + R + 2
        a = 0.0
        for i, (lab, val, col) in enumerate(data):
            c = col or DIAG_COLORS[i % len(DIAG_COLORS)]
            sweep = 360.0 * val / total
            self.wedge(cx, cy, R, a, a + sweep, fill=c)
            a += sweep
        self.wedge(cx, cy, R * 0.60, 0, 360, fill="#FFFFFF")
        self.text(cx, cy - 1.5, "%g" % round(total, 2), 11.5, "Bold", NAVY, fk="la",
                  align="center")
        self.text(cx, cy + 10.5, "कुल", 7.2, "Regular", GREY, align="center")
        ly = y + 3
        lx = x + 2 * R + 22
        for i, (lab, val, col) in enumerate(data):
            c = col or DIAG_COLORS[i % len(DIAG_COLORS)]
            self.b_rect(lx, ly + 1.5, 7.5, 7.5, fill=c, radius=1.5)
            self.text(lx + 12, self.baseline(ly, 8.1, rowh),
                      self._clip(lab, 8.1, "Regular", w - (lx - x) - 74), 8.1, "Regular", INK)
            self.text(x + w, self.baseline(ly, 8.1, rowh),
                      "%g  (%.1f%%)" % (val, 100.0 * val / total), 8.1, "Bold", NAVY,
                      fk="la", align="right")
            ly += rowh
        return h

    def _dg_flow(self, x, w, title, rows, dry=False):
        steps = [r[0].strip() for r in rows if r and r[0].strip()]
        if not steps:
            return 0
        per = 3 if len(steps) > 4 else len(steps)
        per = max(1, min(per, 4))
        nrows = (len(steps) + per - 1) // per
        gap = 13.0
        bw = (w - (per - 1) * gap) / per
        boxh = 26.0
        rowh = boxh + 12
        h = (17 if title else 0) + nrows * rowh + 2
        if dry:
            return h
        y = self._dg_head(x, w, title, self.y)
        for i, s in enumerate(steps):
            r, cidx = divmod(i, per)
            bx = x + cidx * (bw + gap)
            by = y + r * rowh
            self.b_rect(bx, by, bw, boxh, fill="#EAF1FB", stroke="#B9CBE4", lw=0.6, radius=3)
            lines = wrap(s, 7.7, bw - 8, "Regular")[:2]
            ty = by + (boxh - len(lines) * 9.2) / 2.0 + 1
            for ln in lines:
                self.text(bx + bw / 2.0, self.baseline(ty, 7.7, 9.2), ln, 7.7, "Bold", NAVY,
                          align="center")
                ty += 9.2
            if cidx < per - 1 and i < len(steps) - 1:
                ax = bx + bw + 2
                ay = by + boxh / 2.0
                self.poly([(ax, ay - 3.4), (ax + 6.5, ay), (ax, ay + 3.4)], fill=GOLD)
        return h

    def _dg_mind(self, x, w, title, rows, dry=False):
        branches = []
        for r in rows:
            parts = [p.strip() for p in r]
            if len(parts) < 2:
                continue
            branches.append((parts[0], [t.strip() for t in parts[1].split(",") if t.strip()]))
        if not branches:
            return 0
        cw = (w - 12) / 2.0
        heights = []
        for name, items in branches:
            lines = wrap("• " + items[0], 7.6, cw - 12, "Regular") if items else [""]
            n = 0
            for it in items:
                n += len(wrap("• " + it, 7.6, cw - 12, "Regular"))
            heights.append(16 + n * 9.6 + 5)
        nrows = (len(branches) + 1) // 2
        rows_h = []
        for i in range(nrows):
            a = heights[2 * i] if 2 * i < len(heights) else 0
            b = heights[2 * i + 1] if 2 * i + 1 < len(heights) else 0
            rows_h.append(max(a, b))
        h = (17 if title else 0) + sum(rows_h) + 6 * max(0, nrows - 1) + 2
        if dry:
            return h
        y = self._dg_head(x, w, title, self.y)
        for i, (name, items) in enumerate(branches):
            r, cidx = divmod(i, 2)
            bx = x + cidx * (cw + 12)
            by = y + sum(rows_h[:r]) + 6 * r
            bh = heights[i]
            self.b_rect(bx, by, cw, bh, fill="#F7F9FC", stroke="#D3DCE8", lw=0.6, radius=3)
            self.b_rect(bx, by, cw, 14, fill=NAVY if cidx == 0 else "#1B6B3A", radius=3)
            self.text(bx + 7, self.baseline(by + 0.6, 8.2, 12.5), name, 8.2, "Bold", "#FFFFFF")
            ty = by + 17
            for it in items:
                for ln in wrap("• " + it, 7.6, cw - 12, "Regular"):
                    self.text(bx + 7, self.baseline(ty, 7.6, 9.6), ln, 7.6, "Regular", INK)
                    ty += 9.6
        return h

    def _dg_timeline(self, x, w, title, rows, dry=False):
        items = []
        for r in rows:
            parts = [p.strip() for p in r]
            if len(parts) >= 2:
                items.append((parts[0], parts[1]))
        if not items:
            return 0
        n = len(items)
        seg = w / float(n)
        axis_off = 44.0
        h = (17 if title else 0) + axis_off + 40
        if dry:
            return h
        y0 = self._dg_head(x, w, title, self.y)
        axis = y0 + axis_off
        self.rule(x + 6, axis, w - 12, "#C9D2DF", 1.4)
        for i, (date, text) in enumerate(items):
            cx = x + 6 + (w - 12) * (i + 0.5) / n
            up = (i % 2 == 0)
            self.wedge(cx, axis, 4.4, 0, 360, fill=NAVY if up else GOLD)
            lines = wrap(text, 7.3, seg - 8, "Regular")[:3]
            if up:
                ty = axis - 13
                self.text(cx, ty, date, 7.8, "Bold", NAVY, fk="dv", align="center")
                ly = ty - 10.5
                for ln in lines:
                    self.text(cx, ly, ln, 7.3, "Regular", INK, align="center")
                    ly -= 8.8
            else:
                ty = axis + 15
                self.text(cx, ty, date, 7.8, "Bold", NAVY, fk="dv", align="center")
                ly = ty + 9.5
                for ln in lines:
                    self.text(cx, ly, ln, 7.3, "Regular", INK, align="center")
                    ly += 8.8
        return h

    def _dg_stats(self, x, w, title, rows, dry=False):
        data = []
        for r in rows:
            parts = [p.strip() for p in r]
            if len(parts) >= 2:
                data.append((parts[0], parts[1], parts[2] if len(parts) > 2 else ""))
        if not data:
            return 0
        cols = 3 if len(data) <= 3 else 4
        nrows = (len(data) + cols - 1) // cols
        gap = 8
        cw = (w - (cols - 1) * gap) / cols
        ch = 42.0
        h = (17 if title else 0) + nrows * ch + (nrows - 1) * gap
        if dry:
            return h
        y = self._dg_head(x, w, title, self.y)
        for i, (val, lab, col) in enumerate(data):
            r, cidx = divmod(i, cols)
            bx = x + cidx * (cw + gap)
            by = y + r * (ch + gap)
            c = col or DIAG_COLORS[i % len(DIAG_COLORS)]
            self.b_rect(bx, by, cw, ch, fill="#F5F8FC", stroke=mix(c, "#FFFFFF", 0.6),
                        lw=0.7, radius=3)
            self.b_rect(bx, by, 3.5, ch, fill=c)
            self.text(bx + 10, by + 15, self._clip(val, 13.5, "Bold", cw - 18), 13.5, "Bold",
                      c, fk="la")
            for j, ln in enumerate(wrap(lab, 7.5, cw - 18, "Regular")[:2]):
                self.text(bx + 10, by + 26 + j * 9.2, ln, 7.5, "Regular", GREY)
        return h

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