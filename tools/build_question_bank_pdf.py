#!/usr/bin/env python3
"""Build the question bank PDF (site/question-bank/question-bank.pdf) from site/question-bank/question-bank.json.

The PDF was first made by hand with reportlab and committed with no generator. This rebuilds the same document from the dataset, in
the same order and with the same layout, in the site's colours: every group with its scope, then every item with its id and topic,
its stem and wording where the wording is rendered, its scale, source, copyright status, verification state and benchmark. The
wording of an item whose wording is held at source (render false, or no wording in the data) is never printed; its held reason is.

  python tools/build_question_bank_pdf.py              write the PDF (byte-for-byte the same on a second run)
  python tools/build_question_bank_pdf.py --check      build it in memory and compare its extracted text with the committed PDF;
                                                       also fail if any held wording appears, or any item is missing or out of order
  python tools/build_question_bank_pdf.py --text FILE  print the extracted text of any PDF this tool or the old hand build wrote

The text extractor is a small standard-library reader for the plain reportlab output (ASCII85 and Flate streams, text shown with
Tj); it is not a general PDF reader.
"""
import base64
import html
import io
import json
import os
import re
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "site", "question-bank", "question-bank.json")
OUT = os.path.join(ROOT, "site", "question-bank", "question-bank.pdf")

INK, MUTED = "#3b1a4a", "#5c4568"      # aubergine for headings and text, muted aubergine for the small print
TITLE = "OWHS Workplace Wellbeing Question Bank"
HEADER = ("Version {version}, updated {updated}. Coverage informed by the What Works Centre for Wellbeing Workplace Wellbeing "
          "Question Bank (July 2020); arrangement our own; item wording taken from each primary source under the licence recorded "
          "per item. Guidance text CC BY 4.0; dataset structure Apache 2.0.")
COUNT = "{items_catalogued} items across {groups} topic groups; {items_verified_rendered} verified and rendered with wording."


def e(s):
    return html.escape(str(s), quote=True)


def sentence(s):
    """A field as the end of a sentence: one full stop, never two."""
    s = str(s).rstrip()
    return s if s.endswith((".", "?", "!")) else s + "."


def shown(item):
    return bool(item.get("render")) and bool(item.get("wording"))


def meta_line(item):
    src = item["source_survey"] + (f" ({item['source_ref']})" if item.get("source_ref") else "")
    parts = [f"Scale: {sentence(item['response_scale'])}", f"Source: {sentence(src)}",
             f"Copyright status: {sentence(item['copyright_status'])}", f"Verification: {sentence(item['verification'])}"]
    b = item.get("benchmark")
    if b:
        who = str(b.get("citation") or b.get("source") or "").split(",")[0].strip()
        parts.append(f"Benchmark: {b['value']} ({b['unit']}), {b['period']} ({who}).")
    return " ".join(parts)


def build(data):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
    ink, muted = colors.HexColor(INK), colors.HexColor(MUTED)
    kick = ParagraphStyle("kick", fontName="Times-Bold", fontSize=13, leading=18, textColor=ink, spaceAfter=4)
    h1 = ParagraphStyle("h1", fontName="Times-Bold", fontSize=18, leading=22, textColor=ink, spaceAfter=6)
    meta = ParagraphStyle("meta", fontName="Helvetica", fontSize=8, leading=10.5, textColor=muted, spaceBefore=6)
    count = ParagraphStyle("count", fontName="Helvetica", fontSize=9.5, leading=13, textColor=ink, spaceBefore=6)
    group = ParagraphStyle("group", fontName="Times-Bold", fontSize=13, leading=18, textColor=ink, spaceBefore=12, spaceAfter=6)
    item_s = ParagraphStyle("item", fontName="Helvetica", fontSize=9.5, leading=13, textColor=ink, spaceBefore=6)
    quote = ParagraphStyle("quote", fontName="Times-Italic", fontSize=11, leading=15, textColor=ink, leftIndent=8, spaceBefore=2)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=18 * mm,
                            title=TITLE, invariant=1)
    story = [Paragraph("Open Workplace Health Standard", kick), Paragraph("Workplace Wellbeing Question Bank", h1),
             Paragraph(e(HEADER.format(version=data["version"], updated=data["updated"])), meta), Spacer(1, 8),
             Paragraph(e(COUNT.format(**data["counts"])), count)]
    for g in data["groups"]:
        story += [Paragraph(e(g["name"]), group), Paragraph(e(g["scope"]), meta)]
        for it in (i for i in data["items"] if i["group"] == g["id"]):
            story.append(Paragraph(f"<font name='Helvetica-Bold'>{e(it['id'])}</font>&nbsp;&nbsp;&nbsp;{e(it['topic'])}", item_s))
            if shown(it):
                if it.get("stem"):
                    story.append(Paragraph(e(it["stem"]), meta))
                story.append(Paragraph(e(f'"{it["wording"]}"'), quote))
            else:
                story.append(Paragraph(e("Wording held at source; not reproduced: " + sentence(it.get("held_reason") or "")), meta))
            story += [Paragraph(e(meta_line(it)), meta), Spacer(1, 3)]
    doc.build(story)
    return buf.getvalue()


