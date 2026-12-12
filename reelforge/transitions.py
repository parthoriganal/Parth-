"""Scene transitions: crossfade, slides, wipe, zoom and dip-to-black.

Each transition blends an outgoing frame `a` with an incoming frame `b` for
progress p in [0, 1]. Implemented with Pillow/numpy so they run without a GPU.
The composer decides the overlap window; every function here is pure.
"""
from __future__ import annotations

from typing import Callable, Dict

import numpy as np
from PIL import Image

from .motion import smoothstep

TRANSITIONS = ("none", "crossfade", "slide", "slide_up", "wipe", "zoom", "dip")

_black_cache: Dict[tuple, Image.Image] = {}


def _black(size) -> Image.Image:
    key = tuple(size)
    img = _black_cache.get(key)
    if img is None:
        img = Image.new("RGB", size, (0, 0, 0))
        _black_cache[key] = img
    return img


def _none(a: Image.Image, b: Image.Image, p: float) -> Image.Image:
    return a if p < 1.0 else b


def _crossfade(a: Image.Image, b: Image.Image, p: float) -> Image.Image:
    return Image.blend(a, b, smoothstep(p))


def _slide(a: Image.Image, b: Image.Image, p: float) -> Image.Image:
    e = smoothstep(p)
    w, h = a.size
    canvas = a.copy()
    offset = int(round(w * (1.0 - e)))
    if offset < w:
        canvas.paste(b, (offset, 0))
    return canvas


def _slide_up(a: Image.Image, b: Image.Image, p: float) -> Image.Image:
    e = smoothstep(p)
    w, h = a.size
    canvas = a.copy()
    offset = int(round(h * (1.0 - e)))
    if offset < h:
        canvas.paste(b, (0, offset))
    return canvas


def _wipe(a: Image.Image, b: Image.Image, p: float) -> Image.Image:
    e = smoothstep(p)
    w, h = a.size
    soft = max(8, w // 40)
    xs = np.arange(w, dtype=np.float32)
    edge = e * (w + soft)               # sweep left -> right
    row = np.clip((edge - xs) / soft, 0.0, 1.0)
    mask = np.tile((row * 255.0).astype(np.uint8), (h, 1))
    mask_img = Image.fromarray(mask)    # 255 -> b (incoming), 0 -> a
    return Image.composite(b, a, mask_img)


def _zoom(a: Image.Image, b: Image.Image, p: float) -> Image.Image:
    e = smoothstep(p)
    w, h = a.size
    scale = 1.0 + 0.12 * (1.0 - e)          # outgoing pushes in slightly
    nw, nh = int(w * scale), int(h * scale)
    a2 = a.resize((nw, nh), Image.BILINEAR)
    left, top = (nw - w) // 2, (nh - h) // 2
    a2 = a2.crop((left, top, left + w, top + h))
    return Image.blend(a2, b, e)


def _dip(a: Image.Image, b: Image.Image, p: float) -> Image.Image:
    e = smoothstep(p)
    black = _black(a.size)
    if e < 0.5:
        return Image.blend(a, black, e * 2.0)
    return Image.blend(black, b, (e - 0.5) * 2.0)


IMPLEMENTATIONS: Dict[str, Callable[[Image.Image, Image.Image, float], Image.Image]] = {
    "none": _none,
    "crossfade": _crossfade,
    "slide": _slide,
    "slide_up": _slide_up,
    "wipe": _wipe,
    "zoom": _zoom,
    "dip": _dip,
}


def window_duration(name: str, configured: float) -> float:
    """Overlap seconds for a transition type (0 = hard cut)."""
    if name not in IMPLEMENTATIONS:
        raise KeyError(f"unknown transition '{name}' (valid: {', '.join(TRANSITIONS)})")
    if name == "none":
        return 0.0
    return max(0.0, float(configured))


def blend(name: str, a: Image.Image, b: Image.Image, p: float) -> Image.Image:
    """Blend frames a -> b for transition `name` at progress p (0..1)."""
    fn = IMPLEMENTATIONS.get(name)
    if fn is None:
        raise KeyError(f"unknown transition '{name}' (valid: {', '.join(TRANSITIONS)})")
    return fn(a, b, min(1.0, max(0.0, p)))
