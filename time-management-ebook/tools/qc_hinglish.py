#!/usr/bin/env python3
"""Structural + content QC for the Hinglish edition (EPUB and PDF)."""
import os
import re
import sys
import zipfile
import posixpath
from lxml import etree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EPUB = os.path.join(ROOT, "Time-Management-Apna-Time-Hinglish-Edition.epub")
PDF = os.path.join(ROOT, "Time-Management-Apna-Time-Hinglish-Edition.pdf")

errors = []
warnings = []


def err(msg):
    errors.append(msg)


def warn(msg):
    warnings.append(msg)


# ------------------------------------------------------------------ EPUB
z = zipfile.ZipFile(EPUB)
names = z.namelist()

if names[0] != "mimetype":
    err("mimetype is not the first entry")
if z.read("mimetype").decode("ascii") != "application/epub+zip":
    err("mimetype content wrong")
if z.testzip() is not None:
    err("zip integrity failure")

for n in names:
    if n.endswith((".xhtml", ".opf", ".ncx", ".xml")):
        try:
            etree.fromstring(z.read(n))
        except Exception as e:
            err(f"XML parse: {n}: {e}")

opf = etree.fromstring(z.read("OEBPS/content.opf"))
DC = "{http://purl.org/dc/elements/1.1/}"
title = opf.findtext(f".//{DC}title")
lang = opf.findtext(f".//{DC}language")
ident = opf.findtext(f".//{DC}identifier")
print("title:", title)
print("language:", lang)
print("identifier:", ident)
if not title:
    err("no dc:title")
if lang != "hi-Latn":
    warn(f"language is {lang!r}, expected hi-Latn")
if not ident:
    err("no dc:identifier")

manifest = opf.find("{http://www.idpf.org/2007/opf}manifest")
spine = opf.find("{http://www.idpf.org/2007/opf}spine")
ids = set()
for it in manifest:
    iid = it.get("id")
    if iid in ids:
        err(f"duplicate manifest id {iid}")
    ids.add(iid)
    href = it.get("href")
    full = posixpath.normpath(posixpath.join("OEBPS", href))
    if full not in names:
        err(f"manifest file missing: {full}")
for ir in spine:
    if ir.get("idref") not in ids:
        err(f"spine idref missing: {ir.get('idref')}")

# nav
nav = z.read("OEBPS/nav.xhtml").decode("utf-8")
toc_links = re.findall(r'<li><a href="([^"]+)"', nav)
for h in toc_links:
    full = posixpath.normpath(posixpath.join("OEBPS", h))
    if full not in names:
        err(f"nav link broken: {h}")
print("nav toc links:", len(toc_links))
if 'epub:type="landmarks"' not in nav:
    err("no landmarks nav")

# every chapter: lang + no leftover Devanagari
dev = re.compile(r"[\u0900-\u097F]")
total_dev = 0
for n in names:
    if n.startswith("OEBPS/Text/") and n.endswith(".xhtml"):
        s = z.read(n).decode("utf-8")
        if 'xml:lang="hi-Latn"' not in s:
            warn(f"{n}: xml:lang not hi-Latn")
        d = dev.findall(s)
        if d:
            total_dev += len(d)
            warn(f"{n}: {len(d)} Devanagari chars remain")
print("leftover Devanagari chars:", total_dev)

# text extraction: word count
text = ""
for n in sorted(names):
    if n.startswith("OEBPS/Text/") and n.endswith(".xhtml"):
        root = etree.fromstring(z.read(n))
        text += " ".join(root.itertext())
words = re.findall(r"[A-Za-z\u0900-\u097F']+", text)
print("EPUB word count:", len(words))

# ------------------------------------------------------------------ PDF
import pymupdf
doc = pymupdf.open(PDF)
print("PDF pages:", doc.page_count)
print("PDF page size (pt):", doc[0].rect.width, "x", doc[0].rect.height)
pdf_text = "\n".join(p.get_text() for p in doc)
print("PDF chars:", len(pdf_text))
leftover = dev.findall(pdf_text)
print("PDF leftover Devanagari:", len(leftover))
odd = sorted(set(c for c in pdf_text if ord(c) > 127))
print("PDF non-ascii chars:", odd)
for probe in ["[OK]", "[X]", "[  ]", "✓", "✗", "☐", "→"]:
    print(f"  {probe!r}: {pdf_text.count(probe)}")
print("PDF metadata title:", doc.metadata.get("title"))
print("PDF metadata author:", doc.metadata.get("author"))

print()
print("ERRORS:", len(errors))
for e in errors:
    print("  -", e)
print("WARNINGS:", len(warnings))
for w in warnings:
    print("  -", w)
sys.exit(1 if errors else 0)
