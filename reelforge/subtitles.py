"""Subtitles: cue timing, SRT read/write and styled burn-in.

Cues are generated from the script's narration with word-proportional timing
inside each scene slot (deterministic, no ASR needed), or loaded verbatim from
an author-supplied ``.srt`` file (front matter ``srt:``).

Burn-in supports a highlighted "active word" driven by the same proportional
timing - a common short-form video style.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from PIL import Image, ImageDraw

from .motion import clamp01


@dataclass
class Cue:
    start: float
    end: float
    text: str
    _word_spans: Optional[List[Tuple[float, float]]] = field(default=None, repr=False)

    @property
    def words(self) -> List[str]:
        return self.text.replace("\n", " ").split()

    def active_word(self, t: float) -> int:
        """Index of the word being spoken at time t (-1 outside the cue)."""
        if t < self.start or t >= self.end:
            return -1
        words = self.words
        if not words:
            return -1
        if self._word_spans is None:
            self._build_spans()
        assert self._word_spans is not None
        for i, (ws, we) in enumerate(self._word_spans):
            if ws <= t < we:
                return i
        return len(words) - 1 if t >= self._word_spans[-1][0] else 0

    def _build_spans(self) -> None:
        words = self.words
        total_chars = sum(len(w) for w in words) or 1
        dur = max(0.01, self.end - self.start)
        spans: List[Tuple[float, float]] = []
        cursor = self.start
        for w in words:
            d = dur * (len(w) / total_chars)
            spans.append((cursor, cursor + d))
            cursor += d
        if spans:
            spans[-1] = (spans[-1][0], self.end)
        self._word_spans = spans


# ----------------------------------------------------------------- SRT I/O

_TS = re.compile(r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})")


def _fmt_ts(seconds: float) -> str:
    if seconds < 0:
        seconds = 0.0
    ms = int(round(seconds * 1000))
    h, rem = divmod(ms, 3600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _parse_ts(text: str) -> float:
    m = _TS.match(text.strip())
    if not m:
        raise ValueError(f"bad timestamp: {text!r}")
    h, mi, s, frac = m.groups()
    return int(h) * 3600 + int(mi) * 60 + int(s) + int(frac.ljust(3, "0")) / 1000.0


def format_srt(cues: List[Cue]) -> str:
    blocks = []
    for i, c in enumerate(cues, 1):
        blocks.append(
            f"{i}\n{_fmt_ts(c.start)} --> {_fmt_ts(c.end)}\n{c.text.strip()}\n"
        )
    return "\n".join(blocks)


def parse_srt(data: str) -> List[Cue]:
    cues: List[Cue] = []
    # normalize newlines, split on blank lines
    for block in re.split(r"\n\s*\n", data.replace("\r\n", "\n").strip()):
        lines = [l for l in block.split("\n") if l.strip()]
        if not lines:
            continue
        idx = 0
        if re.fullmatch(r"\d+", lines[0].strip()) and len(lines) > 1:
            idx = 1
        if "-->" not in lines[idx]:
            continue
        start_s, end_s = [p.strip() for p in lines[idx].split("-->")]
        start, end = _parse_ts(start_s), _parse_ts(end_s)
        text = "\n".join(lines[idx + 1:]).strip()
        if text:
            cues.append(Cue(start=start, end=end, text=text))
    cues.sort(key=lambda c: c.start)
    return cues


def load_srt(path: str) -> List[Cue]:
    with open(path, "r", encoding="utf-8") as fh:
        return parse_srt(fh.read())


def save_srt(cues: List[Cue], path: str) -> str:
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(format_srt(cues))
    return path


# ------------------------------------------------------------ cue generation

MAX_CHARS = 84          # ~2 x 42-char lines
MIN_DUR = 0.7


def cues_for_text(text: str, start: float, end: float) -> List[Cue]:
    """Split `text` into subtitle cues covering [start, end), word-proportional.

    Words are packed greedily up to MAX_CHARS, preferring to break after
    sentence-ending punctuation once a cue is reasonably full.
    """
    text = re.sub(r"\s+", " ", text or "").strip()
    if not text or end <= start:
        return []
    words = text.split()
    # 1) pack into chunks
    chunks: List[List[str]] = []
    cur: List[str] = []
    for w in words:
        candidate_len = sum(len(x) for x in cur) + len(w) + len(cur)
        if cur and candidate_len > MAX_CHARS:
            # prefer sentence boundary if we are past 60% of the limit
            joined = " ".join(cur)
            if len(joined) >= MAX_CHARS * 0.6 and cur and cur[-1][-1] in ".!?":
                chunks.append(cur)
                cur = [w]
            else:
                chunks.append(cur)
                cur = [w]
        else:
            cur.append(w)
    if cur:
        chunks.append(cur)

    # 2) durations proportional to word counts, min-clamped then rescaled
    counts = [max(1, len(c)) for c in chunks]
    total_words = sum(counts)
    span = end - start
    durs = [span * c / total_words for c in counts]
    if MIN_DUR * len(durs) > span:          # very short slot: proportional only
        pass
    else:
        deficit = 0.0
        for i, d in enumerate(durs):
            if d < MIN_DUR:
                deficit += MIN_DUR - d
                durs[i] = MIN_DUR
        if deficit > 0:
            flexible = [i for i, d in enumerate(durs) if d > MIN_DUR]
            flex_sum = sum(durs[i] for i in flexible) or 1.0
            for i in flexible:
                durs[i] -= deficit * (durs[i] / flex_sum)
    # 3) re-normalise to exactly fill the span
    dsum = sum(durs) or 1.0
    durs = [d * span / dsum for d in durs]

    cues: List[Cue] = []
    cursor = start
    for chunk, d in zip(chunks, durs):
        cues.append(Cue(start=cursor, end=cursor + d, text=" ".join(chunk)))
        cursor += d
    if cues:
        cues[-1].end = end
    return cues


def cues_for_slot(text: str, start: float, end: float) -> List[Cue]:
    return cues_for_text(text, start, end)


# ---------------------------------------------------------------- burn-in

def _wrap_words(words: List[str], font, draw: ImageDraw.ImageDraw, max_width: int
                ) -> List[List[Tuple[str, int]]]:
    """Wrap (word, index) pairs into lines that fit max_width."""
    lines: List[List[Tuple[str, int]]] = []
    cur: List[Tuple[str, int]] = []
    cur_w = 0
    space_w = draw.textlength(" ", font=font)
    for w, idx in words:
        ww = draw.textlength(w, font=font)
        add = ww if not cur else ww + space_w
        if cur and cur_w + add > max_width:
            lines.append(cur)
            cur, cur_w = [(w, idx)], ww
        else:
            cur.append((w, idx))
            cur_w += add
    if cur:
        lines.append(cur)
    return lines


def burn_subtitle(img: Image.Image, cue: Cue, t: float, *,
                  fg, accent, unit: int, fonts, margin: int,
                  max_width_ratio: float = 0.86) -> Image.Image:
    """Draw `cue` (when active at time t) onto img. Returns img (in place)."""
    active = cue.active_word(t)
    if active < 0:
        return img

    size = max(20, int(unit * 0.034))
    font = fonts.get(size, "regular")
    words = cue.words
    if not words:
        return img

    draw = ImageDraw.Draw(img)
    max_w = int(img.width * max_width_ratio) - 2 * margin
    lines = _wrap_words([(w, i) for i, w in enumerate(words)], font, draw, max_w)

    line_h = int(size * 1.32)
    pad_x, pad_y = int(size * 0.7), int(size * 0.45)
    box_w = 0
    for ln in lines:
        w = draw.textlength(" ", font=font) * (len(ln) - 1)
        w += sum(draw.textlength(wd, font=font) for wd, _ in ln)
        box_w = max(box_w, int(w))
    box_w = min(box_w + 2 * pad_x, img.width - 2 * margin)
    box_h = len(lines) * line_h + 2 * pad_y

    y1 = img.height - int(unit * 0.062)          # clear the progress bar
    y0 = y1 - box_h
    x0 = (img.width - box_w) // 2

    # translucent panel: draw on an RGBA overlay then alpha-composite the region
    overlay = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.rounded_rectangle([0, 0, box_w - 1, box_h - 1], radius=max(8, size // 3),
                         fill=(0, 0, 0, 168))
    img.paste(overlay, (x0, y0), overlay)

    # per-word draw so the active word can be highlighted
    d2 = ImageDraw.Draw(img)
    space_w = d2.textlength(" ", font=font)
    y = y0 + pad_y
    word_iter = iter(range(len(words)))
    for ln in lines:
        widths = [d2.textlength(wd, font=font) for wd, _ in ln]
        total = sum(widths) + space_w * (len(ln) - 1)
        x = x0 + (box_w - total) // 2
        for (wd, idx), wpx in zip(ln, widths):
            color = accent if idx == active else fg
            d2.text((x, y), wd, font=font, fill=color, anchor="la")
            x += wpx + space_w
        y += line_h
    return img
