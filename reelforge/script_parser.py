"""Parse a Markdown script into a Project of Scenes.

Script format (see examples/demo.md):

    ---
    title: My Video
    theme: dark
    fps: 24
    bgm: assets/bgm.mp3       # optional background music
    audio: narration.wav      # optional FULL narration track (enables proportional sync)
    srt: narration.srt        # optional externally-timed subtitles
    transition_duration: 0.5
    ---

    ## Hook
    visual: title
    transition: crossfade
    narration: What the voice-over says for this scene.
    - supporting bullet
    - another bullet

    ## Code walkthrough
    visual: code
    ```python
    print("hello")
    ```

Scene-level keys: visual, transition, narration, audio, duration, subtitle, label.
Everything else (prose lines) is appended to the narration.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

VISUALS = ("title", "bullets", "quote", "code", "stats", "compare", "outro")
TRANSITIONS = ("none", "crossfade", "slide", "slide_up", "wipe", "zoom", "dip")

SCENE_KEYS = ("visual", "transition", "narration", "audio", "duration", "subtitle", "label")
FRONT_KEYS = ("title", "theme", "fps", "bgm", "audio", "srt",
              "transition_duration", "aspect")


class ScriptError(ValueError):
    """Raised for invalid scripts, with a line number when available."""

    def __init__(self, message: str, line: Optional[int] = None):
        if line is not None:
            message = f"line {line}: {message}"
        super().__init__(message)
        self.line = line


@dataclass
class Scene:
    index: int
    title: str
    visual: str = "bullets"
    narration: str = ""
    bullets: List[str] = field(default_factory=list)
    quote: str = ""
    code: str = ""
    label: str = ""
    duration: Optional[float] = None
    audio: Optional[str] = None
    transition: str = "crossfade"
    subtitle: Optional[str] = None

    @property
    def words(self) -> int:
        return len(self.narration.split()) if self.narration else 0


@dataclass
class Project:
    title: str = "Untitled"
    theme: str = "dark"
    fps: int = 24
    bgm: Optional[str] = None
    audio: Optional[str] = None          # full narration track
    srt: Optional[str] = None            # externally timed subtitles
    transition_duration: float = 0.5
    aspect: str = "16:9"
    scenes: List[Scene] = field(default_factory=list)
    path: Optional[str] = None
    base_dir: str = "."

    def resolve(self, p: Optional[str]) -> Optional[str]:
        """Resolve a path from the script against the script's directory."""
        if not p:
            return None
        if os.path.isabs(p):
            return p
        return os.path.normpath(os.path.join(self.base_dir, p))

    def validate(self) -> None:
        if not self.scenes:
            raise ScriptError("script contains no scenes (start scenes with '## Heading')")
        for s in self.scenes:
            if s.visual not in VISUALS:
                raise ScriptError(
                    f"scene '{s.title}': unknown visual '{s.visual}' "
                    f"(valid: {', '.join(VISUALS)})", )
            if s.transition not in TRANSITIONS:
                raise ScriptError(
                    f"scene '{s.title}': unknown transition '{s.transition}' "
                    f"(valid: {', '.join(TRANSITIONS)})")


def _coerce(value: str):
    v = value.strip()
    low = v.lower()
    if low in ("true", "yes", "on"):
        return True
    if low in ("false", "no", "off"):
        return False
    try:
        return int(v)
    except ValueError:
        pass
    try:
        return float(v)
    except ValueError:
        pass
    return v


def _parse_front(lines: List[str], start: int, path: str):
    """Parse `key: value` lines between --- fences. Returns (dict, next_line_index)."""
    meta: Dict[str, object] = {}
    i = start
    while i < len(lines):
        stripped = lines[i].strip()
        if stripped == "---":
            return meta, i + 1
        if stripped and not stripped.startswith("#"):
            m = re.match(r"^([A-Za-z_][\w]*)\s*:\s*(.*)$", stripped)
            if not m:
                raise ScriptError(f"invalid front-matter line: {stripped!r}", i + 1)
            key, val = m.group(1).lower(), m.group(2)
            if key not in FRONT_KEYS:
                raise ScriptError(
                    f"unknown front-matter key '{key}' (valid: {', '.join(FRONT_KEYS)})",
                    i + 1)
            meta[key] = _coerce(val)
        i += 1
    raise ScriptError("front matter not closed with '---'", start)


