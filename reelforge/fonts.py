"""Font discovery that works on desktop Linux, Termux and stock Android.

Search order:
  1. ``$REELFORGE_FONT_DIR``
  2. well-known desktop dirs (DejaVu lives here on most Linux boxes)
  3. Android system fonts (``/system/fonts`` - Roboto etc.)
  4. Termux prefix fonts
  5. a shallow recursive scan of ``/usr/share/fonts``

Only PIL truetype files are used; if nothing is found we fall back to PIL's
built-in bitmap font and ``doctor()`` reports it (text will render, but plain).
"""
from __future__ import annotations

import os
import threading
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from PIL import ImageFont

FONT_DIR_HINTS = [
    "/usr/share/fonts/truetype/dejavu",
    "/usr/share/fonts/truetype",
    "/usr/share/fonts",
    "/system/fonts",                                  # Android
    "/data/data/com.termux/files/usr/share/fonts",    # Termux
    os.path.expanduser("~/fonts"),
]

# For each logical style, ordered filename candidates.
_STYLE_CANDIDATES = {
    "regular": ["DejaVuSans.ttf", "Roboto-Regular.ttf", "NotoSans-Regular.ttf",
                "LiberationSans-Regular.ttf", "Ubuntu-R.ttf"],
    "bold": ["DejaVuSans-Bold.ttf", "Roboto-Bold.ttf", "NotoSans-Bold.ttf",
             "LiberationSans-Bold.ttf", "Ubuntu-B.ttf"],
    "mono": ["DejaVuSansMono.ttf", "Roboto-Regular.ttf", "NotoSansMono-Regular.ttf",
             "LiberationMono-Regular.ttf"],
    "mono_bold": ["DejaVuSansMono-Bold.ttf", "Roboto-Bold.ttf", "NotoSansMono-Bold.ttf",
                  "LiberationMono-Bold.ttf"],
    "serif": ["DejaVuSerif.ttf", "NotoSerif-Regular.ttf", "LiberationSerif-Regular.ttf",
              "Roboto-Regular.ttf"],
}


@dataclass(frozen=True)
class FontSet:
    dir: Optional[str]
    files: Dict[str, Optional[str]]  # style -> absolute path (None = not found)
    is_default: bool                 # True when falling back to PIL bitmap font


_lock = threading.Lock()
_fontset: Optional[FontSet] = None
_font_cache: Dict[Tuple[str, int], ImageFont.FreeTypeFont] = {}
_default_font_cache: Dict[int, ImageFont.ImageFont] = {}


def _find_dir() -> Optional[str]:
    hint = os.environ.get("REELFORGE_FONT_DIR")
    if hint and os.path.isdir(hint):
        return hint
    for d in FONT_DIR_HINTS:
        if os.path.isdir(d):
            return d
    # shallow scan for any ttf anywhere under /usr/share/fonts
    for root, _dirs, files in os.walk("/usr/share/fonts"):
        if any(f.endswith((".ttf", ".otf")) for f in files):
            return root
        if root.count(os.sep) > 6:  # keep it shallow
            _dirs.clear()
    return None


def _index_dir(d: str) -> Dict[str, Optional[str]]:
    try:
        entries = sorted(os.listdir(d))
    except OSError:
        entries = []
    files: Dict[str, Optional[str]] = {}
    for style, candidates in _STYLE_CANDIDATES.items():
        found = None
        for cand in candidates:
            if cand in entries:
                found = os.path.join(d, cand)
                break
        if found is None:
            # last resort for this style: any regular-ish ttf
            if style in ("regular", "serif"):
                for e in entries:
                    if e.endswith((".ttf", ".otf")) and "Mono" not in e and "Bold" not in e:
                        found = os.path.join(d, e)
                        break
        files[style] = found
    return files


def load_fontset() -> FontSet:
    """Discover fonts once per process."""
    global _fontset
    with _lock:
        if _fontset is not None:
            return _fontset
        d = _find_dir()
        if d:
            files = _index_dir(d)
            if any(files.values()):
                _fontset = FontSet(dir=d, files=files, is_default=False)
                return _fontset
        _fontset = FontSet(
            dir=None,
            files={s: None for s in _STYLE_CANDIDATES},
            is_default=True,
        )
        return _fontset


class Fonts:
    """Size-aware font accessor with a process-wide cache."""

    def __init__(self) -> None:
        self.set = load_fontset()

    @property
    def is_default(self) -> bool:
        return self.set.is_default

    @property
    def dir(self) -> Optional[str]:
        return self.set.dir

    def get(self, size: int, style: str = "regular") -> ImageFont.ImageFont:
        size = max(8, int(size))
        path = self.set.files.get(style) or self.set.files.get("regular")
        if path is None:
            if size not in _default_font_cache:
                try:
                    _default_font_cache[size] = ImageFont.load_default(size=size)
                except TypeError:  # very old Pillow
                    _default_font_cache[size] = ImageFont.load_default()
            return _default_font_cache[size]
        key = (path, size)
        with _lock:
            f = _font_cache.get(key)
            if f is None:
                f = ImageFont.truetype(path, size)
                _font_cache[key] = f
            return f
