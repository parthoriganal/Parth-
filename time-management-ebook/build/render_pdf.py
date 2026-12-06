#!/usr/bin/env python3
"""Render the ebook to a 6x9in PDF (page-count check + print-friendly edition)."""
import os
import re
import sys
from lxml import etree
from fpdf import FPDF
from fpdf.enums import XPos, YPos

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CH = os.path.join(ROOT, "chapters")
ASSETS = os.path.join(ROOT, "assets")
BUILD = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, BUILD)
import shaping_fix

shaping_fix._install()

PAGE_W, PAGE_H = 152.4, 228.6
LM = RM = 19.0
TM = 20.0
BM = 20.0
CW = PAGE_W - LM - RM

SERIF_R = "/tmp/NotoSerifDevanagari-Regular.ttf"
SERIF_B = "/tmp/NotoSerifDevanagari-Bold.ttf"
SANS_R = "/tmp/NotoSansDevanagari-Regular.ttf"
SANS_B = "/tmp/NotoSansDevanagari-Bold.ttf"

NS = {"x": "http://www.w3.org/1999/xhtml"}

SPINE = [
    ("chapter-00-intro.xhtml",     "आपके लिए", "यह किताब आपके लिए क्यों है"),
    ("chapter-01.xhtml",           "अध्याय 1",  "टाइम मैनेजमेंट का सच"),
    ("chapter-02.xhtml",           "अध्याय 2",  "प्रोक्रैस्टिनेशन — वो बीमारी जो सबको है"),
    ("chapter-03.xhtml",           "अध्याय 3",  "डिस्ट्रैक्शन और फोन — ध्यान का चोर"),
    ("chapter-04.xhtml",           "अध्याय 4",  "रोज़ की प्लानिंग — सुबह से पहले तय होता है दिन"),
    ("chapter-05.xhtml",           "अध्याय 5",  "प्राथमिकता — क्या पहले करें"),
    ("chapter-06.xhtml",           "अध्याय 6",  "फोकस — एक समय पर एक काम"),
    ("chapter-07.xhtml",           "अध्याय 7",  "कन्सिस्टेंसी — बड़े बदलाव की असली कुंजी"),
    ("chapter-08.xhtml",           "अध्याय 8",  "वर्क-लाइफ बैलेंस — थकान का इलाज"),
    ("chapter-09.xhtml",           "अध्याय 9",  "आम गलतियाँ और उनका सुधार"),
    ("chapter-10.xhtml",           "अध्याय 10", "21-दिन एक्शन प्लान"),
    ("chapter-11.xhtml",           "अध्याय 11", "निष्कर्ष — छोटा शुरू, बड़ा बदलाव"),
    ("chapter-12-quickref.xhtml",  "रेफरेंस",  "क्विक रेफरेंस — एक नज़र में सब कुछ"),
    ("chapter-13-worksheet.xhtml", "वर्कशीट",  "वर्कशीट और चेकलिस्ट"),
    ("chapter-14-about.xhtml",     "लेखक",     "लेखक के बारे में"),
]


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
        self.set_text_shaping(True)
        self.set_auto_page_break(True, margin=BM)
        self.set_margins(LM, TM, RM)
        self.add_font("serif", "", SERIF_R)
        self.add_font("serif", "B", SERIF_B)
        self.add_font("sans", "", SANS_R)
        self.add_font("sans", "B", SANS_B)
        self.cw = CW
        self.progress = []

    # ---------- helpers ----------
    def lh(self, size):
        return size * 0.3528 * 1.5  # pt->mm * line-height

    def rich(self, node, line_h, size, family="serif", style="", color=(28, 26, 23)):
        """Render a node's inline content (text + <strong>/<em>) with wrapping."""
        def walk(n, st):
            if n.text:
                self.set_font(family, st, size)
                self.set_text_color(*color)
                self.write(line_h, n.text)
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
                    self.write(line_h, c.tail)
        walk(node, style)
        self.ln(line_h)

    def plain_text(self, node):
        return "".join(node.itertext())

    def para_height(self, text, width, size, family="serif", style=""):
        self.set_font(family, style, size)
        lines = self.multi_cell(width, self.lh(size), text, split_only=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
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
        # use rich rendering for inline tags; fallback to multi_cell for justify
        has_inline = any(localname(c) in ("strong", "em", "b", "i") for c in node.iter())
        if has_inline:
            self.rich(node, lh, size)
        else:
            self.multi_cell(self.cw, lh, text, align=align, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(1.2)

    def render_heading(self, node, level):
        text = self.plain_text(node).strip()
        if level == 1:  # chapter label
            self.ln(4)
            self.set_font("sans", "", 9)
            self.set_text_color(*col("#8a6a3b"))
            self.multi_cell(0, 5, text.upper(), align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.ln(2)
        elif level == 2:  # chapter title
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
            self.set_x(LM + 4)
            bullet = f"{idx}." if ordered else "•"
            self.set_x(LM + 2)
            self.write(self.lh(11), bullet + " ")
            self.set_x(LM + 8)
            has_inline = any(localname(c) in ("strong", "em", "b", "i") for c in li.iter())
            if has_inline:
                self.rich(li, self.lh(11), 11)
            else:
                self.multi_cell(self.cw - 8, self.lh(11), text, align="J", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.ln(0.6)
            idx += 1
        self.ln(1.5)

    def render_box(self, node):
        # measure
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
        # background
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
            self.multi_cell(inner_w, self.lh(9), self.plain_text(title).upper(), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.set_xy(x0 + 4, self.get_y() + 1)
        for c in children:
            self.set_xy(x0 + 4, self.get_y())
            if localname(c) == "p":
                self.set_font("serif", "", 10.5)
                self.set_text_color(28, 26, 23)
                self.multi_cell(inner_w, self.lh(10.5), self.plain_text(c), align="J", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                self.ln(0.8)
            elif localname(c) in ("ul", "ol"):
                for li in c.findall("x:li", NS):
                    self.set_x(x0 + 4)
                    self.set_font("serif", "", 10.5)
                    self.set_text_color(28, 26, 23)
                    self.write(self.lh(10.5), "• ")
                    self.set_x(x0 + 8)
                    self.multi_cell(inner_w - 8, self.lh(10.5), self.plain_text(li), align="J", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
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
        self.multi_cell(self.cw - 5, self.lh(11), text, align="J", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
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
        self.multi_cell(self.cw - 8, self.lh(10.5), text, align="J", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_y(y0 + h + 3)

    def render_table(self, node):
        rows = node.findall("x:tr", NS)
        if not rows:
            return
        # column widths
        ncols = max(len(r.findall("x:th", NS)) + len(r.findall("x:td", NS)) for r in rows)
        colw = self.cw / ncols
        for r in rows:
            cells = r.findall("x:th", NS) + r.findall("x:td", NS)
            heights = []
            for c in cells:
                txt = self.plain_text(c).replace("\n", " ")
                hh = self.para_height(txt, colw - 3, 9.5) + 2
                heights.append(hh)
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
                self.multi_cell(colw - 3, self.lh(9.5), txt, align="L", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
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
                self.multi_cell(0, 6, self.plain_text(node), align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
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
                self.multi_cell(0, 5, self.plain_text(node), align="J", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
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
            self.multi_cell(0, 12, "टाइम मैनेजमेंट", align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.set_font("serif", "", 14)
            self.set_text_color(*col("#8a6a3b"))
            self.multi_cell(0, 8, "अपना टाइम सही तरीके से मैनेज करना सीखिए", align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.set_xy(0, 150)
            self.set_font("sans", "", 10)
            self.multi_cell(0, 6, "PARTH GOSARA", align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def title_page(self):
        self.add_page()
        self.set_xy(0, 70)
        self.set_font("sans", "", 9)
        self.set_text_color(*col("#8a6a3b"))
        self.multi_cell(0, 5, "एक व्यावहारिक गाइड", align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font("serif", "B", 26)
        self.set_text_color(*col("#2b2620"))
        self.multi_cell(0, 12, "टाइम मैनेजमेंट", align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font("serif", "", 14)
        self.set_text_color(*col("#5c5347"))
        self.multi_cell(0, 8, "अपना टाइम सही तरीके से मैनेज करना सीखिए", align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_draw_color(*col("#b08a4f"))
        self.set_line_width(0.3)
        self.line(PAGE_W / 2 - 25, self.get_y() + 4, PAGE_W / 2 + 25, self.get_y() + 4)
        self.set_xy(0, self.get_y() + 14)
        self.set_font("sans", "", 10)
        self.set_text_color(28, 26, 23)
        self.multi_cell(0, 6, "PARTH GOSARA", align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def copyright(self):
        self.add_page()
        self.set_xy(LM, 40)
        self.set_font("serif", "B", 12)
        self.multi_cell(0, 7, "टाइम मैनेजमेंट", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(4)
        self.set_font("serif", "", 9.5)
        self.set_text_color(*col("#3d3428"))
        for line in [
            "Copyright © 2026 Parth Gosara",
            "सर्वाधिकार सुरक्षित।",
            "",
            "इस पुस्तक का कोई भी हिस्सा लिखित अनुमति के बिना फोटोकॉपी, रिकॉर्डिंग, या किसी भी इलेक्ट्रॉनिक या मैकेनिकल माध्यम से प्रकाशित, रीप्रोड्यूस या वितरित नहीं किया जा सकता।",
            "",
            "यह पुस्तक सामान्य जानकारी और व्यक्तिगत अनुभव पर आधारित है। इसमें दी गई सलाह पेशेवर, चिकित्सा या कानूनी सलाह नहीं है। आपकी जिम्मेदारी है कि आप अपनी स्थिति के अनुसार इसे उपयोग करें।",
            "",
            "पहला संस्करण, 2026",
        ]:
            self.multi_cell(0, 5, line, align="J", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def toc(self):
        self.add_page()
        self.set_xy(LM, 30)
        self.set_font("sans", "", 10)
        self.set_text_color(*col("#2b2620"))
        self.multi_cell(0, 6, "अनुक्रमणिका", align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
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
    book.set_title("Time Management: Apna Time Sahi Tarike Se Manage Karna Seekhein")
    book.set_author("Parth Gosara")
    book.set_creator("Parth Gosara")
    book.cover()
    book.title_page()
    book.copyright()
    book.toc()
    print("front matter pages:", book.page_no())
    total = book.page_no()
    for fname, label, title in SPINE:
        sp, ep = book.render_chapter(fname)
        print(f"{fname}: pages {sp}-{ep} ({ep-sp+1} pages)")
    total = book.page_no()
    out = os.path.join(ROOT, "Time-Management-Apna-Time-Sahi-Tarike-Se-Manage-Karna-Seekhein.pdf")
    book.output(out)
    print("TOTAL PAGES:", total)
    print("WROTE", out, os.path.getsize(out))


if __name__ == "__main__":
    main()
