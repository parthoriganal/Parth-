#!/usr/bin/env python3
"""Build a publication-ready EPUB 3 from the chapter XHTML files."""
import os
import sys
import uuid
import zipfile
import shutil
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CH = os.path.join(ROOT, "chapters")
STY = os.path.join(ROOT, "styles")
BUILD = os.path.join(ROOT, "build")
OUT = os.path.join(ROOT, "Time-Management-Apna-Time-Sahi-Tarike-Se-Manage-Karna-Seekhein.epub")

TITLE = "Time Management: Apna Time Sahi Tarike Se Manage Karna Seekhein"
AUTHOR = "Parth Gosara"
LANG = "hi"
# Stable identifier: derived from the title so that rebuilding the book does
# not change its dc:identifier (readers and stores treat it as the book's ID).
UID = "urn:uuid:" + str(
    uuid.uuid5(uuid.NAMESPACE_URL, "https://example.com/books/time-management-apna-time")
)

# (file, id, title, label, subtitle)
SPINE = [
    ("chapter-00-intro.xhtml",        "intro",       "यह किताब आपके लिए क्यों है"),
    ("chapter-01.xhtml",              "chapter-01",  "अध्याय 1 — टाइम मैनेजमेंट का सच"),
    ("chapter-02.xhtml",              "chapter-02",  "अध्याय 2 — प्रोक्रैस्टिनेशन"),
    ("chapter-03.xhtml",              "chapter-03",  "अध्याय 3 — डिस्ट्रैक्शन और फोन"),
    ("chapter-04.xhtml",              "chapter-04",  "अध्याय 4 — रोज़ की प्लानिंग"),
    ("chapter-05.xhtml",              "chapter-05",  "अध्याय 5 — प्राथमिकता"),
    ("chapter-06.xhtml",              "chapter-06",  "अध्याय 6 — फोकस"),
    ("chapter-07.xhtml",              "chapter-07",  "अध्याय 7 — कन्सिस्टेंसी"),
    ("chapter-08.xhtml",              "chapter-08",  "अध्याय 8 — वर्क-लाइफ बैलेंस"),
    ("chapter-09.xhtml",              "chapter-09",  "अध्याय 9 — आम गलतियाँ"),
    ("chapter-10.xhtml",              "chapter-10",  "अध्याय 10 — 21-दिन एक्शन प्लान"),
    ("chapter-11.xhtml",              "chapter-11",  "अध्याय 11 — निष्कर्ष"),
    ("chapter-12-quickref.xhtml",     "quickref",    "क्विक रेफरेंस"),
    ("chapter-13-worksheet.xhtml",    "worksheet",   "वर्कशीट और चेकलिस्ट"),
    ("chapter-14-about.xhtml",        "about",       "लेखक के बारे में"),
]

def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def read_chapter(fname):
    with open(os.path.join(CH, fname), encoding="utf-8") as f:
        return f.read()


def cover_xhtml():
    return """<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="hi" lang="hi">
<head>
<meta charset="utf-8"/>
<title>कवर</title>
<link rel="stylesheet" type="text/css" href="../Styles/ebook.css"/>
</head>
<body epub:type="cover" class="cover-page">
<section epub:type="cover">
<img class="cover-image" src="../Images/cover.jpg" alt="Time Management: Apna Time Sahi Tarike Se Manage Karna Seekhein — Parth Gosara"/>
</section>
</body>
</html>
"""


def title_xhtml():
    return """<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="hi" lang="hi">
<head>
<meta charset="utf-8"/>
<title>शीर्षक पृष्ठ</title>
<link rel="stylesheet" type="text/css" href="../Styles/ebook.css"/>
</head>
<body epub:type="frontmatter">
<section epub:type="titlepage" class="front titlepage">
<p class="book-kicker">एक व्यावहारिक गाइड</p>
<h1 class="book-title">टाइम मैनेजमेंट</h1>
<p class="book-subtitle">अपना टाइम सही तरीके से मैनेज करना सीखिए</p>
<hr class="rule"/>
<p class="author-name">PARTH GOSARA</p>
</section>
</body>
</html>
"""


