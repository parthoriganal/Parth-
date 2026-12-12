"""Frame compositor: background + scene template + transitions + chrome,
streamed as raw RGB into FFmpeg's stdin (no intermediate PNGs on disk).
"""
from __future__ import annotations

import os
import subprocess
import time
from typing import Callable, List, Optional, Tuple

from PIL import Image, ImageDraw

from .media import MediaError, ffmpeg_exe
from .scenes import Ctx, draw_scene
from .subtitles import burn_subtitle
from .timeline import Slot, Timeline
from .transitions import blend, window_duration


def build_background(ctx: Ctx) -> Image.Image:
    """Static themed backdrop: base color, faint grid, soft radial vignette."""
    import numpy as np

    theme = ctx.theme
    img = Image.new("RGB", (ctx.W, ctx.H), theme.bg)
    d = ImageDraw.Draw(img)
    step = max(64, ctx.unit // 13)
    for x in range(0, ctx.W, step):
        d.line([(x, 0), (x, ctx.H)], fill=theme.bg_alt, width=1)
    for y in range(0, ctx.H, step):
        d.line([(0, y), (ctx.W, y)], fill=theme.bg_alt, width=1)

    # smooth radial vignette: 0 (center) -> ~36 (corners) darkening mask.
    # NOTE: PIL composite picks image1 where the mask is HIGH, so the black
    # plate is image1 and the mask must be 0 in the middle.
    yy, xx = np.mgrid[0:ctx.H, 0:ctx.W].astype(np.float32)
    cx, cy = ctx.W / 2.0, ctx.H / 2.0
    r = np.sqrt(((xx - cx) / max(cx, 1)) ** 2 + ((yy - cy) / max(cy, 1)) ** 2)
    mask = (np.clip((r - 0.72) / 0.7, 0.0, 1.0) * 36.0).astype(np.uint8)
    vig = Image.fromarray(mask)
    img = Image.composite(Image.new("RGB", (ctx.W, ctx.H), (0, 0, 0)), img, vig)
    return img


class Composer:
    """Renders the whole timeline to frames, then encodes them with FFmpeg."""

    def __init__(self, timeline: Timeline, ctx: Ctx, *,
                 subtitles: bool = True, progress_bar: bool = True) -> None:
        self.timeline = timeline
        self.ctx = ctx
        self.subtitles_enabled = subtitles
        self.progress_enabled = progress_bar
        self._bg = build_background(ctx)
        self._cue_starts = [c.start for c in timeline.cues]
        self._windows = self._build_windows()

    # ------------------------------------------------------------- frames

    def _build_windows(self) -> List[Tuple[float, float, str, int, int]]:
        import bisect

        starts = self.timeline.starts
        wins: List[Tuple[float, float, str, int, int]] = []
        for i, (b_time, name) in enumerate(self.timeline.boundaries()):
            win = window_duration(name, self.timeline.transition_duration)
            if win <= 0:
                continue
            half = win / 2.0
            # never let a window exceed 60% of either neighbour slot
            left = self.timeline.slots[i]
            right = self.timeline.slots[i + 1]
            win = min(win, left.dur * 0.6, right.dur * 0.6)
            half = win / 2.0
            wins.append((b_time - half, b_time + half, name, i, i + 1))
        wins.sort(key=lambda w: w[0])
        _ = starts, bisect
        return wins

    def _render_slot(self, slot: Slot, local: float) -> Image.Image:
        img = self._bg.copy()
        draw_scene(img, slot.scene, local, slot.dur, self.ctx)
        return img

    def frame(self, t: float) -> Image.Image:
        tl = self.timeline
        t = min(max(0.0, t), max(0.0, tl.total - 1e-6))
        slot, local = tl.at(t)
        img = self._render_slot(slot, local)

        for t0, t1, name, i0, i1 in self._windows:
            if t0 <= t < t1:
                a_slot, b_slot = tl.slots[i0], tl.slots[i1]
                a_local = min(max(0.0, t - a_slot.start), a_slot.dur)
                b_local = min(max(0.0, t - b_slot.start), b_slot.dur)
                a = self._render_slot(a_slot, a_local)
                b = self._render_slot(b_slot, b_local)
                p = (t - t0) / (t1 - t0) if t1 > t0 else 1.0
                img = blend(name, a, b, p)
                slot = b_slot if t >= (t0 + t1) / 2 else a_slot
                break

        self._chrome(img, slot, t)

        if self.subtitles_enabled and tl.cues:
            import bisect

            idx = bisect.bisect_right(self._cue_starts, t) - 1
            if idx >= 0:
                cue = tl.cues[idx]
                if cue.start <= t < cue.end:
                    u = self.ctx.unit
                    burn_subtitle(
                        img, cue, t,
                        fg=self.ctx.theme.fg, accent=self.ctx.theme.accent,
                        unit=u, fonts=self.ctx.fonts, margin=self.ctx.margin,
                    )
        return img

    def _chrome(self, img: Image.Image, slot: Slot, t: float) -> None:
        d = ImageDraw.Draw(img)
        ctx = self.ctx
        theme = ctx.theme
        m = ctx.margin
        # kicker: scene label, else the project title
        kicker = (slot.scene.label or self.timeline.title).upper()
        font = ctx.fonts.get(ctx.kicker_size, "mono")
        d.text((m, int(m * 0.62)), kicker[:64], font=font, fill=theme.dim, anchor="la")
        rule_y = int(m * 0.62) + ctx.kicker_size + 14
        d.line([(m, rule_y), (ctx.W - m, rule_y)], fill=theme.border, width=2)
        # progress bar
        if self.progress_enabled and self.timeline.total > 0:
            y = ctx.H - max(24, ctx.unit // 40)
            d.line([(m, y), (ctx.W - m, y)], fill=theme.border, width=5)
            frac = min(1.0, max(0.0, t / self.timeline.total))
            x2 = m + int((ctx.W - 2 * m) * frac)
            if x2 > m:
                d.line([(m, y), (x2, y)], fill=theme.accent, width=5)

    # ------------------------------------------------------------- encode

    def frames(self) -> "subprocess.Popen":
        raise NotImplementedError  # pragma: no cover - kept internal

    def encode(self, out_path: str, *, audio: Optional[str] = None,
               crf: int = 20, preset: str = "medium", threads: int = 2,
               progress: Optional[Callable[[int, int], None]] = None) -> dict:
        """Render every frame and pipe it straight into FFmpeg."""
        tl = self.timeline
        fps = tl.fps
        nframes = max(1, int(round(tl.total * fps)))
        os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)

        cmd: List[str] = [
            ffmpeg_exe(), "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{self.ctx.W}x{self.ctx.H}", "-r", str(fps), "-i", "-",
        ]
        if audio:
            cmd += ["-i", audio]
        cmd += [
            "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
            "-pix_fmt", "yuv420p", "-threads", str(threads),
            "-movflags", "+faststart",
        ]
        if audio:
            cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
        else:
            cmd += ["-an"]
        cmd += [out_path]

        proc = subprocess.Popen(
            cmd, stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        started = time.time()
        err_tail = b""
        try:
            for n in range(nframes):
                img = self.frame(n / fps)
                proc.stdin.write(img.tobytes())
                if progress and (n % max(1, fps) == 0 or n == nframes - 1):
                    progress(n + 1, nframes)
        except BrokenPipeError:  # pragma: no cover - encoder died early
            err_tail = proc.stderr.read() or b""
        finally:
            try:
                proc.stdin.close()
            except BrokenPipeError:
                pass
        rc = proc.wait()
        if rc != 0:
            if not err_tail:
                err_tail = proc.stderr.read() or b""
            raise MediaError(
                f"ffmpeg encode failed (rc={rc}):\n"
                + err_tail[-2500:].decode(errors="replace")
            )
        elapsed = time.time() - started
        return {
            "path": out_path,
            "frames": nframes,
            "fps": fps,
            "elapsed": elapsed,
            "render_fps": nframes / elapsed if elapsed > 0 else 0.0,
            "bytes": os.path.getsize(out_path),
        }
