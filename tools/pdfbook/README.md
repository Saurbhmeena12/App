# समसामयिकी 2026 — Hindi current-affairs book builder

Pure-Python PDF pipeline (ReportLab + HarfBuzz shaping + Noto Devanagari) that turns the
Hindi DSL files in `content/` into a single full-colour A4 exam book.

## Layout

| Path | What it is |
|------|------------|
| `tools/fonts/` | Noto Sans Devanagari (5 weights), Noto Sans (Latin/digits), DejaVu Sans (symbols) |
| `engine.py` | Font loading, HarfBuzz shaping, text measurement/wrapping, vector-glyph PDF + PIL backends |
| `layout.py` | Block-level layout: pages, headers/footers, headings, bullets, colour-coded boxes, tables, MCQ cards, TOC leaders |
| `build.py` | DSL parser + `Book` renderer: cover, about page, TOC (3 passes for page numbers), chapter openers, body blocks |
| `validate.py` | Structural lint (table row widths, MCQ option counts, answer ∈ options) |
| `content/*.txt` | 26 Hindi chapters (filename order) — budget, 12 months, 11 subject chapters, Rajasthan, revision capsule, MCQ bank |
| `research/notes_2026.md` | Verified 2026 dataset (sources, dates, figures) the chapters are written from |

## Build

```bash
python3 -m venv .venv
.venv/bin/pip install reportlab uharfbuzz fonttools brotli pillow pypdfium2 pypdf

.venv/bin/python tools/pdfbook/validate.py          # structural lint -> "problems 0"
.venv/bin/python tools/pdfbook/build.py             # -> build/current_affairs_2026.pdf
.venv/bin/python tools/pdfbook/build.py --png       # also writes PIL page previews to build/png/
```

## DSL tags

`@H1|num|title|sub|strap` chapter opener · `@H2|text` section heading · `@H3|` ·
`@P|paragraph` · `@B|bullet` · `@N|numbered` · `@BOX:red|title` … `@ENDBOX` ·
`@TABLE|hdr;hdr;hdr|w1,w2,w3` rows… `@ENDTABLE` · `@MCQ|q|o1;o2;o3;o4|answer|solution` ·
`@TL|`, `@KV|`, `@TWO|`, `@PAGE`.

**Diagrams** — vector infographics, one per block, rows are `|`-separated:

```
@DIAGRAM|bars|शीर्षक          # horizontal bar chart  label|value[|colour]
@DIAGRAM|cols|शीर्षक          # column chart          label|value[|colour]
@DIAGRAM|donut|शीर्षक         # donut + legend        label|value[|colour]
@DIAGRAM|flow|शीर्षक          # arrow chain           step (one per row)
@DIAGRAM|mind|शीर्षक          # 2-column mind map     branch|item, item, item
@DIAGRAM|timeline|शीर्षक      # alternating timeline  date|text
@DIAGRAM|stats|शीर्षक         # stat-card grid        value|label[|colour]
@ENDDIAGRAM
```

**`;` is the cell/option delimiter** — never type it inside a table cell or an MCQ option
(use commas or `•`). Inline marks: `<b>bold</b>`, `<s>…</s>` (symbol fallback), `<m>` (mono).

## Notes

- Devanagari is shaped with HarfBuzz and drawn as vector outlines, so the PDF renders
  identically on any device. An **invisible text layer** (`Tr 3`, Noto Sans Devanagari +
  DejaVu subset fonts with ToUnicode CMaps) is emitted alongside every run, so the book is
  fully **searchable and copyable** (~214k extractable characters).
- Glyph-path coordinates are rounded to 2 decimals (`PDFBOOK_PRECISION=1` gives ~37 MB
  instead of ~49 MB with a sub-pixel, imperceptible difference).
- Chapter and section TOC entries are clickable internal links (PDF destinations, 107 links).
- PDF metadata (title/author/subject/keywords) is set for both Hindi and English search.
- Colours: navy `#12305B`, gold `#C9A227`; box kinds red/blue/green/orange/purple;
  diagram palette `DIAG_COLORS` (8 accents) lives at the top of `layout.py`.
- Diagram blocks need `wedge`/`poly` backend primitives (ReportLab `wedge` + path, PIL
  `pieslice` + `polygon`); both are implemented, so `--png` previews work too.