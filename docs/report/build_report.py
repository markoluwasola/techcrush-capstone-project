# -*- coding: utf-8 -*-
"""Build FormFlow-Explanation.docx and .pdf from FormFlow-Explanation.md.

One command:
    python docs\\report\\build_report.py

What it does, in order:
  1. draws the architecture diagram (assets/formflow-architecture.png)
  2. renders the markdown source into a Word document
  3. replaces every "SCREENSHOT NEEDED: file - caption" line with the real
     image from docs\\Screenshots\\ when that file exists, or with a visible
     box when it does not
  4. exports the .docx to .pdf through Word (skipped, not failed, if Word
     is not available)
  5. prints how many screenshots were placed and which are still missing

Nothing is ever generated to look like a screenshot. The diagram is a drawn
diagram and is labelled as one.
"""
import os
import re
import subprocess
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont
from PIL import Image as PILImage

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
SHOTS = os.path.join(REPO, "docs", "Screenshots")
ASSETS = os.path.join(HERE, "assets")
MD = os.path.join(HERE, "FormFlow-Explanation.md")
DOCX = os.path.join(HERE, "FormFlow-Explanation.docx")
PDF = os.path.join(HERE, "FormFlow-Explanation.pdf")
DIAGRAM = os.path.join(ASSETS, "formflow-architecture.png")

NAVY, ACCENT, INK, GREY, MUTED = "1F3A5F", "1F6FB2", "1C2430", "5B6775", "8A97A5"
LIGHT, BORDER, WARN = "F2F5F9", "C9D3DE", "FBF3E6"
FONT, MONO = "Arial", "Consolas"
CONTENT_W = Cm(16.4)

placed, missing = [], []

# --------------------------------------------------------------------- diagram
DIAGRAM_W, DIAGRAM_H = 1400, 1560


def _font(name, size):
    for base in ("C:\\Windows\\Fonts",):
        path = os.path.join(base, name)
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                pass
    return ImageFont.load_default()


