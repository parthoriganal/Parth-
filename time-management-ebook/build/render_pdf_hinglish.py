#!/usr/bin/env python3
"""Render the Hinglish (Roman-script) edition to a 6x9in PDF.

Mirrors render_pdf.py, but uses the Latin Noto Serif/Sans fonts, disables
complex-text shaping, and substitutes the few symbols the Latin fonts lack
(✓ ✗ ☐ →) with readable ASCII so the text layer stays clean.
"""
import os
import re
from lxml import etree
from fpdf import FPDF
from fpdf.enums import XPos, YPos

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CH = os.path.join(ROOT, "chapters-hinglish")
ASSETS = os.path.join(ROOT, "assets")

PAGE_W, PAGE_H = 152.4, 228.6
LM = RM = 19.0
TM = 20.0
BM = 20.0
CW = PAGE_W - LM - RM

SERIF_R = "/tmp/NotoSerif-Regular.ttf"
SERIF_B = "/tmp/NotoSerif-Bold.ttf"
SERIF_I = "/tmp/NotoSerif-Italic.ttf"
SANS_R = "/tmp/NotoSans-Regular.ttf"
SANS_B = "/tmp/NotoSans-Bold.ttf"

NS = {"x": "http://www.w3.org/1999/xhtml"}

SPINE = [
    ("chapter-00-intro.xhtml",     "aapke liye",           "yah kitaab aapke liye kyon hai"),
    ("chapter-01.xhtml",           "adhyay 1",             "time management ka sach"),
    ("chapter-02.xhtml",           "adhyay 2",             "procrastination — vo bimari jo sabko hai"),
    ("chapter-03.xhtml",           "adhyay 3",             "distraction aur phone — dhyan ka chor"),
    ("chapter-04.xhtml",           "adhyay 4",             "roz ki planning — subah se pahle tay hota hai din"),
    ("chapter-05.xhtml",           "adhyay 5",             "prathmikta — kya pahle karen"),
    ("chapter-06.xhtml",           "adhyay 6",             "focus — ek samay par ek kaam"),
    ("chapter-07.xhtml",           "adhyay 7",             "consistency — bade badlaav ki asli kunci"),
    ("chapter-08.xhtml",           "adhyay 8",             "work-life balance — thakaan ka ilaaj"),
    ("chapter-09.xhtml",           "adhyay 9",             "aam galtiyan aur unka sudhaar"),
    ("chapter-10.xhtml",           "adhyay 10",            "21-din action plan"),
    ("chapter-11.xhtml",           "adhyay 11",            "nishkash — chhota shuru, bada badlaav"),
    ("chapter-12-quickref.xhtml",  "reference",            "quick reference — ek nazar me sab kuchh"),
    ("chapter-13-worksheet.xhtml", "worksheet",            "worksheet aur checklist"),
    ("chapter-14-about.xhtml",     "lekhak ke baare me",   "Parth Gosara"),
]

# Symbols the Latin fonts have no glyph for.
SYMBOLS = {
    "\u2713": "[OK]",   # ✓
    "\u2717": "[X]",    # ✗
    "\u2610": "[  ]",   # ☐
    "\u2192": "->",     # →
}


def text_with_symbols(text):
    for k, v in SYMBOLS.items():
        text = text.replace(k, v)
    return text


