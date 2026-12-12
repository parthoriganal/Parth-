"""High-level build orchestration: script -> MP4s (16:9 + 9:16) + SRT + GIF.

    from reelforge import build
    result = build("examples/demo.md", out_dir="out/demo")
    print(result.summary())
"""
from __future__ import annotations

import hashlib
import os
import re
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from . import audio as audio_mod
from .composer import Composer
from .fonts import Fonts
from .media import make_preview_gif, probe
from .scenes import Ctx
from .script_parser import Project, load_project
from .themes import get_theme
from .timeline import Timeline, build_timeline
from .tts import available as tts_available

ASPECTS: Dict[str, Tuple[int, int]] = {
    "16:9": (1920, 1080),
    "9:16": (1080, 1920),
    "1:1": (1080, 1080),
    "4:5": (1080, 1350),
}


@dataclass
class BuildResult:
    outputs: Dict[str, str] = field(default_factory=dict)
    srt: Optional[str] = None
    preview: Optional[str] = None
    audio: Optional[str] = None
    duration: float = 0.0
    fps: int = 24
    frames: int = 0
    render_fps: Dict[str, float] = field(default_factory=dict)
    elapsed: Dict[str, float] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)
    timeline: Optional[Timeline] = None

    def summary(self) -> str:
        lines = [f"duration {self.duration:.1f}s @ {self.fps} fps "
                 f"({self.frames} frames)"]
        for tag, path in self.outputs.items():
            rf = self.render_fps.get(tag, 0.0)
            lines.append(f"  [{tag}] {path}   ({rf:.0f} fps render)")
        if self.srt:
            lines.append(f"  subtitles: {self.srt}")
        if self.preview:
            lines.append(f"  preview  : {self.preview}")
        for w in self.warnings:
            lines.append(f"  ! {w}")
        return "\n".join(lines)


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (text or "video").lower()).strip("-")
    return s[:48] or "video"


def _aspect_tag(aspect: str, size: Tuple[int, int]) -> str:
    if aspect in ("16:9", "9:16", "1:1", "4:5"):
        return aspect.replace(":", "x")
    return f"{size[0]}x{size[1]}"


def make_tts_fn(cache_dir: str, voice: str = "en-us", rate: int = 165,
                log: Optional[Callable[[str], None]] = None
                ) -> Tuple[Optional[Callable[[str], Optional[str]]], List[str]]:
    """Return (tts_fn, warnings). tts_fn caches per-text WAVs on disk."""
    ok, why = tts_available()
    if not ok:
        return None, [f"offline TTS unavailable ({why}); scene timing estimated "
                      "at 150 wpm instead"]
    from . import tts

    os.makedirs(cache_dir, exist_ok=True)
    warnings: List[str] = []

    def fn(text: str) -> Optional[str]:
        digest = hashlib.sha1(f"{voice}|{rate}|{text}".encode("utf-8")).hexdigest()[:18]
        path = os.path.join(cache_dir, f"tts_{digest}.wav")
        if os.path.exists(path):
            return path
        try:
            tts.synthesize(text, path, voice=voice, rate=rate)
            return path
        except Exception as exc:
            warnings.append(f"TTS failed for a scene ({exc}); falling back to estimate")
            return None

    return fn, warnings


