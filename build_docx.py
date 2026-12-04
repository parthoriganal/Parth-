#!/usr/bin/env python3
"""Build a submission-ready DOCX of THE SILENCE BARGAIN from manuscript/*.md."""
import pathlib
import re

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn

ROOT = pathlib.Path(__file__).parent
MAN = ROOT / "manuscript"
OUT = ROOT / "manuscript" / "The-Silence-Bargain-MANUSCRIPT.docx"

FILES = [("prologue", "Prologue")]
FILES += [(f"chapter-{i:02d}", f"Chapter {i}") for i in range(1, 17)]
FILES += [("epilogue", "Epilogue")]


def add_runs(par, text):
    """Add text to a paragraph, honouring *italic* and **bold** markers."""
    tokens = re.split(r"(\*\*.+?\*\*|\*.+?\*)", text)
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            r = par.add_run(tok[2:-2]); r.bold = True
        elif tok.startswith("*") and tok.endswith("*"):
            r = par.add_run(tok[1:-1]); r.italic = True
        else:
            par.add_run(tok)


def parse(path):
    raw = path.read_text(encoding="utf-8")
    label = title = ""
    body = []
    for line in raw.split("\n"):
        s = line.strip()
        if s.startswith("## "):
            head = s[3:]
            if "—" in head:
                label, title = [p.strip() for p in head.split("—", 1)]
            else:
                label = head.strip()
        elif s.startswith("# "):
            continue
        else:
            body.append(line)
    paras = [b.strip() for b in re.split(r"\n\s*\n", "\n".join(body)) if b.strip()]
    return label, title, paras


def main():
    doc = Document()

    # Base style: classic manuscript submission — Times New Roman 12, double spaced
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(12)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    pf = st.paragraph_format
    pf.line_spacing = 2.0
    pf.space_after = Pt(0)
    pf.first_line_indent = Inches(0.5)

    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)

    # ---- Title page ----
    def centred(text, size=12, bold=False, italic=False, space_after=0, caps=False):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Inches(0)
        p.paragraph_format.space_after = Pt(space_after)
        r = p.add_run(text.upper() if caps else text)
        r.font.size = Pt(size)
        r.bold = bold
        r.italic = italic
        return p

    for _ in range(7):
        centred("", 12)
    centred("THE SILENCE BARGAIN", 24, bold=True, space_after=12)
    centred("A Novel of the Nine Bends", 13, italic=True, space_after=48)
    for _ in range(6):
        centred("", 12)
    centred("by", 12, space_after=6)
    centred("PARTH GOSARA", 14, space_after=60)
    for _ in range(6):
        centred("", 12)
    centred("Complete at 39,916 words", 12)
    centred("Fantasy / Dark Fantasy / Coming of Age", 12)

    # ---- Copyright ----
    doc.add_page_break()
    centred("Copyright © 2026 Parth Gosara", 11, space_after=18)
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Inches(0)
    p.paragraph_format.line_spacing = 1.5
    p.add_run(
        "All rights reserved. This is a work of fiction. Names, characters, places, and "
        "incidents are products of the author’s imagination or are used fictitiously. Any "
        "resemblance to actual persons, living or dead, or to actual events or locales, is "
        "entirely coincidental. No part of this publication may be reproduced, distributed, "
        "or transmitted in any form or by any means without the prior written permission of "
        "the author, except in the case of brief quotations embodied in critical reviews and "
        "certain other noncommercial uses permitted by copyright law."
    )

    # ---- Table of contents (manual, since headings are simpler) ----
    doc.add_page_break()
    centred("CONTENTS", 13, bold=True, space_after=18)
    _, _, _ = None, None, None
    for stem, fallback in FILES:
        label, title, _ = parse(MAN / f"{stem}.md")
        entry = f"{label.title()}: {title}" if label else title
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Inches(0)
        p.paragraph_format.line_spacing = 1.5
        p.add_run(entry).font.size = Pt(11)

    # ---- Body ----
    for stem, fallback in FILES:
        label, title, paras = parse(MAN / f"{stem}.md")
        doc.add_page_break()

        h = doc.add_paragraph()
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER
        h.paragraph_format.first_line_indent = Inches(0)
        h.paragraph_format.space_after = Pt(6)
        hr = h.add_run(label or fallback.upper())
        hr.font.size = Pt(12)
        hr.bold = True

        if title:
            h2 = doc.add_paragraph()
            h2.alignment = WD_ALIGN_PARAGRAPH.CENTER
            h2.paragraph_format.first_line_indent = Inches(0)
            h2.paragraph_format.space_after = Pt(24)
            h2.add_run(title).italic = True

        for para in paras:
            if para.replace(" ", "") == "***":
                sb = doc.add_paragraph()
                sb.alignment = WD_ALIGN_PARAGRAPH.CENTER
                sb.paragraph_format.first_line_indent = Inches(0)
                sb.paragraph_format.space_before = Pt(6)
                sb.paragraph_format.space_after = Pt(6)
                sb.add_run("* * *")
                continue

            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            add_runs(p, para)
            # dialogue paragraphs conventionally keep indent; first paras do too in
            # double-spaced manuscript format, so leave the global indent in place.

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(f"Wrote {OUT} ({OUT.stat().st_size/1024:.0f} KB)")


if __name__ == "__main__":
    main()
