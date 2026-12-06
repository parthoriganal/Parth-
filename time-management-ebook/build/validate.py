#!/usr/bin/env python3
"""Structural validation for the EPUB (no external tools required)."""
import os
import sys
import re
import posixpath
import zipfile
from lxml import etree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EPUB = os.path.join(ROOT, "Time-Management-Apna-Time-Sahi-Tarike-Se-Manage-Karna-Seekhein.epub")

XH = "{http://www.w3.org/1999/xhtml}"
OPF = "{http://www.idpf.org/2007/opf}"
DC = "{http://purl.org/dc/elements/1.1/}"
NCX = "{http://www.daisy.org/z3986/2005/ncx/}"

errors = []
warnings = []


def err(m):
    errors.append(m)


def warn(m):
    warnings.append(m)


z = zipfile.ZipFile(EPUB)
names = z.namelist()

# 1. mimetype
if "mimetype" not in names:
    err("no mimetype entry")
else:
    if names[0] != "mimetype":
        err("mimetype is not the first entry")
    info = z.getinfo("mimetype")
    if info.compress_type != zipfile.ZIP_STORED:
        err("mimetype is not stored (must be uncompressed)")
    if z.read("mimetype") != b"application/epub+zip":
        err("mimetype content wrong: %r" % z.read("mimetype"))

# 2. zip integrity
if z.testzip() is not None:
    err("zip integrity failure")

# 3. container
try:
    c = etree.fromstring(z.read("META-INF/container.xml"))
    rf = c.find(".//{urn:oasis:names:tc:opendocument:xmlns:container}rootfile")
    if rf is None:
        err("no rootfile in container.xml")
    else:
        opf_path = rf.get("full-path")
        if opf_path not in names:
            err("rootfile path missing: %s" % opf_path)
except Exception as e:
    err("container.xml parse: %s" % e)

# 4. OPF
opf = etree.fromstring(z.read("OEBPS/content.opf"))
uid = opf.get("unique-identifier")
ident = opf.find("{%s}metadata/{%s}identifier[@id='%s']" % (OPF[1:-1], DC[1:-1], uid))
# simpler
md = opf.find(OPF + "metadata")
if md is None:
    err("no metadata")
else:
    for req in ["title", "language", "identifier"]:
        el = md.find(DC + req)
        if el is None or not (el.text or "").strip():
            err("missing dc:%s" % req)
    if ident is None:
        # find by id
        for el in md.findall(DC + "identifier"):
            if el.get("id") == uid:
                ident = el
    if ident is None:
        err("unique-identifier not resolved")
    mod = md.find(OPF + "meta[@property='dcterms:modified']")
    if mod is None or not re.match(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", mod.text or ""):
        err("missing/invalid dcterms:modified")

manifest = {}
for it in opf.find(OPF + "manifest").findall(OPF + "item"):
    manifest[it.get("id")] = it
    href = it.get("href")
    p = posixpath.normpath(posixpath.join("OEBPS", href))
    if p not in names:
        err("manifest item missing on disk: %s (%s)" % (it.get("id"), p))
    mt = it.get("media-type")
    if mt == "application/xhtml+xml" and not p.endswith(".xhtml"):
        warn("xhtml item with odd href: %s" % href)

spine = opf.find(OPF + "spine")
if spine is None:
    err("no spine")
else:
    for ir in spine.findall(OPF + "itemref"):
        if ir.get("idref") not in manifest:
            err("spine idref not in manifest: %s" % ir.get("idref"))

# cover image
cov = manifest.get("cover-image")
if cov is None:
    err("no cover-image item")
else:
    if "cover-image" not in (cov.get("properties") or ""):
        warn("cover-image lacks properties")
    if cov.get("media-type") != "image/jpeg":
        warn("cover media-type %s" % cov.get("media-type"))

# nav
nav = manifest.get("nav")
if nav is None:
    warn("no nav item")
else:
    if "nav" not in (nav.get("properties") or ""):
        warn("nav item lacks properties")

# ncx
ncx = manifest.get("ncx")
if ncx is None:
    warn("no ncx item")

# 5. all xml parses + lang
for n in names:
    if n.endswith((".xhtml", ".opf", ".ncx", ".xml")):
        try:
            etree.fromstring(z.read(n))
        except Exception as e:
            err("XML parse %s: %s" % (n, e))

for n in names:
    if n.endswith(".xhtml"):
        raw = z.read(n)
        try:
            txt = raw.decode("utf-8")
        except UnicodeDecodeError:
            err("not utf-8: %s" % n)
            continue
        if "\ufffd" in txt:
            err("replacement char in %s" % n)
        m = re.search(r'xml:lang="([^"]+)"', txt)
        if not m:
            err("no xml:lang in %s" % n)
        elif m.group(1) != "hi":
            warn("lang %s in %s" % (m.group(1), n))
        if "<html" not in txt:
            err("no <html> in %s" % n)

# 6. internal links
for n in names:
    if n.startswith("OEBPS/") and n.endswith(".xhtml"):
        root = etree.fromstring(z.read(n))
        for el in root.iter(XH + "a"):
            href = el.get("href")
            if not href or href.startswith(("http:", "https:", "mailto:", "#")):
                continue
            tgt = posixpath.normpath(posixpath.join(posixpath.dirname(n), href.split("#")[0]))
            if tgt not in names:
                err("broken link %s -> %s" % (n, href))

# 7. duplicate ids in each doc
for n in names:
    if n.endswith(".xhtml"):
        root = etree.fromstring(z.read(n))
        ids = [e.get("id") for e in root.iter() if e.get("id")]
        dups = set([i for i in ids if ids.count(i) > 1])
        if dups:
            err("duplicate ids in %s: %s" % (n, dups))

# 8. required landmarks
navroot = etree.fromstring(z.read("OEBPS/nav.xhtml"))
EPUBN = "{http://www.idpf.org/2007/ops}"
lm = navroot.find(".//" + XH + "nav[@" + EPUBN + "type='landmarks']")
if lm is None:
    warn("no landmarks nav")
tocnav = navroot.find(".//" + XH + "nav[@" + EPUBN + "type='toc']")
if tocnav is None:
    err("no toc nav")
else:
    links = tocnav.findall(".//" + XH + "a")
    print("TOC entries:", len(links))

print()
print("ERRORS:", len(errors))
for e in errors:
    print("  ✗", e)
print("WARNINGS:", len(warnings))
for w in warnings:
    print("  !", w)
print()
print("entries:", len(names))
sys.exit(1 if errors else 0)