def copyright_xhtml():
    return """<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="hi" lang="hi">
<head>
<meta charset="utf-8"/>
<title>कॉपीराइट</title>
<link rel="stylesheet" type="text/css" href="../Styles/ebook.css"/>
</head>
<body epub:type="frontmatter">
<section epub:type="copyright" class="front copyright">
<p class="book-title">टाइम मैनेजमेंट</p>
<p>Copyright © 2026 Parth Gosara</p>
<p>सर्वाधिकार सुरक्षित।</p>
<p>इस पुस्तक का कोई भी हिस्सा लिखित अनुमति के बिना फोटोकॉपी, रिकॉर्डिंग, या किसी भी इलेक्ट्रॉनिक या मैकेनिकल माध्यम से प्रकाशित, रीप्रोड्यूस या वितरित नहीं किया जा सकता।</p>
<p>यह पुस्तक सामान्य जानकारी और व्यक्तिगत अनुभव पर आधारित है। इसमें दी गई सलाह पेशेवर, चिकित्सा या कानूनी सलाह नहीं है। आपकी जिम्मेदारी है कि आप अपनी स्थिति के अनुसार इसे उपयोग करें।</p>
<p>पहला संस्करण, 2026</p>
</section>
</body>
</html>
"""


def nav_xhtml(spine):
    items = []
    for i, (fname, fid, title) in enumerate(spine):
        label = "अध्याय"
        if fid == "intro":
            label = "आपके लिए"
        elif fid == "quickref":
            label = "रेफरेंस"
        elif fid == "worksheet":
            label = "वर्कशीट"
        elif fid == "about":
            label = "लेखक"
        items.append(
            '<li><a href="Text/%s"><span class="toc-label">%s</span> <span class="toc-title">%s</span></a></li>'
            % (fname, esc(label), esc(title))
        )
    ol = "<ol>" + "".join(items) + "</ol>"
    return """<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="hi" lang="hi">
<head>
<meta charset="utf-8"/>
<title>अनुक्रमणिका</title>
<link rel="stylesheet" type="text/css" href="Styles/ebook.css"/>
</head>
<body epub:type="frontmatter">
<nav epub:type="toc" id="toc" role="doc-toc" class="toc">
<h1 class="toc-heading">अनुक्रमणिका</h1>
%s
</nav>
<nav epub:type="landmarks" hidden="hidden"><ol>
<li><a epub:type="cover" href="Text/cover.xhtml">कवर</a></li>
<li><a epub:type="titlepage" href="Text/title.xhtml">शीर्षक पृष्ठ</a></li>
<li><a epub:type="toc" href="nav.xhtml">अनुक्रमणिका</a></li>
<li><a epub:type="bodymatter" href="Text/chapter-00-intro.xhtml">सामग्री की शुरुआत</a></li>
</ol></nav>
</body>
</html>
""" % ol


def ncx_xhtml(spine, uid):
    points = []
    for i, (fname, fid, title) in enumerate(spine, start=1):
        points.append(
            '<navPoint id="np%d" playOrder="%d"><navLabel><text>%s</text></navLabel><content src="Text/%s"/></navPoint>'
            % (i, i, esc(title), fname)
        )
    return """<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE ncx PUBLIC "-//NISO//DTD ncx 2005-1//EN" "http://www.daisy.org/z3986/2005/ncx-2005-1.dtd">
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1" xml:lang="hi">
<head>
<meta name="dtb:uid" content="%s"/>
<meta name="dtb:depth" content="1"/>
<meta name="dtb:totalPageCount" content="0"/>
<meta name="dtb:maxPageNumber" content="0"/>
</head>
<docTitle><text>%s</text></docTitle>
<navMap>%s</navMap>
</ncx>
""" % (uid, esc(TITLE), "".join(points))