# ----- text extraction (standard library only) -----

def _streams(b):
    for m in re.finditer(rb"<<((?:(?!>>).)*?/Filter[^>]*?)>>\s*stream\r?\n(.*?)endstream", b, re.S):
        d, s = m.group(1), m.group(2)
        if b"ASCII85" in d:
            s = s.strip()
            if s.endswith(b"~>"):
                s = s[:-2]
            s = base64.a85decode(s)
        if b"Flate" in d:
            s = zlib.decompress(s)
        yield s


def _unescape(s):
    out, i = bytearray(), 0
    while i < len(s):
        c = s[i]
        if c == 0x5C and i + 1 < len(s):
            n = s[i + 1]
            if 0x30 <= n <= 0x37:
                j, v = i + 1, 0
                while j < len(s) and j < i + 4 and 0x30 <= s[j] <= 0x37:
                    v = v * 8 + s[j] - 0x30
                    j += 1
                out.append(v)
                i = j
                continue
            out.append({ord("n"): 10, ord("r"): 13, ord("t"): 9, ord("b"): 8, ord("f"): 12}.get(n, n))
            i += 2
            continue
        out.append(c)
        i += 1
    return out.decode("cp1252")


def paragraphs(pdf_bytes):
    """One string per text block (each reportlab paragraph is one BT ... ET block), lines joined with a space,
    no-break spaces read as spaces."""
    res = []
    for s in _streams(pdf_bytes):
        for bt in re.findall(rb"BT(.*?)ET", s, re.S):
            lines, cur = [], ""
            for m in re.finditer(rb"\(((?:\\.|[^\\)])*)\)\s*Tj|(T\*)", bt, re.S):
                if m.group(2):
                    lines.append(cur)
                    cur = ""
                else:
                    cur += _unescape(m.group(1))
            if cur:
                lines.append(cur)
            t = re.sub(r"\s+", " ", " ".join(x for x in lines if x).replace("\xa0", " ")).strip()
            if t:
                res.append(t)
    return res


def check():
    data = json.load(open(DATA, encoding="utf-8"))
    fresh = paragraphs(build(data))
    problems = []
    if not os.path.exists(OUT):
        problems.append("site/question-bank/question-bank.pdf is missing")
        committed = []
    else:
        committed = paragraphs(open(OUT, "rb").read())
        if committed != fresh:
            for i, (a, b) in enumerate(zip(committed, fresh)):
                if a != b:
                    problems.append(f"the committed PDF's text differs from fresh generation at paragraph {i + 1}: {a[:90]!r} against {b[:90]!r}")
                    break
            else:
                problems.append(f"the committed PDF has {len(committed)} paragraphs of text and fresh generation {len(fresh)}")
    text = "\n".join(fresh)
    for it in data["items"]:
        if not shown(it) and it.get("wording") and f'"{it["wording"]}"' in text:
            problems.append(f"the wording of {it['id']} is held at source but is printed")
    ids = [p.split(" ")[0] for p in fresh]
    want = [i["id"] for i in data["items"] if i["group"] in [g["id"] for g in data["groups"]]]
    order = [ids.index(i) if i in ids else -1 for i in want]
    if -1 in order:
        problems.append("items missing from the PDF: " + ", ".join(i for i, o in zip(want, order) if o < 0))
    elif order != sorted(order) or len(want) != len(data["items"]):
        problems.append("the PDF's items are not in the dataset's group order")
    if problems:
        print("PROBLEM " + "; ".join(problems) + "; run python tools/build_question_bank_pdf.py")
        return 1
    print(f"up to date: question-bank.pdf matches fresh generation in its text ({len(fresh)} paragraphs, {len(want)} items in order, "
          f"{sum(shown(i) for i in data['items'])} with wording, no held wording printed)")
    return 0


if __name__ == "__main__":
    if "--check" in sys.argv[1:]:
        sys.exit(check())
    if "--text" in sys.argv[1:]:
        for p in paragraphs(open(sys.argv[sys.argv.index("--text") + 1], "rb").read()):
            print(p)
        sys.exit(0)
    pdf = build(json.load(open(DATA, encoding="utf-8")))
    old = open(OUT, "rb").read() if os.path.exists(OUT) else None
    if old != pdf:
        open(OUT, "wb").write(pdf)
    print(f"site/question-bank/question-bank.pdf: {'unchanged' if old == pdf else 'written'}")
