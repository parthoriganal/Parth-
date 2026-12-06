#!/usr/bin/env python3
"""Repack the Hinglish EPUB from chapters-hinglish/ and styles/.

The Hinglish edition's content lives in chapters-hinglish/ and its stylesheet
in styles/ebook-hinglish.css.  This helper rebuilds the EPUB around those
sources while carrying over the fixed front matter (cover, title page,
copyright, nav, OPF, NCX) and the embedded symbol font from the previous
assembly, so the identifier and structure stay stable.

Usage: python tools/repack_hinglish_epub.py
"""
import os
import shutil
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "Time-Management-Apna-Time-Hinglish-Edition.epub")
TMP = SRC + ".tmp"
CH_DIR = os.path.join(ROOT, "chapters-hinglish")
CSS_SOURCE = os.path.join(ROOT, "styles", "ebook-hinglish.css")
CSS_ENTRY = "OEBPS/Styles/ebook.css"


def main():
    if not os.path.exists(SRC):
        sys.exit(f"missing {SRC} (run build/build_hinglish.py first)")
    css = open(CSS_SOURCE, "rb").read()
    chapters = sorted(f for f in os.listdir(CH_DIR) if f.endswith(".xhtml"))
    with zipfile.ZipFile(SRC) as zin, zipfile.ZipFile(TMP, "w") as zout:
        replaced = set()
        for info in zin.infolist():
            name = info.filename
            if name == CSS_ENTRY:
                data = css
            elif name.startswith("OEBPS/Text/") and name.endswith(".xhtml"):
                fn = os.path.basename(name)
                path = os.path.join(CH_DIR, fn)
                if os.path.exists(path):
                    data = open(path, "rb").read()
                    replaced.add(fn)
                else:
                    data = zin.read(name)  # front matter carried over
            else:
                data = zin.read(name)
            compress = zipfile.ZIP_STORED if name == "mimetype" else zipfile.ZIP_DEFLATED
            zout.writestr(info, data, compress_type=compress)
        missing = set(chapters) - replaced
        if missing:
            sys.exit(f"chapters not present in EPUB: {sorted(missing)}")
    shutil.move(TMP, SRC)
    print(f"repacked {SRC} ({os.path.getsize(SRC)} bytes), "
          f"{len(replaced)} chapters, css {len(css)} bytes")


if __name__ == "__main__":
    main()