def opf_xhtml(spine, uid, modified):
    manifest = []
    manifest.append('<item id="cover-image" href="Images/cover.jpg" media-type="image/jpeg" properties="cover-image"/>')
    manifest.append('<item id="css" href="Styles/ebook.css" media-type="text/css"/>')
    manifest.append('<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>')
    manifest.append('<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>')
    manifest.append('<item id="cover" href="Text/cover.xhtml" media-type="application/xhtml+xml"/>')
    manifest.append('<item id="title" href="Text/title.xhtml" media-type="application/xhtml+xml"/>')
    manifest.append('<item id="copyright" href="Text/copyright.xhtml" media-type="application/xhtml+xml"/>')
    for fname, fid, title in spine:
        manifest.append('<item id="%s" href="Text/%s" media-type="application/xhtml+xml"/>' % (fid, fname))
    spine_items = ['<itemref idref="cover"/>', '<itemref idref="title"/>', '<itemref idref="copyright"/>']
    for fname, fid, title in spine:
        spine_items.append('<itemref idref="%s"/>' % fid)
    return """<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="pub-id" xml:lang="hi">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="pub-id">%s</dc:identifier>
<dc:title>%s</dc:title>
<dc:creator>%s</dc:creator>
<dc:language>%s</dc:language>
<dc:rights>Copyright © 2026 Parth Gosara</dc:rights>
<dc:description>एक व्यावहारिक हिंदी गाइड — प्रोक्रैस्टिनेशन, डिस्ट्रैक्शन, फोन, दैनिक प्लानिंग, प्राथमिकता, फोकस, कन्सिस्टेंसी, वर्क-लाइफ बैलेंस और 21-दिन का एक्शन प्लान। अपना समय सही तरीके से मैनेज करना सीखिए।</dc:description>
<meta property="dcterms:modified">%s</meta>
</metadata>
<manifest>%s</manifest>
<spine toc="ncx">%s</spine>
</package>
""" % (uid, esc(TITLE), esc(AUTHOR), LANG, modified, "".join(manifest), "".join(spine_items))


def container_xml():
    return """<?xml version="1.0" encoding="utf-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles>
<rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
</rootfiles>
</container>
"""


def main():
    spine = SPINE
    tmp = os.path.join(BUILD, "pkg")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(os.path.join(tmp, "META-INF"))
    os.makedirs(os.path.join(tmp, "OEBPS", "Text"))
    os.makedirs(os.path.join(tmp, "OEBPS", "Styles"))
    os.makedirs(os.path.join(tmp, "OEBPS", "Images"))

    # mimetype
    with open(os.path.join(tmp, "mimetype"), "w", encoding="ascii", newline="\n") as f:
        f.write("application/epub+zip")

    with open(os.path.join(tmp, "META-INF", "container.xml"), "w", encoding="utf-8") as f:
        f.write(container_xml())

    with open(os.path.join(STY, "ebook.css"), encoding="utf-8") as f:
        css = f.read()
    with open(os.path.join(tmp, "OEBPS", "Styles", "ebook.css"), "w", encoding="utf-8") as f:
        f.write(css)

    # chapters
    for fname, fid, title in spine:
        with open(os.path.join(tmp, "OEBPS", "Text", fname), "w", encoding="utf-8") as f:
            f.write(read_chapter(fname))

    # front matter generated
    for fname, content in [
        ("cover.xhtml", cover_xhtml()),
        ("title.xhtml", title_xhtml()),
        ("copyright.xhtml", copyright_xhtml()),
    ]:
        with open(os.path.join(tmp, "OEBPS", "Text", fname), "w", encoding="utf-8") as f:
            f.write(content)

    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(os.path.join(tmp, "OEBPS", "content.opf"), "w", encoding="utf-8") as f:
        f.write(opf_xhtml(spine, UID, modified))
    with open(os.path.join(tmp, "OEBPS", "nav.xhtml"), "w", encoding="utf-8") as f:
        f.write(nav_xhtml(spine))
    with open(os.path.join(tmp, "OEBPS", "toc.ncx"), "w", encoding="utf-8") as f:
        f.write(ncx_xhtml(spine, UID))

    # cover image
    src = os.path.join(ROOT, "assets", "cover.jpg")
    shutil.copy(src, os.path.join(tmp, "OEBPS", "Images", "cover.jpg"))

    # zip
    if os.path.exists(OUT):
        os.remove(OUT)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        # mimetype first, uncompressed
        z.write(os.path.join(tmp, "mimetype"), "mimetype", compress_type=zipfile.ZIP_STORED)
        for dirpath, dirnames, filenames in os.walk(tmp):
            for fn in sorted(filenames):
                full = os.path.join(dirpath, fn)
                rel = os.path.relpath(full, tmp).replace(os.sep, "/")
                if rel == "mimetype":
                    continue
                z.write(full, rel)
    print("WROTE", OUT)
    print("SIZE", os.path.getsize(OUT))
    print("UID", UID)


if __name__ == "__main__":
    main()