def draw_diagram(path):
    """A drawn architecture diagram: three tiers, two networks, one port."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img = Image.new("RGB", (DIAGRAM_W, DIAGRAM_H), "white")
    d = ImageDraw.Draw(img)

    navy, accent, grey, ink = "#1F3A5F", "#1F6FB2", "#5B6775", "#1C2430"
    light, border = "#F2F5F9", "#C9D3DE"

    f_box = _font("segoeuib.ttf", 34)
    f_body = _font("segoeui.ttf", 25)
    f_small = _font("segoeui.ttf", 21)
    f_pill = _font("segoeuib.ttf", 20)
    f_note = _font("segoeui.ttf", 20)
    f_tag = _font("segoeui.ttf", 18)

    cx, bw = 620, 720
    x0, x1 = cx - bw // 2, cx + bw // 2

    def box(top, height, title, lines, net=None):
        d.rounded_rectangle([x0, top, x1, top + height], radius=16, fill="white",
                            outline=navy, width=3)
        d.text((cx, top + 16), title, font=f_box, fill=navy, anchor="ma")
        y = top + 62
        for line in lines:
            d.text((cx, y), line, font=f_body, fill="#3C4A5A", anchor="ma")
            y += 33
        if net:
            d.text((x1 + 16, top + 10), net, font=f_tag, fill=grey, anchor="la")

    def arrow(top, bottom, label, sub=None):
        mid = (top + bottom) // 2
        d.line([cx, top + 4, cx, bottom - 14], fill=accent, width=4)
        d.polygon([(cx - 11, bottom - 16), (cx + 11, bottom - 16), (cx, bottom)], fill=accent)
        d.text((cx + 22, mid - 30), label, font=f_pill, fill=accent, anchor="la")
        if sub:
            d.text((cx + 22, mid + 2), sub, font=f_note, fill=grey, anchor="la")

    def cylinder(top, label):
        w, h = 300, 96
        left = cx - w // 2
        d.ellipse([left, top, left + w, top + 26], fill="#EAF1F8", outline=accent, width=3)
        d.rectangle([left, top + 13, left + w, top + h - 13], fill="#EAF1F8", outline=accent, width=3)
        d.ellipse([left, top + h - 26, left + w, top + h], fill="#EAF1F8", outline=accent, width=3)
        d.text((cx, top + h // 2 - 12), label, font=f_pill, fill=navy, anchor="ma")

    d.rounded_rectangle([cx - 230, 50, cx + 230, 146], radius=14, fill=light,
                        outline=grey, width=3)
    d.text((cx, 70), "VISITOR", font=f_box, fill=navy, anchor="ma")
    d.text((cx, 108), "a browser on the internet", font=f_small, fill=grey, anchor="ma")

    arrow(146, 224, "port 80", "the only published port")
    box(224, 150, "FRONTEND  container",
        ["nginx, listening on port 80", "serves the page and proxies /api"], net="frontend_net")

    arrow(374, 458, "/api  \u2192  backend:5000", "private to the frontend")
    box(458, 150, "BACKEND  container",
        ["Flask + gunicorn on port 5000", "saves and reads the messages"],
        net="frontend_net + backend_net")

    arrow(608, 692, "5432", "internal network, no internet route")
    box(692, 150, "DATABASE  container",
        ["PostgreSQL 16 on port 5432", "the only data that must survive"],
        net="backend_net (internal)")

    cylinder(880, "volume: db_data")

    d.line([x0, 1010, x1, 1010], fill=border, width=2)
    notes = [
        "One published port in the whole system: 80, on the frontend.",
        "The backend publishes no port, so nothing outside the server can reach it.",
        "backend_net is internal: the database has no route to the internet.",
        "Images are pulled from Docker Hub by tag, for example sha-42f69c5.",
    ]
    y = 1034
    for note in notes:
        d.ellipse([x0 + 4, y + 9, x0 + 16, y + 21], fill=accent)
        d.text((x0 + 30, y), note, font=f_note, fill=ink, anchor="la")
        y += 40

    y += 30
    d.rounded_rectangle([x0, y, x1, y + 150], radius=14, fill="white",
                        outline=border, width=2)
    d.text((cx, y + 20), "Docker Hub  (public registry)", font=f_box, fill=navy, anchor="ma")
    d.text((cx, y + 72), "formflow-frontend:sha-42f69c5", font=f_body, fill=grey, anchor="ma")
    d.text((cx, y + 106), "formflow-backend:sha-42f69c5", font=f_body, fill=grey, anchor="ma")

    img.save(path, "PNG")
    return path


# ------------------------------------------------------------------- document
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2.3)
sec.top_margin = Cm(2.2)
sec.bottom_margin = Cm(1.9)
sec.header_distance = Cm(1.0)
sec.footer_distance = Cm(0.9)
sec.different_first_page_header_footer = True

normal = doc.styles["Normal"]
normal.font.name = FONT
normal.font.size = Pt(10.5)
normal.font.color.rgb = RGBColor.from_string(INK)
normal._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
normal.paragraph_format.space_after = Pt(7)
normal.paragraph_format.line_spacing = 1.28


def rgb(h):
    return RGBColor.from_string(h)


def shade(el_pr, fill=LIGHT):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    el_pr.append(shd)


def p_borders(pr, edges, color=BORDER, size=4, space="4", val="single"):
    bdr = OxmlElement("w:pBdr")
    for e in edges:
        el = OxmlElement("w:" + e)
        el.set(qn("w:val"), val)
        el.set(qn("w:sz"), str(size))
        el.set(qn("w:space"), space)
        el.set(qn("w:color"), color)
        bdr.append(el)
    pr.append(bdr)


def field(par, instr):
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), instr)
    t = OxmlElement("w:t")
    t.text = "1"
    run = OxmlElement("w:r")
    run.append(t)
    fld.append(run)
    par._p.append(fld)


def header_footer():
    for sname in ("Header", "Footer"):
        pr = doc.styles[sname].element.get_or_add_pPr()
        for tabs in pr.findall(qn("w:tabs")):
            pr.remove(tabs)

    hdr = sec.header.paragraphs[0]
    hdr.paragraph_format.tab_stops.add_tab_stop(CONTENT_W, WD_TAB_ALIGNMENT.RIGHT)
    hdr.paragraph_format.space_after = Pt(0)
    p_borders(hdr._p.get_or_add_pPr(), ["bottom"])
    r = hdr.add_run("FormFlow  \u00b7  the compulsory project  \u00b7  Mark Adebo"
                    "\tTechCrush Cloud & DevOps Bootcamp")
    r.font.size = Pt(7.5)
    r.font.color.rgb = rgb(MUTED)
    r.font.name = FONT

    ftr = sec.footer.paragraphs[0]
    ftr.paragraph_format.tab_stops.add_tab_stop(CONTENT_W, WD_TAB_ALIGNMENT.RIGHT)
    ftr.paragraph_format.space_before = Pt(0)
    p_borders(ftr._p.get_or_add_pPr(), ["top"])
    r = ftr.add_run("Dockerized three-tier application with a CI/CD pipeline\tPage ")
    r.font.size = Pt(7.5)
    r.font.color.rgb = rgb(MUTED)
    r.font.name = FONT
    field(ftr, " PAGE ")
    for run in ftr.runs:
        run.font.size = Pt(7.5)
        run.font.color.rgb = rgb(MUTED)


TOK = re.compile(r"\*\*(?P<b>.+?)\*\*|`(?P<c>[^`]+)`|\*(?P<i>[^*]+)\*")


def _run(par, text, size, color, bold, italic, code=False):
    r = par.add_run(text)
    r.bold = bold
    r.italic = italic
    r.font.name = MONO if code else FONT
    r.font.size = Pt(size - 1.1) if code else Pt(size)
    r.font.color.rgb = rgb("1F4E79" if code else color)
    if code:
        shade(r._element.get_or_add_rPr())


def add_inline(par, text, size=10.5, color=INK, bold=False, italic=False):
    pos = 0
    for m in TOK.finditer(text):
        if m.start() > pos:
            _run(par, text[pos:m.start()], size, color, bold, italic)
        if m.group("b") is not None:
            add_inline(par, m.group("b"), size, color, True, italic)
        elif m.group("c") is not None:
            _run(par, m.group("c"), size, color, bold, italic, code=True)
        else:
            add_inline(par, m.group("i"), size, color, bold, True)
        pos = m.end()
    if pos < len(text):
        _run(par, text[pos:], size, color, bold, italic)


def para(text="", size=10.5, color=INK, bold=False, space_after=7, align=None,
         before=0, keep=False):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_after = Pt(space_after)
    pf.space_before = Pt(before)
    pf.keep_with_next = keep
    if align is not None:
        p.alignment = align
    if text:
        add_inline(p, text, size=size, color=color, bold=bold)
    return p


def heading(text, level, first=False):
    if level == 1:
        p = para(text, size=18, color=NAVY, bold=True, space_after=10, before=0, keep=True)
        p_borders(p._p.get_or_add_pPr(), ["bottom"], color=ACCENT, size=8, space="6")
    elif level == 2:
        p = para(text, size=12.5, color=ACCENT, bold=True, space_after=4, before=14, keep=True)
    else:
        p = para(text, size=11, color=NAVY, bold=True, space_after=3, before=10, keep=True)
    return p


def code_block(lines):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(5)
    pf.space_after = Pt(9)
    pf.line_spacing = 1.0
    pf.left_indent = Cm(0.15)
    pf.right_indent = Cm(0.15)
    shade(p._p.get_or_add_pPr())
    p_borders(p._p.get_or_add_pPr(), ["top", "bottom", "left", "right"])
    for n, ln in enumerate(lines):
        r = p.add_run(ln if ln else " ")
        r.font.name = MONO
        r.font.size = Pt(8.4)
        r.font.color.rgb = rgb(INK)
        r._element.rPr.rFonts.set(qn("w:cs"), MONO)
        if n < len(lines) - 1:
            r.add_break()
    return p


def bullet(text, marker="\u2022", ordered=False, indent=0.55):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(indent)
    pf.first_line_indent = Cm(-0.45)
    pf.space_after = Pt(4)
    pf.line_spacing = 1.22
    add_inline(p, marker + "\u00a0\u00a0" + text)
    return p


def image_block(path, caption):
    with PILImage.open(path) as im:
        w, h = im.size
    max_w, max_h = 16.4 * 28.35, 18.0 * 28.35
    s = min(max_w / w, max_h / h)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Pt(w * s), height=Pt(h * s))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(10)
    add_inline(cap, caption, size=8.5, color=GREY, italic=True)


def placeholder_box(filename, what):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    cell = t.cell(0, 0)
    cell.width = CONTENT_W
    shade(cell._tc.get_or_add_tcPr(), WARN)
    trPr = t.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))
    bs = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), "dashed")
        el.set(qn("w:sz"), "8")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "C08A2E")
        bs.append(el)
    t._tbl.tblPr.append(bs)
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(5)
    p.paragraph_format.space_after = Pt(1)
    r = p.add_run("SCREENSHOT NEEDED  \u00b7  ")
    r.bold = True
    r.font.size = Pt(8.5)
    r.font.color.rgb = rgb("8A5A00")
    r.font.name = FONT
    r = p.add_run(filename)
    r.font.name = MONO
    r.font.size = Pt(8.5)
    r.bold = True
    r.font.color.rgb = rgb(INK)
    p3 = cell.add_paragraph()
    p3.paragraph_format.space_after = Pt(5)
    add_inline(p3, what, size=8.5, color=GREY)
    gap = doc.add_paragraph()
    gap.paragraph_format.space_after = Pt(2)
    gap.paragraph_format.space_before = Pt(0)


def table(rows):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    ncols = len(rows[0])
    fractions = {2: [0.34, 0.66],
                 3: [0.21, 0.24, 0.55],
                 4: [0.15, 0.31, 0.19, 0.35],
                 5: [0.14, 0.22, 0.18, 0.22, 0.24]}
    widths = [Cm(16.4 * f) for f in fractions.get(ncols, [1 / ncols] * ncols)]

    bs = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "right", "bottom", "insideH", "insideV"):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), BORDER)
        bs.append(el)
    t._tbl.tblPr.append(bs)
    for j, cell_text in enumerate(rows[0]):
        cell = t.cell(0, j)
        cell.width = widths[j]
        shade(cell._tc.get_or_add_tcPr(), NAVY)
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.space_before = Pt(3)
        add_inline(p, cell_text, size=8.8, color="FFFFFF", bold=True)
    for i, row in enumerate(rows[1:], 1):
        for j, cell_text in enumerate(row):
            cell = t.cell(i, j)
            cell.width = widths[j]
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.line_spacing = 1.1
            add_inline(p, cell_text, size=8.8)
    for i, row in enumerate(t.rows):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        if i == 0:
            trPr.append(OxmlElement("w:tblHeader"))
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


# ---------------------------------------------------------------------- cover
def cover():
    para("TECHCRUSH CLOUD & DEVOPS BOOTCAMP  \u00b7  GROUP 5  \u00b7  THE COMPULSORY PROJECT",
         size=8.5, color=ACCENT, bold=True, space_after=8, before=40)
    para("FormFlow", size=40, color=NAVY, bold=True, space_after=2)
    para("A three-tier application that can prove what version is running",
         size=15, color=GREY, space_after=14)
    rule = doc.add_paragraph()
    rule.paragraph_format.space_after = Pt(16)
    p_borders(rule._p.get_or_add_pPr(), ["bottom"], color=ACCENT, size=12)

    meta = [
        ("Name", "Mark Adebo"),
        ("Email", "markoluwasola@gmail.com"),
        ("Registration", "CLC/2026/TC-9/0209"),
        ("Project", "Dockerized three-tier application with full CI/CD"),
        ("Live", "http://13.62.42.190  (port 80 only)"),
        ("Repository", "github.com/markoluwasola/techcrush-capstone-project"),
        ("Date", "December 2026"),
    ]
    t = doc.add_table(rows=len(meta), cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.LEFT
    t.autofit = False
    bs = OxmlElement("w:tblBorders")
    for edge, val in (("top", "nil"), ("left", "nil"), ("right", "nil"),
                      ("insideV", "nil"), ("insideH", "single"), ("bottom", "single")):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), val)
        if val == "single":
            el.set(qn("w:sz"), "4")
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), BORDER)
        bs.append(el)
    t._tbl.tblPr.append(bs)
    for i, (k, v) in enumerate(meta):
        for j, txt in enumerate((k, v)):
            cell = t.cell(i, j)
            cell.width = Cm(3.0 if j == 0 else 11.0)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(5)
            p.paragraph_format.space_after = Pt(5)
            add_inline(p, txt, size=9.3, color=NAVY if j == 0 else INK, bold=(j == 0))
    doc.add_paragraph().paragraph_format.space_after = Pt(8)

    para("What is in this document", size=10.5, color=NAVY, bold=True, space_after=5,
         before=10)
    for item in [
        "What I built, and why, with the live address and the repository link.",
        "The architecture, as a diagram, and the reasoning behind each boundary.",
        "The Phase 0 worksheet: tier boundaries, tagging, and secrets.",
        "A glossary that defines every short word I use.",
        "The build log, stage by stage, including what went wrong.",
        "Ten files of code and configuration, with the lines that matter.",
        "The two incidents: the exposed token, and the pipeline that could not see its secrets.",
        "Known weaknesses, what I would change, and an evidence index.",
    ]:
        bullet(item, indent=0.6)
    doc.add_page_break()


def contents(headings):
    para("Contents", size=18, color=NAVY, bold=True, space_after=10, before=0, keep=True)
    for text, level in headings:
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.space_after = Pt(4 if level == 1 else 1)
        pf.space_before = Pt(5 if level == 1 else 0)
        pf.line_spacing = 1.0
        pf.keep_with_next = False
        pf.left_indent = Cm(0 if level == 1 else 0.6)
        add_inline(p, text, size=10.5 if level == 1 else 9.2,
                   color=NAVY if level == 1 else GREY, bold=(level == 1))
    doc.add_page_break()


# ---------------------------------------------------------------------- parse
def parse_blocks(path):
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")

    blocks, i = [], 0
    while i < len(lines):
        s = lines[i].strip()

        if not s:
            i += 1
            continue

        if s == "<<PAGEBREAK>>":
            blocks.append(("pb", None))
            i += 1
            continue

        if s.startswith("```"):
            i += 1
            buf = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i].rstrip())
                i += 1
            i += 1
            while buf and not buf[-1].strip():
                buf.pop()
            blocks.append(("code", buf))
            continue

        m = re.match(r"^SCREENSHOT NEEDED:\s+(\S+)\s+-\s+(.*)$", s)
        if m:
            blocks.append(("shot", (m.group(1), m.group(2).strip())))
            i += 1
            continue

        m = re.match(r"^DIAGRAM:\s+(\S+)\s+-\s+(.*)$", s)
        if m:
            blocks.append(("diagram", (m.group(1), m.group(2).strip())))
            i += 1
            continue

        m = re.match(r"^(#{2,4})\s+(.*)$", s)
        if m:
            blocks.append(("h%d" % (len(m.group(1)) - 1), m.group(2).strip()))
            i += 1
            continue

        if s.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            rows = [[c.strip() for c in s.strip("|").split("|")]]
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            width = max(len(r) for r in rows)
            rows = [r + [""] * (width - len(r)) for r in rows]
            blocks.append(("table", rows))
            continue

        if re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", s):
            i += 1
            continue

        if re.match(r"^[-*]\s+", s) or re.match(r"^\d+[.)]\s+", s):
            ordered = bool(re.match(r"^\d+[.)]\s+", s))
            marker = r"^\s*\d+[.)]\s+" if ordered else r"^\s*[-*]\s+"
            items = []
            while i < len(lines):
                cur = lines[i]
                if re.match(marker, cur):
                    items.append(re.sub(marker, "", cur).strip())
                    i += 1
                    continue
                if not cur.strip():
                    j = i + 1
                    while j < len(lines) and not lines[j].strip():
                        j += 1
                    if j < len(lines) and re.match(r"^\s{2,}\S", lines[j]) and items \
                            and not re.match(marker, lines[j]):
                        i = j
                        continue
                    break
                if re.match(r"^\s{2,}\S", cur) and items and not re.match(marker, cur):
                    items[-1] = items[-1] + " " + cur.strip()
                    i += 1
                    continue
                break
            blocks.append(("ol" if ordered else "ul", items))
            continue

        buf = []
        while i < len(lines):
            cur = lines[i]
            if not cur.strip():
                break
            if re.match(r"^(#{2,4}\s|[-*]\s|\d+[.)]\s|```|SCREENSHOT NEEDED:|DIAGRAM:|<<PAGEBREAK>>|\|)",
                        cur.strip()):
                break
            if re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", cur.strip()):
                break
            buf.append(cur.strip())
            i += 1
        if buf:
            blocks.append(("p", " ".join(buf)))

    # drop page breaks that sit immediately before a section heading (the
    # heading breaks the page itself, and Word would otherwise insert a blank)
    cleaned = []
    for n, b in enumerate(blocks):
        if b[0] == "pb":
            nxt = blocks[n + 1][0] if n + 1 < len(blocks) else None
            if nxt in ("h1", None, "pb"):
                continue
        cleaned.append(b)
    return cleaned


def render(blocks):
    headings = [(b[1], int(b[0][1])) for b in blocks if b[0] in ("h1", "h2")]
    contents(headings)
    seen_h1 = 0
    for kind, payload in blocks:
        if kind == "h1":
            seen_h1 += 1
            heading(payload, 1, first=(seen_h1 == 1))
        elif kind == "h2":
            heading(payload, 2)
        elif kind == "h3":
            heading(payload, 3)
        elif kind == "p":
            para(payload)
        elif kind == "ul":
            for item in payload:
                bullet(item)
            doc.add_paragraph().paragraph_format.space_after = Pt(1)
        elif kind == "ol":
            for n, item in enumerate(payload, 1):
                bullet(item, marker="%d." % n)
            doc.add_paragraph().paragraph_format.space_after = Pt(1)
        elif kind == "code":
            code_block(payload)
        elif kind == "table":
            table(payload)
        elif kind == "pb":
            doc.add_page_break()
        elif kind == "diagram":
            name, caption = payload
            image_block(DIAGRAM, caption)
            placed.append(name)
        elif kind == "shot":
            name, what = payload
            full = os.path.join(SHOTS, name)
            if os.path.exists(full):
                image_block(full, what)
                placed.append(name)
            else:
                placeholder_box(name, what)
                missing.append(name)


# ------------------------------------------------------------------------ pdf
def to_pdf():
    if not os.path.exists(DOCX):
        return False
    if os.path.exists(PDF):
        try:
            os.remove(PDF)
        except OSError:
            print("  ! the PDF is open in another program; close it to refresh")
            return False
    ps = (
        "$ErrorActionPreference='Stop';"
        "$w=New-Object -ComObject Word.Application;"
        "$w.Visible=$false;$w.DisplayAlerts=0;"
        "try{"
        f"$d=$w.Documents.Open('{DOCX}',$false,$true);"
        f"$d.ExportAsFixedFormat('{PDF}',17);"
        "$d.Close(0);'exported'"
        "}catch{ 'error: '+$_.Exception.Message; exit 1 }"
        "finally{ $w.Quit() }"
    )
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                             capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.SubprocessError) as exc:
        print("  ! could not run Word:", exc)
        return False
    if os.path.exists(PDF):
        return True
    print("  ! Word export failed:", (out.stdout or out.stderr).strip()[:300])
    return False


def main():
    if not os.path.exists(MD):
        sys.exit("source not found: %s" % MD)
    draw_diagram(DIAGRAM)
    print("diagram  ", os.path.relpath(DIAGRAM, REPO))

    header_footer()
    cover()
    render(parse_blocks(MD))

    doc.core_properties.title = "FormFlow: the compulsory project"
    doc.core_properties.author = "Mark Adebo"
    doc.core_properties.comments = "Built from FormFlow-Explanation.md"
    doc.save(DOCX)
    print("word     ", os.path.relpath(DOCX, REPO), "%.1f KB" % (os.path.getsize(DOCX) / 1024))

    if to_pdf():
        print("pdf      ", os.path.relpath(PDF, REPO), "%.1f KB" % (os.path.getsize(PDF) / 1024))
    else:
        print("pdf       not written (the .docx is complete; open it and export by hand)")

    total = len(placed) + len(missing)
    unique_missing = list(dict.fromkeys(missing))
    print("\nscreenshots: %d images placed, %d still needed" % (len(placed), len(unique_missing)))
    if unique_missing:
        for name in unique_missing:
            print("  -", name)


if __name__ == "__main__":
    main()