def col(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def localname(el):
    return etree.QName(el).localname


def classes(el):
    return (el.get("class") or "").split()


class Book(FPDF):
    def __init__(self):
        super().__init__(orientation="P", unit="mm", format=(PAGE_W, PAGE_H))
        self.set_text_shaping(False)
        self.set_auto_page_break(True, margin=BM)
        self.set_margins(LM, TM, RM)
        self.add_font("serif", "", SERIF_R)
        self.add_font("serif", "B", SERIF_B)
        self.add_font("serif", "I", SERIF_I)
        self.add_font("sans", "", SANS_R)
        self.add_font("sans", "B", SANS_B)
        self.cw = CW

    # ---------- helpers ----------
    def lh(self, size):
        return size * 0.3528 * 1.5

    def rich(self, node, line_h, size, family="serif", style="", color=(28, 26, 23)):
        def walk(n, st):
            if n.text:
                self.set_font(family, st, size)
                self.set_text_color(*color)
                self.write(line_h, text_with_symbols(n.text))
            for c in n:
                tag = localname(c)
                cst = st
                if tag in ("strong", "b"):
                    cst = "B"
                elif tag in ("em", "i"):
                    cst = "I" if st == "" else st
                walk(c, cst)
                if c.tail:
                    self.set_font(family, st, size)
                    self.set_text_color(*color)
                    self.write(line_h, text_with_symbols(c.tail))
        walk(node, style)
        self.ln(line_h)

    def plain_text(self, node):
        return text_with_symbols("".join(node.itertext()))

    def para_height(self, text, width, size, family="serif", style=""):
        self.set_font(family, style, size)
        lines = self.multi_cell(width, self.lh(size), text, split_only=True,
                                new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        return max(1, len(lines)) * self.lh(size)

    # ---------- blocks ----------
    def render_p(self, node, indent=True, lead=False, align="J"):
        text = self.plain_text(node)
        size = 11.5 if lead else 11.0
        lh = self.lh(size)
        if indent and "no-indent" not in classes(node) and "first" not in classes(node):
            self.set_x(LM + 5.0)
        self.set_font("serif", "", size)
        self.set_text_color(28, 26, 23)
        has_inline = any(localname(c) in ("strong", "em", "b", "i") for c in node.iter())
        if has_inline:
            self.rich(node, lh, size)
        else:
            self.multi_cell(self.cw, lh, text, align=align, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(1.2)

    def render_heading(self, node, level):
        text = self.plain_text(node).strip()
        if level == 1:
            self.ln(4)
            self.set_font("sans", "", 9)
            self.set_text_color(*col("#8a6a3b"))
            self.multi_cell(0, 5, text.upper(), align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.ln(2)
        elif level == 2:
            self.set_font("serif", "", 15)
            self.set_text_color(*col("#2b2620"))
            self.multi_cell(0, 7, text, align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.ln(2)
        elif level == 3:
            self.ln(2)
            self.set_font("serif", "B", 12)
            self.set_text_color(*col("#3d3428"))
            self.multi_cell(0, 6, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            y = self.get_y()
            self.set_draw_color(*col("#e3d8c4"))
            self.set_line_width(0.2)
            self.line(LM, y + 0.6, LM + self.cw, y + 0.6)
            self.ln(2.5)
        elif level == 4:
            self.set_font("serif", "B", 11)
            self.set_text_color(*col("#4a3f30"))
            self.multi_cell(0, 5.5, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.ln(1)

    def render_list(self, node, ordered=False):
        idx = 1
        for li in node.findall("x:li", NS):
            text = self.plain_text(li)
            self.set_font("serif", "", 11)
            self.set_text_color(28, 26, 23)
            bullet = f"{idx}." if ordered else "•"
            self.set_x(LM + 2)
            self.write(self.lh(11), bullet + " ")
            self.set_x(LM + 8)
            has_inline = any(localname(c) in ("strong", "em", "b", "i") for c in li.iter())
            if has_inline:
                self.rich(li, self.lh(11), 11)
            else:
                self.multi_cell(self.cw - 8, self.lh(11), text, align="J",
                                new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.ln(0.6)
            idx += 1
        self.ln(1.5)

    def render_box(self, node):
        inner_w = self.cw - 8
        title = node.find("x:p[@class='box-title']", NS)
        children = [c for c in node if localname(c) != "p" or "box-title" not in classes(c)]
        h = 4.0
        if title is not None:
            h += self.lh(9) + 1.5
        for c in children:
            if localname(c) == "p":
                h += self.para_height(self.plain_text(c), inner_w, 10.5) + 1.0
            elif localname(c) in ("ul", "ol"):
                for li in c.findall("x:li", NS):
                    h += self.para_height(self.plain_text(li), inner_w - 8, 10.5) + 0.6
        x0, y0 = LM, self.get_y()
        if y0 + h > PAGE_H - BM:
            self.add_page()
            y0 = self.get_y()
        bg = col("#faf5ea")
        accent = col("#b08a4f")
        if "tip" in classes(node):
            bg, accent = col("#f1f7f0"), col("#4f8a5b")
        elif "warn" in classes(node):
            bg, accent = col("#fbf1ee"), col("#b4553f")
        elif "exercise" in classes(node):
            bg, accent = col("#eff4f9"), col("#3f6f9e")
        self.set_fill_color(*bg)
        self.set_draw_color(*accent)
        self.set_line_width(0.3)
        self.rect(x0, y0, self.cw, h, style="DF")
        self.set_fill_color(*accent)
        self.rect(x0, y0, 1.4, h, style="F")
        self.set_xy(x0 + 4, y0 + 2.5)
        if title is not None:
            self.set_font("sans", "B", 9)
            self.set_text_color(*accent)
            self.multi_cell(inner_w, self.lh(9), self.plain_text(title).upper(),
                            new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.set_xy(x0 + 4, self.get_y() + 1)
        for c in children:
            self.set_xy(x0 + 4, self.get_y())
            if localname(c) == "p":
                self.set_font("serif", "", 10.5)
                self.set_text_color(28, 26, 23)
                self.multi_cell(inner_w, self.lh(10.5), self.plain_text(c), align="J",
                                new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                self.ln(0.8)
            elif localname(c) in ("ul", "ol"):
                for li in c.findall("x:li", NS):
                    self.set_x(x0 + 4)
                    self.set_font("serif", "", 10.5)
                    self.set_text_color(28, 26, 23)
                    self.write(self.lh(10.5), "• ")
                    self.set_x(x0 + 8)
                    self.multi_cell(inner_w - 8, self.lh(10.5), self.plain_text(li), align="J",
                                    new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_y(y0 + h + 2.2)

    def render_keyidea(self, node):
        text = self.plain_text(node)
        h = self.para_height(text, self.cw - 8, 11) + 3
        y0 = self.get_y()
        if y0 + h > PAGE_H - BM:
            self.add_page()
            y0 = self.get_y()
        self.set_fill_color(*col("#ffffff"))
        self.set_draw_color(*col("#b08a4f"))
        self.set_line_width(0.5)
        self.line(LM, y0, LM, y0 + h)
        self.set_xy(LM + 5, y0 + 1.5)
        self.set_font("serif", "", 11)
        self.set_text_color(*col("#3d3428"))
        self.multi_cell(self.cw - 5, self.lh(11), text, align="J",
                        new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_y(y0 + h + 2)

    def render_takeaway(self, node):
        text = self.plain_text(node)
        h = self.para_height(text, self.cw - 8, 10.5) + 5
        y0 = self.get_y()
        if y0 + h > PAGE_H - BM:
            self.add_page()
            y0 = self.get_y()
        self.set_fill_color(*col("#2b2620"))
        self.rect(LM, y0, self.cw, h, style="F")
        self.set_xy(LM + 4, y0 + 2.5)
        self.set_font("serif", "", 10.5)
        self.set_text_color(*col("#f6efe2"))
        self.multi_cell(self.cw - 8, self.lh(10.5), text, align="J",
                        new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_y(y0 + h + 3)

    def render_caption(self, node):
        text = self.plain_text(node).strip()
        if not text:
            return
        self.set_font("serif", "I", 9.5)
        self.set_text_color(*col("#5c5347"))
        self.multi_cell(0, 5, text, align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(1)

    def render_table(self, node):
        cap = node.find("x:caption", NS)
        if cap is not None:
            self.render_caption(cap)
        rows = node.findall("x:tr", NS)
        if not rows:
            return
        ncols = max(len(r.findall("x:th", NS)) + len(r.findall("x:td", NS)) for r in rows)
        colw = self.cw / ncols
        for r in rows:
            cells = r.findall("x:th", NS) + r.findall("x:td", NS)
            heights = []
            for c in cells:
                txt = self.plain_text(c).replace("\n", " ")
                heights.append(self.para_height(txt, colw - 3, 9.5) + 2)
            rh = max(heights)
            if self.get_y() + rh > PAGE_H - BM:
                self.add_page()
            x = LM
            y = self.get_y()
            for i, c in enumerate(cells):
                txt = self.plain_text(c).replace("\n", " ")
                is_head = localname(c) == "th"
                self.set_fill_color(*col("#f3ecdd" if is_head else "#ffffff"))
                self.set_draw_color(*col("#d8ccb5"))
                self.set_line_width(0.2)
                self.rect(x, y, colw, rh, style="DF")
                self.set_xy(x + 1.5, y + 1)
                self.set_font("serif", "B" if is_head else "", 9.5)
                self.set_text_color(28, 26, 23)
                self.multi_cell(colw - 3, self.lh(9.5), txt, align="L",
                                new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                x += colw
            self.set_y(y + rh)
        self.ln(2)

    def render_ws_line(self, node):
        y = self.get_y() + 6
        self.set_draw_color(*col("#a99b83"))
        self.set_line_width(0.2)
        self.line(LM, y, LM + self.cw, y)
        self.set_y(y + 2)

    def render_hr(self, node):
        self.ln(3)
        self.set_draw_color(*col("#d8ccb5"))
        self.set_line_width(0.2)
        self.line(PAGE_W / 2 - 20, self.get_y(), PAGE_W / 2 + 20, self.get_y())
        self.ln(3)

    # ---------- walker ----------
    def render_block(self, node):
        tag = localname(node)
        cls = classes(node)
        if "page-break" in cls:
            self.add_page()
        if tag == "h1":
            self.render_heading(node, 1)
        elif tag == "h2":
            self.render_heading(node, 2)
        elif tag == "h3":
            self.render_heading(node, 3)
        elif tag == "h4":
            self.render_heading(node, 4)
        elif tag == "p":
            if "chapter-subtitle" in cls:
                self.set_font("serif", "", 11)
                self.set_text_color(*col("#6b6257"))
                self.multi_cell(0, 6, self.plain_text(node), align="C",
                                new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                self.ln(2)
            elif "chapter-lead" in cls:
                self.render_p(node, indent=False, lead=True)
            elif "keyidea" in cls:
                self.render_keyidea(node)
            elif "takeaway" in cls:
                self.render_takeaway(node)
            elif "ws-line" in cls:
                self.render_ws_line(node)
            elif "note" in cls or "small" in cls:
                self.set_font("serif", "", 10)
                self.set_text_color(*col("#5c5347"))
                self.multi_cell(0, 5, self.plain_text(node), align="J",
                                new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            else:
                self.render_p(node)
        elif tag == "ul":
            self.render_list(node, ordered=False)
        elif tag == "ol":
            self.render_list(node, ordered=True)
        elif tag == "div":
            if "box" in cls:
                self.render_box(node)
            else:
                for c in node:
                    self.render_block(c)
        elif tag == "blockquote":
            self.render_keyidea(node)
        elif tag == "table":
            self.render_table(node)
        elif tag == "hr":
            self.render_hr(node)
        elif tag == "section":
            for c in node:
                self.render_block(c)
        else:
            for c in node:
                self.render_block(c)

    def render_chapter(self, fname):
        tree = etree.parse(os.path.join(CH, fname))
        body = tree.getroot().find("x:body", NS)
        self.add_page()
        start_page = self.page_no()
        for el in body:
            self.render_block(el)
        end_page = self.page_no()
        return start_page, end_page

    # ---------- front matter ----------
    def cover(self):
        self.add_page()
        img = os.path.join(ASSETS, "cover.jpg")
        if os.path.exists(img):
            self.image(img, x=0, y=0, w=PAGE_W, h=PAGE_H)
        else:
            self.set_fill_color(*col("#faf5ea"))
            self.rect(0, 0, PAGE_W, PAGE_H, style="F")
            self.set_xy(0, 80)
            self.set_font("serif", "B", 26)
            self.set_text_color(*col("#2b2620"))
            self.multi_cell(0, 12, "Time Management", align="C",
                            new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.set_xy(0, 150)
            self.set_font("sans", "", 10)
            self.multi_cell(0, 6, "PARTH GOSARA", align="C",
                            new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def title_page(self):
        self.add_page()
        self.set_xy(0, 70)
        self.set_font("sans", "", 9)
        self.set_text_color(*col("#8a6a3b"))
        self.multi_cell(0, 5, "ek practical guide", align="C",
                        new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font("serif", "B", 26)
        self.set_text_color(*col("#2b2620"))
        self.multi_cell(0, 12, "Time Management", align="C",
                        new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font("serif", "", 14)
        self.set_text_color(*col("#5c5347"))
        self.multi_cell(0, 8, "Apna Time Sahi Tarike Se Manage Karna Seekhein", align="C",
                        new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_draw_color(*col("#b08a4f"))
        self.set_line_width(0.3)
        self.line(PAGE_W / 2 - 25, self.get_y() + 4, PAGE_W / 2 + 25, self.get_y() + 4)
        self.set_xy(0, self.get_y() + 14)
        self.set_font("sans", "", 10)
        self.set_text_color(28, 26, 23)
        self.multi_cell(0, 6, "PARTH GOSARA", align="C",
                        new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def copyright(self):
        self.add_page()
        self.set_xy(LM, 40)
        self.set_font("serif", "B", 12)
        self.multi_cell(0, 7, "Time Management", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(4)
        self.set_font("serif", "", 9.5)
        self.set_text_color(*col("#3d3428"))
        for line in [
            "Copyright © 2026 Parth Gosara",
            "sarvadhikar surakshit.",
            "",
            "is pustak ka koi bhi hissa likhit anumati ke bina photo-copy, recording, "
            "ya kisi bhi electronic ya mechanical madhyam se prakashit, reproduce "
            "ya vitarit nahi kiya ja sakta.",
            "",
            "yah pustak saamanya jaankari aur vyaktigat anubhav par aadharit hai. "
            "ismein di gayi salah peshevar, chikitsa ya kaanooni salah nahi hai. "
            "aapki zimmedari hai ki aap apni sthiti ke anusaar ise upyog karein.",
            "",
            "pahla sanskaran, 2026",
        ]:
            self.multi_cell(0, 5, line, align="J", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def toc(self):
        self.add_page()
        self.set_xy(LM, 30)
        self.set_font("sans", "", 10)
        self.set_text_color(*col("#2b2620"))
        self.multi_cell(0, 6, "anukramanika", align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(6)
        for label, title in [(s[1], s[2]) for s in SPINE]:
            self.set_font("sans", "", 8)
            self.set_text_color(*col("#8a6a3b"))
            self.set_x(LM + 4)
            self.write(5, label.upper())
            self.set_font("serif", "", 11)
            self.set_text_color(28, 26, 23)
            self.set_x(LM + 22)
            self.multi_cell(self.cw - 22, 5.5, title, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.ln(1)


def main():
    book = Book()
    book.set_title("Time Management: Apna Time Sahi Tarike Se Manage Karna Seekhein (Hinglish Edition)")
    book.set_author("Parth Gosara")
    book.set_creator("Parth Gosara")
    book.cover()
    book.title_page()
    book.copyright()
    book.toc()
    print("front matter pages:", book.page_no())
    for fname, label, title in SPINE:
        sp, ep = book.render_chapter(fname)
        print(f"{fname}: pages {sp}-{ep} ({ep-sp+1} pages)")
    total = book.page_no()
    out = os.path.join(ROOT, "Time-Management-Apna-Time-Hinglish-Edition.pdf")
    book.output(out)
    print("TOTAL PAGES:", total)
    print("WROTE", out, os.path.getsize(out))


if __name__ == "__main__":
    main()