def build(
    script_path: str,
    out_dir: str = "out/reelforge",
    aspects: Sequence[str] = ("16:9", "9:16"),
    *,
    tts: bool = True,
    bgm: Optional[str] = None,
    fps: Optional[int] = None,
    crf: int = 20,
    preset: str = "medium",
    size: Optional[Tuple[int, int]] = None,
    preview: bool = True,
    subtitles: bool = True,
    theme: Optional[str] = None,
    progress: Optional[Callable[[str, int, int], None]] = None,
    quiet: bool = False,
) -> BuildResult:
    """Build every requested aspect from one script file.

    Parameters mirror the CLI; see docs/VIDEO_AI_SYSTEM.md for the script
    format and the tested capability matrix.
    """
    t_build = time.time()
    warnings: List[str] = []

    def say(msg: str) -> None:
        if not quiet:
            print(f"reelforge: {msg}", flush=True)

    project: Project = load_project(script_path)
    if theme:
        project.theme = theme
    if fps:
        project.fps = int(fps)
    if bgm:
        # allow CLI paths relative to cwd as well as script dir
        if not os.path.isabs(bgm) and not os.path.exists(
                project.resolve(bgm) or "") and os.path.exists(bgm):
            project.bgm = os.path.abspath(bgm)
        else:
            project.bgm = bgm

    os.makedirs(out_dir, exist_ok=True)
    slug = slugify(project.title)

    # ---- narration TTS (optional, offline)
    tts_fn = None
    if tts:
        tts_fn, tts_warns = make_tts_fn(os.path.join(out_dir, "_tts"),
                                        log=say)
        warnings.extend(tts_warns)
        if tts_fn:
            say("tts: espeak-ng offline synthesis enabled")

    # ---- timeline + subtitles
    say(f"parse: {len(project.scenes)} scenes from {script_path}")
    timeline = build_timeline(project, tts=tts_fn, log=say)
    warnings.extend(timeline.warnings)
    say(f"timeline: {timeline.total:.1f}s, {len(timeline.cues)} subtitle cues, "
        f"{len(timeline.slots)} scenes")

    srt_out = os.path.join(out_dir, f"{slug}.srt")
    if timeline.cues:
        from .subtitles import save_srt

        save_srt(timeline.cues, srt_out)
    else:
        srt_out = None  # type: ignore[assignment]

    # ---- audio (narration assembly + bgm duck + loudnorm)
    audio_path = audio_mod.build_audio(
        timeline, project.bgm, os.path.join(out_dir, "_audio"), log=say)

    # ---- render each aspect
    result = BuildResult(
        srt=srt_out, audio=audio_path, duration=timeline.total,
        fps=timeline.fps, frames=max(1, int(round(timeline.total * timeline.fps))),
        warnings=warnings, timeline=timeline,
    )
    fonts = Fonts()
    first_output: Optional[str] = None

    for aspect in aspects:
        if size:
            dims = size
        elif aspect in ASPECTS:
            dims = ASPECTS[aspect]
        else:
            raise ValueError(
                f"unknown aspect '{aspect}' (valid: {', '.join(ASPECTS)} or WxH via --size)")
        tag = _aspect_tag(aspect, dims)
        ctx = Ctx(W=dims[0], H=dims[1], theme=get_theme(project.theme),
                  fonts=fonts, title=project.title)
        out_path = os.path.join(out_dir, f"{slug}_{tag}.mp4")
        say(f"render [{tag}] {dims[0]}x{dims[1]} @ {timeline.fps} fps ...")

        cb = None
        if progress and not quiet:
            cb = lambda n, total, _t=tag: progress(_t, n, total)
        elif not quiet:
            cb = lambda n, total, _t=tag: print(
                f"\r  [{_t}] frame {n}/{total}", end="", flush=True
            ) if n % max(1, timeline.fps) == 0 or n == total else None

        composer = Composer(timeline, ctx, subtitles=subtitles)
        stats = composer.encode(out_path, audio=audio_path, crf=crf,
                                preset=preset, progress=cb)
        if not quiet:
            print()
        result.outputs[tag] = out_path
        result.render_fps[tag] = stats["render_fps"]
        result.elapsed[tag] = stats["elapsed"]
        if first_output is None:
            first_output = out_path
        say(f"  done: {out_path}  ({stats['elapsed']:.1f}s, "
            f"{stats['render_fps']:.0f} fps render)")

    # ---- preview GIF (first aspect, first seconds)
    if preview and first_output:
        gif = os.path.join(out_dir, f"{slug}_preview.gif")
        try:
            # skip the first beats so the opening frame shows content
            lead = 0.6 if timeline.total > 2.0 else 0.0
            make_preview_gif(first_output, gif,
                             seconds=min(6.0, max(1.0, timeline.total - lead)),
                             width=640, fps=min(12, timeline.fps), start=lead)
            result.preview = gif
        except Exception as exc:
            warnings.append(f"preview gif failed: {exc}")

    if not quiet:
        say(f"build finished in {time.time() - t_build:.1f}s")
    return result


def verify_output(path: str, expect_w: Optional[int] = None,
                  expect_h: Optional[int] = None,
                  expect_dur: Optional[float] = None,
                  tol: float = 0.35) -> Dict[str, object]:
    """Probe an output and assert the basics. Used by tests and `reelforge probe`."""
    info = probe(path)
    problems = []
    if expect_w and info.get("width") != expect_w:
        problems.append(f"width {info.get('width')} != {expect_w}")
    if expect_h and info.get("height") != expect_h:
        problems.append(f"height {info.get('height')} != {expect_h}")
    if expect_dur is not None:
        d = float(info.get("duration") or 0)
        if abs(d - expect_dur) > tol:
            problems.append(f"duration {d:.2f} != {expect_dur:.2f} (+/-{tol})")
    info["problems"] = problems
    info["ok"] = not problems
    return info