def parse_project(text: str, path: Optional[str] = None, base_dir: str = ".") -> Project:
    lines = text.splitlines()
    meta: Dict[str, object] = {}
    i = 0
    # optional front matter
    while i < len(lines) and not lines[i].strip():
        i += 1
    if i < len(lines) and lines[i].strip() == "---":
        meta, i = _parse_front(lines, i + 1, path or "<script>")

    project = Project(
        title=str(meta.get("title", "Untitled")),
        theme=str(meta.get("theme", "dark")),
        fps=int(meta.get("fps", 24)),
        bgm=str(meta["bgm"]) if meta.get("bgm") else None,
        audio=str(meta["audio"]) if meta.get("audio") else None,
        srt=str(meta["srt"]) if meta.get("srt") else None,
        transition_duration=float(meta.get("transition_duration", 0.5)),
        aspect=str(meta.get("aspect", "16:9")),
        path=path,
        base_dir=base_dir,
    )

    scene: Optional[Scene] = None
    in_code = False
    code_lang_done = False
    prose_buffer: List[str] = []

    def flush_prose():
        if scene is not None and prose_buffer:
            extra = " ".join(prose_buffer).strip()
            if extra:
                scene.narration = (scene.narration + " " + extra).strip()
            prose_buffer.clear()

    for offset, raw in enumerate(lines[i:], start=i):
        line_no = offset + 1
        stripped = raw.strip()

        if in_code:
            if stripped.startswith("```"):
                in_code = False
                code_lang_done = False
            else:
                scene.code = (scene.code + "\n" + raw.rstrip()) if scene.code else raw.rstrip()
            continue

        if stripped.startswith("```"):
            if scene is None:
                raise ScriptError("code block outside of a scene", line_no)
            in_code = True
            code_lang_done = True
            continue

        if stripped.startswith("## "):
            flush_prose()
            title = stripped[3:].strip()
            if not title:
                raise ScriptError("empty scene heading", line_no)
            scene = Scene(index=len(project.scenes), title=title)
            project.scenes.append(scene)
            continue

        if stripped.startswith("# "):
            # top-level heading before/after scenes = project title override
            if not project.scenes and project.title == "Untitled":
                project.title = stripped[2:].strip()
            continue

        if scene is None:
            if stripped:
                raise ScriptError(
                    f"content before first scene heading: {stripped[:50]!r} "
                    "(start a scene with '## Heading')", line_no)
            continue

        if not stripped:
            flush_prose()
            continue

        m = re.match(r"^([A-Za-z_][\w]*)\s*:\s*(.*)$", stripped)
        if m and m.group(1).lower() in SCENE_KEYS:
            flush_prose()
            key, val = m.group(1).lower(), m.group(2).strip()
            if key == "visual":
                scene.visual = val.lower()
                if scene.visual not in VISUALS:
                    raise ScriptError(
                        f"unknown visual '{val}' (valid: {', '.join(VISUALS)})", line_no)
            elif key == "transition":
                scene.transition = val.lower()
                if scene.transition not in TRANSITIONS:
                    raise ScriptError(
                        f"unknown transition '{val}' (valid: {', '.join(TRANSITIONS)})",
                        line_no)
            elif key == "narration":
                scene.narration = (scene.narration + " " + val).strip() if scene.narration else val
            elif key == "audio":
                scene.audio = val
            elif key == "subtitle":
                scene.subtitle = val
            elif key == "label":
                scene.label = val
            elif key == "duration":
                try:
                    scene.duration = float(val)
                except ValueError:
                    raise ScriptError(f"duration must be a number, got {val!r}", line_no)
            continue

        if stripped.startswith(">"):
            flush_prose()
            quote_bit = stripped.lstrip(">").strip()
            scene.quote = (scene.quote + " " + quote_bit).strip() if scene.quote else quote_bit
            continue

        if stripped.startswith(("- ", "* ")):
            flush_prose()
            scene.bullets.append(stripped[2:].strip())
            continue

        prose_buffer.append(stripped)

    flush_prose()

    # sensible visual defaults when the author did not choose one
    for s in project.scenes:
        if s.code and s.visual == "bullets" and not s.bullets:
            s.visual = "code"
        elif s.quote and s.visual == "bullets" and not s.bullets:
            s.visual = "quote"
        elif not s.bullets and not s.quote and not s.code and s.narration and not s.title:
            s.visual = "title"

    project.validate()
    return project


def load_project(path: str) -> Project:
    if not os.path.exists(path):
        raise ScriptError(f"script not found: {path}")
    with open(path, "r", encoding="utf-8") as fh:
        text = fh.read()
    base_dir = os.path.dirname(os.path.abspath(path)) or "."
    project = parse_project(text, path=path, base_dir=base_dir)
    if project.title == "Untitled":
        project.title = os.path.splitext(os.path.basename(path))[0]
    return project
