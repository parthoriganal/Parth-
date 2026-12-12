"""Scene templates: typography, layout and animation for each visual type.

Every template is a pure function ``(img, plan, t, dur, ctx) -> None`` that
draws onto the frame at local time ``t`` inside a scene of length ``dur``.
Layouts are pre-computed once per scene+resolution ("plan") so the per-frame
loop only runs cheap draw calls - this is what keeps 1080p rendering fast on
CPU-only machines.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw

from .fonts import Fonts
from .motion import (count_up, ease_out_cubic, fade_in, fmt_num, mix, seg, stagger)
from .script_parser import Scene
from .themes import Theme

# --------------------------------------------------------------------- ctx


@dataclass
class Ctx:
    W: int
    H: int
    theme: Theme
    fonts: Fonts
    title: str = "ReelForge"

    @property
    def unit(self) -> int:
        return min(self.W, self.H)

    @property
    def margin(self) -> int:
        return max(56, int(self.W * 0.046))

    # typography scale (relative to the 1080 square unit -> identical feel
    # in 16:9 and 9:16)
    @property
    def title_size(self) -> int:
        return int(self.unit * 0.085)

    @property
    def h_size(self) -> int:
        return int(self.unit * 0.052)

    @property
    def body_size(self) -> int:
        return int(self.unit * 0.040)

    @property
    def small_size(self) -> int:
        return int(self.unit * 0.026)

    @property
    def kicker_size(self) -> int:
        return int(self.unit * 0.023)

    @property
    def content_top(self) -> int:
        return int(self.margin * 0.62) + self.kicker_size + 14 + int(self.unit * 0.05)

    @property
    def content_bottom(self) -> int:
        return self.H - int(self.unit * 0.20)   # subtitle + progress clearance


_MEASURE_IMG = Image.new("RGB", (8, 8))
_MEASURE_DRAW = ImageDraw.Draw(_MEASURE_IMG)


def wrap_text(text: str, font, max_w: int) -> List[str]:
    words = (text or "").split()
    if not words:
        return []
    lines: List[str] = []
    cur = words[0]
    for w in words[1:]:
        cand = cur + " " + w
        if _MEASURE_DRAW.textlength(cand, font=font) <= max_w:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


# ------------------------------------------------------------------ plans

_PLAN_CACHE: Dict[tuple, dict] = {}


def get_plan(scene: Scene, ctx: Ctx) -> dict:
    key = (id(scene), ctx.W, ctx.H, ctx.theme.name, scene.visual)
    plan = _PLAN_CACHE.get(key)
    if plan is None:
        plan = _BUILDERS.get(scene.visual, _plan_title)(scene, ctx)
        _PLAN_CACHE[key] = plan
    return plan


def _fit_lines(text: str, size: int, max_w: int, max_h: int, line_ratio: float,
               fonts: Fonts, style: str = "regular") -> Tuple[List[str], int, int]:
    """Wrap text, shrinking the font until the block fits max_h."""
    while size >= 18:
        font = fonts.get(size, style)
        lines = wrap_text(text, font, max_w)
        line_h = int(size * line_ratio)
        if len(lines) * line_h <= max_h or size == 18:
            return lines, size, line_h
        size = int(size * 0.92)
    font = fonts.get(size, style)
    return wrap_text(text, font, max_w), size, int(size * line_ratio)


def _plan_title(scene: Scene, ctx: Ctx) -> dict:
    m = ctx.margin
    max_w = ctx.W - 2 * m
    max_h = int((ctx.content_bottom - ctx.content_top) * 0.72)
    lines, size, line_h = _fit_lines(scene.title, ctx.title_size, max_w, max_h,
                                     1.16, ctx.fonts, "bold")
    return {"lines": lines, "size": size, "line_h": line_h,
            "font_style": "bold"}


def _plan_bullets(scene: Scene, ctx: Ctx) -> dict:
    m = ctx.margin
    max_w = ctx.W - 2 * m - int(ctx.unit * 0.05)
    body_style = "regular"
    body_size = ctx.body_size
    if len(scene.bullets) > 6:
        body_size = int(body_size * 0.86)
    items = []
    for b in scene.bullets:
        font = ctx.fonts.get(body_size, body_style)
        items.append(wrap_text(b, font, max_w))
    h_lines, h_size, h_lh = _fit_lines(scene.title, ctx.h_size, ctx.W - 2 * m,
                                       int(ctx.unit * 0.14), 1.2, ctx.fonts, "bold")
    return {"heading": h_lines, "h_size": h_size, "h_lh": h_lh,
            "items": items, "body_size": body_size, "body_lh": int(body_size * 1.34)}


def _plan_quote(scene: Scene, ctx: Ctx) -> dict:
    m = ctx.margin
    max_w = ctx.W - 2 * m - int(ctx.unit * 0.04)
    max_h = int((ctx.content_bottom - ctx.content_top) * 0.78)
    text = f"\u201c{scene.quote}\u201d"
    lines, size, line_h = _fit_lines(text, int(ctx.unit * 0.052), max_w, max_h,
                                     1.3, ctx.fonts, "regular")
    return {"lines": lines, "size": size, "line_h": line_h,
            "attrib": scene.label}


_TOKEN_RE = re.compile(
    r"(#.*$)|(\"[^\"\\]*\"|'[^'\\]*')|\b(\d+(?:\.\d+)?)\b|\b("
    r"if|else|elif|for|while|return|import|from|def|class|try|except|finally|"
    r"with|as|in|not|and|or|None|True|False|lambda|yield|pass|break|continue|"
    r"global|async|await|print|len|range|open)\b"
)


def _tokenize(line: str) -> List[Tuple[str, str]]:
    spans: List[Tuple[str, str]] = []
    pos = 0
    for m in _TOKEN_RE.finditer(line):
        if m.start() > pos:
            spans.append((line[pos:m.start()], "plain"))
        kind = ("comment" if m.group(1) else "string" if m.group(2)
                else "number" if m.group(3) else "keyword")
        spans.append((m.group(0), kind))
        pos = m.end()
    if pos < len(line):
        spans.append((line[pos:], "plain"))
    return spans or [(line, "plain")]


def _plan_code(scene: Scene, ctx: Ctx) -> dict:
    lines = (scene.code or "").splitlines()
    if len(lines) > 14:
        lines = lines[:14] + ["\u2026"]
    m = ctx.margin
    max_w = ctx.W - 2 * m - int(ctx.unit * 0.06)
    size = int(ctx.unit * 0.030)
    # shrink until it fits vertically
    while size >= 16:
        lh = int(size * 1.5)
        if len(lines) * lh + int(ctx.unit * 0.05) <= (ctx.content_bottom - ctx.content_top):
            break
        size = int(size * 0.92)
    font = ctx.fonts.get(size, "mono")
    tokens = [_tokenize(l) for l in lines]
    # pre-measure widths per line for cursor placement
    widths = [sum(_MEASURE_DRAW.textlength(s, font=font) for s, _ in tok)
              for tok, l in zip(tokens, lines)]
    return {"lines": lines, "tokens": tokens, "widths": widths, "size": size,
            "lh": int(size * 1.5), "font": font}


def _parse_stat(raw: str) -> Optional[Tuple[float, str, str]]:
    m = re.match(r"^\s*([\d][\d.,]*)\s*([kKmMbB%xX+]*)\s*(?:\u2014|\u2013|\||:|-)?\s*(.*)$",
                 raw)
    if not m:
        return None
    num_s, suffix, label = m.group(1), m.group(2) or "", m.group(3) or ""
    try:
        num = float(num_s.replace(",", ""))
    except ValueError:
        return None
    return num, suffix, label


def _plan_stats(scene: Scene, ctx: Ctx) -> dict:
    stats = []
    for b in scene.bullets:
        parsed = _parse_stat(b)
        if parsed:
            stats.append(parsed)
    stats = stats[:4]
    if not stats:
        stats = [(float(len(scene.bullets)), "", "items")]
    n = len(stats)
    if n == 1:
        v_size = int(ctx.unit * 0.16)
    elif n <= 3:
        v_size = int(ctx.unit * 0.11)
    else:
        v_size = int(ctx.unit * 0.085)
    l_size = int(ctx.unit * 0.028)
    return {"stats": stats, "v_size": v_size, "l_size": l_size}


def _split_item(raw: str) -> Tuple[str, str]:
    for sep in (" \u2014 ", " \u2013 ", " | ", ": ", " - "):
        if sep in raw:
            head, body = raw.split(sep, 1)
            return head.strip(), body.strip()
    return raw.strip(), ""


def _plan_compare(scene: Scene, ctx: Ctx) -> dict:
    items = [_split_item(b) for b in scene.bullets[:2]]
    while len(items) < 2:
        items.append(("", ""))
    m = ctx.margin
    portrait = ctx.H > ctx.W
    gap = int(ctx.margin * 0.5)
    if portrait:
        panel_w = ctx.W - 2 * m
        panel_h = int((ctx.content_bottom - ctx.content_top - gap) // 2)
    else:
        panel_w = (ctx.W - 2 * m - gap) // 2
        panel_h = ctx.content_bottom - ctx.content_top
    h_size = int(ctx.unit * 0.046)
    b_size = int(ctx.unit * 0.031)
    panels = []
    for head, body in items:
        head_lines = wrap_text(head, ctx.fonts.get(h_size, "bold"),
                               panel_w - int(ctx.unit * 0.06))
        body_lines = wrap_text(body, ctx.fonts.get(b_size, "regular"),
                               panel_w - int(ctx.unit * 0.06)) if body else []
        panels.append({"head": head_lines, "body": body_lines})
    return {"panels": panels, "panel_w": panel_w, "panel_h": panel_h,
            "gap": gap, "portrait": portrait, "h_size": h_size, "b_size": b_size}


def _plan_outro(scene: Scene, ctx: Ctx) -> dict:
    m = ctx.margin
    max_w = ctx.W - 2 * m
    max_h = int((ctx.content_bottom - ctx.content_top) * 0.5)
    lines, size, line_h = _fit_lines(scene.title, int(ctx.unit * 0.075), max_w,
                                     max_h, 1.18, ctx.fonts, "bold")
    sub = scene.label or ctx.title
    return {"lines": lines, "size": size, "line_h": line_h, "sub": sub}


_BUILDERS: Dict[str, Callable[[Scene, Ctx], dict]] = {
    "title": _plan_title,
    "bullets": _plan_bullets,
    "quote": _plan_quote,
    "code": _plan_code,
    "stats": _plan_stats,
    "compare": _plan_compare,
    "outro": _plan_outro,
}


# --------------------------------------------------------------- templates


def _center_top(ctx: Ctx, block_h: int) -> int:
    area = ctx.content_bottom - ctx.content_top
    return ctx.content_top + max(0, (area - block_h) // 2)


def _draw_title(img: Image.Image, plan: dict, t: float, dur: float, ctx: Ctx) -> None:
    d = ImageDraw.Draw(img)
    m = ctx.margin
    lines, size, lh = plan["lines"], plan["size"], plan["line_h"]
    bar_h = max(6, int(ctx.unit * 0.008))
    block_h = len(lines) * lh + int(ctx.unit * 0.045) + bar_h
    y = _center_top(ctx, block_h)
    font = ctx.fonts.get(size, "bold")
    max_line_w = 1
    for i, ln in enumerate(lines):
        a = fade_in(t, 0.08 + i * 0.12, 0.5)
        dy = int((1 - a) * 36)
        color = mix(ctx.theme.bg, ctx.theme.fg, a)
        d.text((m, y + dy), ln, font=font, fill=color, anchor="la")
        max_line_w = max(max_line_w, int(d.textlength(ln, font=font)))
        y += lh
    grow = seg(t, 0.45, 0.55, ease_out_cubic)
    bar_w = int(min(max_line_w, ctx.W - 2 * m) * 0.45 * grow)
    if bar_w > 4:
        y += int(ctx.unit * 0.03)
        d.rounded_rectangle([m, y, m + bar_w, y + bar_h], radius=bar_h // 2,
                            fill=ctx.theme.accent)


def _draw_bullets(img: Image.Image, plan: dict, t: float, dur: float, ctx: Ctx) -> None:
    d = ImageDraw.Draw(img)
    m = ctx.margin
    heading, h_size, h_lh = plan["heading"], plan["h_size"], plan["h_lh"]
    items, b_size, b_lh = plan["items"], plan["body_size"], plan["body_lh"]
    gap_head = int(ctx.unit * 0.045)
    gap_item = int(ctx.unit * 0.028)
    block_h = len(heading) * h_lh + (gap_head if items else 0)
    for it in items:
        block_h += len(it) * b_lh + gap_item
    block_h -= gap_item if items else 0
    y = _center_top(ctx, block_h)
    h_font = ctx.fonts.get(h_size, "bold")
    for i, ln in enumerate(heading):
        a = fade_in(t, 0.05 + i * 0.08, 0.45)
        d.text((m, y), ln, font=h_font, fill=mix(ctx.theme.bg, ctx.theme.fg, a),
               anchor="la")
        y += h_lh
    if items:
        y += gap_head
    b_font = ctx.fonts.get(b_size, "regular")
    n = len(items)
    step = min(0.16, 0.55 / max(1, n - 1)) if n > 1 else 0.0
    dot_r = max(5, int(ctx.unit * 0.0075))
    for i, item_lines in enumerate(items):
        a = stagger(i, t, step=step, dur=0.45)
        dx = int((1 - a) * -30)
        item_top = y
        for ln in item_lines:
            d.text((m + int(ctx.unit * 0.038) + dx, y), ln, font=b_font,
                   fill=mix(ctx.theme.bg, ctx.theme.fg, a), anchor="la")
            y += b_lh
        if a > 0.01:
            cy = item_top + int(b_lh * 0.42)
            cx = m + int(dot_r * 1.2)
            dot_color = mix(ctx.theme.bg, ctx.theme.accent, a)
            d.ellipse([cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r],
                      fill=dot_color)
        y += gap_item


def _draw_quote(img: Image.Image, plan: dict, t: float, dur: float, ctx: Ctx) -> None:
    d = ImageDraw.Draw(img)
    m = ctx.margin
    lines, size, lh = plan["lines"], plan["size"], plan["line_h"]
    glyph_size = int(ctx.unit * 0.13)
    attrib = plan.get("attrib") or ""
    block_h = glyph_size + len(lines) * lh + (int(ctx.unit * 0.05) if attrib else 0)
    y = _center_top(ctx, block_h)
    ga = fade_in(t, 0.03, 0.4)
    d.text((m, y), "\u201d", font=ctx.fonts.get(glyph_size, "serif"),
           fill=mix(ctx.theme.bg, ctx.theme.accent, ga), anchor="la")
    y += int(glyph_size * 0.72)
    font = ctx.fonts.get(size, "regular")
    for i, ln in enumerate(lines):
        a = fade_in(t, 0.12 + i * 0.1, 0.5)
        dy = int((1 - a) * 30)
        d.text((m, y + dy), ln, font=font, fill=mix(ctx.theme.bg, ctx.theme.fg, a),
               anchor="la")
        y += lh
    if attrib:
        a = fade_in(t, 0.55, 0.45)
        y += int(ctx.unit * 0.03)
        d.text((m + int(ctx.unit * 0.02), y), f"\u2014 {attrib}",
               font=ctx.fonts.get(ctx.small_size, "mono"),
               fill=mix(ctx.theme.bg, ctx.theme.dim, a), anchor="la")


def _draw_code(img: Image.Image, plan: dict, t: float, dur: float, ctx: Ctx) -> None:
    d = ImageDraw.Draw(img)
    m = ctx.margin
    lines, tokens, lh = plan["lines"], plan["tokens"], plan["lh"]
    font = plan["font"]
    pad = int(ctx.unit * 0.032)
    panel_w = ctx.W - 2 * m
    panel_h = len(lines) * lh + 2 * pad
    y0 = _center_top(ctx, panel_h)
    pa = fade_in(t, 0.0, 0.35)
    d.rounded_rectangle([m, y0, m + panel_w, y0 + panel_h], radius=max(10, pad // 2),
                        fill=mix(ctx.theme.bg, ctx.theme.panel, pa),
                        outline=mix(ctx.theme.bg, ctx.theme.border, pa), width=2)
    colors = {
        "plain": ctx.theme.fg,
        "keyword": ctx.theme.accent,
        "string": ctx.theme.ok,
        "number": ctx.theme.accent2,
        "comment": ctx.theme.dim,
    }
    x0 = m + pad
    y = y0 + pad
    step = min(0.07, 0.6 / max(1, len(lines)))
    last_visible_end = 0.0
    for i, (line, tok) in enumerate(zip(lines, tokens)):
        a = fade_in(t, 0.15 + i * step, 0.3)
        last_visible_end = 0.15 + i * step + 0.3
        if a <= 0.01:
            break
        x = x0 + int((1 - a) * 24)
        for text, kind in tok:
            color = mix(ctx.theme.bg, colors[kind], a)
            d.text((x, y), text, font=font, fill=color, anchor="la")
            x += int(d.textlength(text, font=font))
        y += lh
    # blinking cursor after the last visible line
    if t > last_visible_end and int(t * 2.4) % 2 == 0:
        cw = max(4, int(ctx.unit * 0.011))
        d.rectangle([x0, y - lh + int(lh * 0.18), x0 + cw, y - int(lh * 0.12)],
                    fill=ctx.theme.accent)


def _draw_stats(img: Image.Image, plan: dict, t: float, dur: float, ctx: Ctx) -> None:
    d = ImageDraw.Draw(img)
    m = ctx.margin
    stats, v_size, l_size = plan["stats"], plan["v_size"], plan["l_size"]
    n = len(stats)
    portrait = ctx.H > ctx.W
    area_h = ctx.content_bottom - ctx.content_top
    v_font = ctx.fonts.get(v_size, "bold")
    l_font = ctx.fonts.get(l_size, "mono")

    if n == 1:
        cols = [(m, ctx.W - 2 * m)]
        rows_y = [ctx.content_top + area_h // 2 - int(v_size * 0.8)]
        vertical = True
    elif portrait or n == 2:
        cols = [(m, ctx.W - 2 * m)]
        block_h = n * (v_size + l_size + int(ctx.unit * 0.07))
        y = _center_top(ctx, block_h)
        rows_y = []
        for _ in range(n):
            rows_y.append(y)
            y += v_size + l_size + int(ctx.unit * 0.07)
        vertical = True
    else:  # 3 or 4 in a row / 2x2
        if n == 3:
            gw = (ctx.W - 2 * m) // 3
            cols = [(m + i * gw, gw - 8) for i in range(3)]
            rows_y = [_center_top(ctx, v_size + l_size + 40)]
            vertical = False
        else:
            gw = (ctx.W - 2 * m) // 2
            gh = area_h // 2
            cols = [(m, gw - 8), (m + gw, gw - 8)]
            top = ctx.content_top + max(0, (area_h - 2 * (v_size + l_size + 40) - 40) // 2)
            rows_y = [top, top + v_size + l_size + 40 + 40]
            vertical = False

    for i, (num, suffix, label) in enumerate(stats):
        if vertical:
            x = m
            y = rows_y[i]
            anchor_v = "la"
            x_label = m
            anchor_l = "la"
        else:
            ci = i % len(cols)
            ri = i // len(cols) if n == 4 else 0
            x, gw = cols[ci]
            y = rows_y[ri]
            anchor_v = "ma"
            x_label = x + gw // 2
            anchor_l = "ma"
            x = x + gw // 2

        a = seg(t, 0.12 + i * 0.12, 0.9, ease_out_cubic)
        value = count_up(num, t, 0.12 + i * 0.12, 0.9)
        if suffix in ("k", "K", "m", "M", "b", "B"):
            txt = f"{value:,.0f}{suffix}"
        elif suffix == "%":
            txt = f"{value:.0f}%"
        elif suffix and suffix.lower() == "x":
            txt = f"{value:.1f}x"
        else:
            txt = fmt_num(value) if num >= 100 else f"{value:.0f}"
        d.text((x, y), txt, font=v_font, fill=mix(ctx.theme.bg, ctx.theme.accent, a),
               anchor=anchor_v)
        la = fade_in(t, 0.42 + i * 0.12, 0.45)
        d.text((x_label, y + int(v_size * 1.08)), label.upper(), font=l_font,
               fill=mix(ctx.theme.bg, ctx.theme.dim, la), anchor=anchor_l)


def _draw_compare(img: Image.Image, plan: dict, t: float, dur: float, ctx: Ctx) -> None:
    d = ImageDraw.Draw(img)
    m = ctx.margin
    panels, pw, ph = plan["panels"], plan["panel_w"], plan["panel_h"]
    gap, portrait = plan["gap"], plan["portrait"]
    h_font = ctx.fonts.get(plan["h_size"], "bold")
    b_font = ctx.fonts.get(plan["b_size"], "regular")
    for i, panel in enumerate(panels):
        a = fade_in(t, 0.08 + i * 0.18, 0.5)
        dy = int((1 - a) * 40)
        if portrait:
            x = m
            y = ctx.content_top + i * (ph + gap)
        else:
            x = m + i * (pw + gap)
            y = ctx.content_top
        y += dy
        highlight = fade_in(t, 0.6, 0.4) if i == 1 else 0.0
        border = mix(mix(ctx.theme.bg, ctx.theme.border, a),
                     ctx.theme.accent, highlight * a)
        fill = mix(ctx.theme.bg, ctx.theme.panel, a)
        border_w = 2 + int(highlight * 2)
        d.rounded_rectangle([x, y, x + pw, y + ph], radius=max(12, int(ctx.unit * 0.016)),
                            fill=fill, outline=border, width=border_w)
        pad = int(ctx.unit * 0.032)
        ty = y + pad
        for ln in panel["head"]:
            d.text((x + pad, ty), ln, font=h_font,
                   fill=mix(ctx.theme.bg, ctx.theme.fg, a), anchor="la")
            ty += int(plan["h_size"] * 1.24)
        if panel["body"]:
            ty += int(ctx.unit * 0.016)
            body_a = fade_in(t, 0.3 + i * 0.18, 0.5)
            for ln in panel["body"]:
                d.text((x + pad, ty), ln, font=b_font,
                       fill=mix(ctx.theme.bg, ctx.theme.dim, body_a), anchor="la")
                ty += int(plan["b_size"] * 1.36)


def _draw_outro(img: Image.Image, plan: dict, t: float, dur: float, ctx: Ctx) -> None:
    d = ImageDraw.Draw(img)
    m = ctx.margin
    lines, size, lh = plan["lines"], plan["size"], plan["line_h"]
    a = fade_in(t, 0.05, 0.6)
    block_h = len(lines) * lh + int(ctx.unit * 0.05) + int(ctx.unit * 0.045)
    y = _center_top(ctx, block_h)
    font = ctx.fonts.get(size, "bold")
    for ln in lines:
        dy = int((1 - a) * 26)
        d.text((ctx.W // 2, y + dy), ln, font=font,
               fill=mix(ctx.theme.bg, ctx.theme.fg, a), anchor="ma")
        y += lh
    # pulsing accent bar
    y += int(ctx.unit * 0.03)
    pulse = 0.65 + 0.35 * math.sin(t * 3.2)
    bar_w = int((ctx.W - 2 * m) * 0.18)
    if a > 0.05:
        col = tuple(int(c * a * pulse) for c in ctx.theme.accent)
        d.rounded_rectangle([ctx.W // 2 - bar_w // 2, y, ctx.W // 2 + bar_w // 2,
                             y + max(6, int(ctx.unit * 0.008))],
                            radius=max(3, int(ctx.unit * 0.004)), fill=col)
    sa = fade_in(t, 0.55, 0.5)
    if plan["sub"]:
        d.text((ctx.W // 2, y + int(ctx.unit * 0.05)), plan["sub"],
               font=ctx.fonts.get(ctx.small_size, "mono"),
               fill=mix(ctx.theme.bg, ctx.theme.dim, sa), anchor="ma")


TEMPLATES: Dict[str, Callable[[Image.Image, dict, float, float, Ctx], None]] = {
    "title": _draw_title,
    "bullets": _draw_bullets,
    "quote": _draw_quote,
    "code": _draw_code,
    "stats": _draw_stats,
    "compare": _draw_compare,
    "outro": _draw_outro,
}


def draw_scene(img: Image.Image, scene: Scene, t: float, dur: float, ctx: Ctx) -> None:
    fn = TEMPLATES.get(scene.visual, _draw_title)
    fn(img, get_plan(scene, ctx), t, dur, ctx)
