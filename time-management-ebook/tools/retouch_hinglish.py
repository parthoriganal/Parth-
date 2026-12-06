#!/usr/bin/env python3
"""Normalise the Hinglish (Roman-script) chapters in place.

The first-pass transliteration in chapters-hinglish/ handled bare Devanagari
word tokens correctly, but a word that carried attached danda (for example
"काम।") bypassed the word list and kept its inherent final schwa, producing
spellings such as "kaama." and "minata." for "kaam." and "minat.".

This tool learns the intended Devanagari -> Hinglish mapping from the existing
chapter pair (the mapping is a function: every Devanagari word is rendered the
same way everywhere), then re-spells only the affected words inside the
existing Hinglish chapters.  Markup, punctuation and wording are untouched.

Usage:
    python tools/retouch_hinglish.py            # rewrite chapters-hinglish/
    python tools/retouch_hinglish.py --dry-run  # only report
"""
import os
import re
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(ROOT, "chapters")
OUT_DIR = os.path.join(ROOT, "chapters-hinglish")

DANDA = "\u0964"
DEV_WORD = re.compile(r"[\u0900-\u097F]+")
LAT_WORD = re.compile(r"[A-Za-z]+")

# Compounds the first pass split into two Latin words.  Keys are the exact
# Devanagari codepoints used in chapters/ (फ़ is फ U+092B + nukta U+093C).
COMPOUNDS = {
    "\u0917\u0932\u0924\u092b\u093c\u0939\u092e\u0940": "galt fahmi",          # गलतफ़हमी
    "\u0917\u0932\u0924\u092b\u093c\u0939\u092e\u093f\u092f\u093e\u0901": "galt fahmiyan",  # गलतफ़हमियाँ
    "\u0907\u0938\u0940\u0932\u093f\u090f": "isi liye",                      # इसीलिए
}

# Proper nouns and loan words whose common Hinglish spelling the first pass
# did not always pick.
OVERRIDES = {
    "\u0938\u0940\u092e\u093e": "seema",   # सीमा (name)
    "\u0906\u092f\u093e": "aaya",         # आया
}


def text_nodes(path):
    from lxml import etree

    tree = etree.parse(path)
    return [s for s in tree.getroot().itertext() if s and s.strip()]



def lat_tokens(text):
    return LAT_WORD.findall(text)


def cleanup_final_aa(dev, lat):
    """Apply the word-final आ -> a rule the generic first pass missed."""
    if dev.endswith("\u093e") and lat.endswith("aa"):
        return lat[:-2] + "a"
    return lat


def _is_dev(tok):
    return "\u0900" <= tok[0] <= "\u097f"


