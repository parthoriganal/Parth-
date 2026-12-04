#!/usr/bin/env python3
"""Build the Inkitt/EPUB edition of THE SILENCE BARGAIN from manuscript/*.md.

Regenerates OEBPS text from Markdown so that every manuscript edit is reflected,
preserving the original cover, CSS, OPF metadata and navigation.
"""
import html
import re
import zipfile
import pathlib
import datetime

ROOT = pathlib.Path(__file__).parent
MAN = ROOT / "manuscript"
SRC = ROOT / "epub" / "The-Silence-Bargain-PUBLISH-READY.epub"
OUT = ROOT / "epub" / "The-Silence-Bargain-INKITT.epub"

CHAPTERS = [("prologue", "PROLOGUE", "Prologue")]
for i in range(1, 17):
    CHAPTERS.append((f"chapter-{i:02d}", f"CHAPTER {i}", f"Chapter {i}"))
CHAPTERS.append(("epilogue", "EPILOGUE", "Epilogue"))


def inline(text: str) -> str:
    """Escape HTML and convert *italic* / **bold** markdown to XHTML."""
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
    return text


def parse_md(path: pathlib.Path):
    """Return (label, title, [paragraphs]) from a manuscript file."""
    raw = path.read_text(encoding="utf-8")
    label = title = ""
    body_lines = []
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
            body_lines.append(line)

    paras = []
    for block in re.split(r"\n\s*\n", "\n".join(body_lines)):
        t = block.strip()
        if not t:
            continue
        if t in ("* * *", "* * * ", "***"):
            paras.append(("break", "* * *"))
        else:
            paras.append(("p", t))
    return label, title, paras


def chapter_xhtml(num_label, title, paras, prev_href, next_href):
    out = []
    out.append('<?xml version="1.0" encoding="utf-8"?>')
    out.append('<!DOCTYPE html>')
    out.append('<html xmlns="http://www.w3.org/1999/xhtml" '
               'xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">')
    out.append("<head>")
    out.append('<meta charset="utf-8"/>')
    out.append(f"<title>The Silence Bargain — {html.escape(num_label)}</title>")
    out.append('<link rel="stylesheet" type="text/css" href="../Styles/style.css"/>')
    out.append("</head>")
    out.append('<body epub:type="bodymatter">')
    out.append('<section epub:type="chapter" role="doc-chapter" class="chapter">')
    out.append(f'<h1 class="chapter-label">{html.escape(num_label)}</h1>')
    out.append(f'<h2 class="chapter-title">{inline(title)}</h2>')
    first = True
    for kind, text in paras:
        if kind == "break":
            out.append('<p class="scene-break" role="presentation">* * *</p>')
            first = True
            continue
        cls = ' class="first dropcap"' if first else ""
        out.append(f"<p{cls}>{inline(text)}</p>")
        first = False
    out.append("</section>")
    out.append("</body>")
    out.append("</html>")
    return "\n".join(out) + "\n"


def main():
    src = zipfile.ZipFile(SRC)
    files = {n: src.read(n) for n in src.namelist()}

    word_total = 0
    for stem, num_label, _friendly in CHAPTERS:
        label, title, paras = parse_md(MAN / f"{stem}.md")
        if label:
            num_label = label
        words = sum(len(t.split()) for k, t in paras if k == "p")
        word_total += words
        xhtml = chapter_xhtml(num_label, title, paras, "", "")
        files[f"OEBPS/Text/{stem}.xhtml"] = xhtml.encode("utf-8")
        print(f"  {stem:12} {num_label:14} {title[:40]:42} {words:5} words")

    # Refresh dcterms:modified
    opf = files["OEBPS/content.opf"].decode("utf-8")
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    opf = re.sub(r'(<meta property="dcterms:modified">)[^<]*(</meta>)',
                 rf"\g<1>{now}\g<2>", opf)
    files["OEBPS/content.opf"] = opf.encode("utf-8")

    # Write EPUB: mimetype first, stored uncompressed
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if OUT.exists():
        OUT.unlink()
    with zipfile.ZipFile(OUT, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), b"application/epub+zip",
                   compress_type=zipfile.ZIP_STORED)
        for name, data in files.items():
            if name == "mimetype":
                continue
            z.writestr(name, data, compress_type=zipfile.ZIP_DEFLATED)

    print(f"\nTotal body words: {word_total}")
    print(f"Wrote {OUT} ({OUT.stat().st_size/1024:.0f} KB)")


if __name__ == "__main__":
    main()