def align_node(src_text, tgt_text):
    """Align the source token stream with the target Latin words.

    Returns a list of (Devanagari word, Hinglish word) pairs.  English words in
    the source are preserved verbatim and are matched to themselves.
    """
    src = [t for t in re.findall(r"[\u0900-\u097F]+|[A-Za-z]+", src_text)
           if t.strip(DANDA)]
    tgt = lat_tokens(tgt_text)
    n, m = len(src), len(tgt)
    INF = float("inf")
    dp = [[INF] * (m + 1) for _ in range(n + 1)]
    bt = [[None] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 0.0
    for i in range(n + 1):
        for j in range(m + 1):
            c = dp[i][j]
            if c == INF:
                continue
            if i < n and j < m:
                if _is_dev(src[i]):
                    cost = 0.0
                else:
                    cost = 0.0 if src[i] == tgt[j] else 1.5
                if c + cost < dp[i + 1][j + 1]:
                    dp[i + 1][j + 1] = c + cost
                    bt[i + 1][j + 1] = ("pair", i, j)
            if i < n and j + 1 < m and _is_dev(src[i]) and src[i].rstrip(DANDA) in COMPOUNDS:
                if c + 0.1 < dp[i + 1][j + 2]:
                    dp[i + 1][j + 2] = c + 0.1
                    bt[i + 1][j + 2] = ("compound", i, j)
            if i < n:
                if c + 1.0 < dp[i + 1][j]:
                    dp[i + 1][j] = c + 1.0
                    bt[i + 1][j] = ("skip_src", i, j)
            if j < m:
                if c + 1.0 < dp[i][j + 1]:
                    dp[i][j + 1] = c + 1.0
                    bt[i][j + 1] = ("skip_tgt", i, j)
    pairs = []
    i, j = n, m
    while i > 0 or j > 0:
        op, pi, pj = bt[i][j]
        if op == "pair":
            if _is_dev(src[pi]):
                pairs.append((src[pi].rstrip(DANDA), tgt[pj]))
            i, j = pi, pj
        elif op == "compound":
            dev = src[pi].rstrip(DANDA)
            pairs.append((dev, " ".join(tgt[pj:pj + 2])))
            i, j = pi, pj
        elif op == "skip_src":
            i, j = pi, pj
        else:
            i, j = pi, pj
    return pairs[::-1]


def learn_dictionary():
    """Return {Devanagari word: intended Hinglish spelling}."""
    plain = defaultdict(Counter)   # word seen without attached danda
    marked = defaultdict(Counter)  # word seen only with attached danda
    for name in sorted(os.listdir(SRC_DIR)):
        if not name.endswith(".xhtml"):
            continue
        src = os.path.join(SRC_DIR, name)
        out = os.path.join(OUT_DIR, name)
        if not os.path.exists(out):
            continue
        for a, b in zip(text_nodes(src), text_nodes(out)):
            raw = DEV_WORD.findall(a)
            plain_seen = {t.rstrip(DANDA) for t in raw
                          if t.rstrip(DANDA) and DANDA not in t}
            for dev, lat in align_node(a, b):
                if dev in COMPOUNDS:
                    continue
                (plain if dev in plain_seen else marked)[dev][lat] += 1
    mapping = {}
    for w in set(plain) | set(marked):
        if w in plain:
            mapping[w] = plain[w].most_common(1)[0][0]
        else:
            mapping[w] = cleanup_final_aa(w, marked[w].most_common(1)[0][0])
    mapping.update(COMPOUNDS)
    mapping.update(OVERRIDES)
    return mapping


def render(text, mapping):
    """Transliterate one text node.  Devanagari words go through the mapping,
    danda becomes a full stop, everything else is preserved verbatim."""
    out = []
    buf = ""

    def flush():
        nonlocal buf
        if buf:
            out.append(mapping.get(buf, "\u00ab" + buf + "\u00bb"))
            buf = ""

    for ch in text:
        if "\u0900" <= ch <= "\u097f" and ch != DANDA:
            buf += ch
        elif ch == DANDA:
            flush()
            out.append(".")
        else:
            flush()
            out.append(ch)
    flush()
    return "".join(out)


def retouch_file(src_path, out_path, mapping):
    with open(src_path, encoding="utf-8") as fh:
        raw = fh.read()
    pattern = re.compile(r">([^<>]*[\u0900-\u097f][^<>]*)<")
    new = pattern.sub(lambda m: ">" + render(m.group(1), mapping) + "<", raw)
    new = new.replace('xml:lang="hi"', 'xml:lang="hi-Latn"')
    new = new.replace('lang="hi"', 'lang="hi-Latn"')
    return new


def main():
    dry = "--dry-run" in sys.argv
    mapping = learn_dictionary()
    print(f"dictionary: {len(mapping)} words")
    changed = 0
    for name in sorted(os.listdir(SRC_DIR)):
        if not name.endswith(".xhtml"):
            continue
        src = os.path.join(SRC_DIR, name)
        out = os.path.join(OUT_DIR, name)
        if not os.path.exists(out):
            continue
        old = open(out, encoding="utf-8").read()
        new = retouch_file(src, out, mapping)
        if new != old:
            changed += 1
            if not dry:
                with open(out, "w", encoding="utf-8") as fh:
                    fh.write(new)
            print(("would change " if dry else "updated ") + name)
    print(f"changed {changed} files")


if __name__ == "__main__":
    main()
