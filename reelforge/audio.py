"""Audio pipeline: narration assembly + background music ducking + loudness.

Two engines are supported and tested:
  * ``moviepy`` (primary) - MoviePy 2.x ``CompositeAudioClip`` places each
    scene's narration at its slot start (this is the MoviePy integration).
  * ``ffmpeg`` (fallback) - adelay + amix, used automatically if MoviePy
    fails, so the build never depends on a single library.

Ducking (background music lowered under the voice) and EBU R128 loudness
normalisation (``loudnorm I=-16`` - YouTube/Spotify target) are done by
FFmpeg's ``sidechaincompress`` and ``loudnorm`` filters.
"""
from __future__ import annotations

import os
from typing import Callable, List, Optional, Tuple

from .media import MediaError, ffmpeg_exe, probe_duration, run
from .timeline import Slot, Timeline

NARR_FPS = 44100


def _ensure_moviepy_ffmpeg() -> None:
    """Point MoviePy at our ffmpeg (PATH or bundled imageio-ffmpeg binary)."""
    try:
        import moviepy.config as mconf

        current = None
        try:
            current = mconf.get_setting("FFMPEG_BINARY")
        except Exception:
            current = getattr(mconf, "FFMPEG_BINARY", None)
        if current and os.path.exists(str(current)):
            return
        if hasattr(mconf, "change_settings"):
            mconf.change_settings({"FFMPEG_BINARY": ffmpeg_exe()})
    except Exception:
        pass


def assemble_moviepy(clips: List[Tuple[str, float]], total: float,
                     out_path: str) -> str:
    """Place narration clips at their start times using MoviePy."""
    _ensure_moviepy_ffmpeg()
    from moviepy import AudioFileClip, CompositeAudioClip

    parts = []
    for path, start in clips:
        clip = AudioFileClip(path)
        if clip.duration <= 0:
            raise MediaError(f"narration clip has zero duration: {path}")
        parts.append(clip.with_start(float(start)))
    track = CompositeAudioClip(parts).with_duration(total)
    track.write_audiofile(out_path, fps=NARR_FPS, nbytes=2,
                          codec="pcm_s16le", logger=None)
    for c in parts:
        try:
            c.close()
        except Exception:
            pass
    return out_path


def assemble_ffmpeg(clips: List[Tuple[str, float]], total: float,
                    out_path: str) -> str:
    """Fallback placement: adelay each input, amix, pad to exact length."""
    if not clips:
        raise MediaError("no narration clips to assemble")
    cmd: List[str] = [ffmpeg_exe(), "-y", "-hide_banner", "-loglevel", "error"]
    for path, _ in clips:
        cmd += ["-i", path]
    filters = []
    for i, (_, start) in enumerate(clips):
        ms = int(round(float(start) * 1000))
        filters.append(
            f"[{i}:a]aresample={NARR_FPS},aformat=channel_layouts=stereo,"
            f"adelay={ms}:all=1[a{i}]"
        )
    joined = "".join(f"[a{i}]" for i in range(len(clips)))
    filters.append(
        f"{joined}amix=inputs={len(clips)}:normalize=0[m];"
        f"[m]apad[out]"
    )
    cmd += [
        "-filter_complex", ";".join(filters),
        "-map", "[out]", "-t", f"{total:.3f}",
        "-ar", str(NARR_FPS), "-ac", "2", out_path,
    ]
    run(cmd, timeout=600)
    return out_path


def assemble_narration(slots: List[Slot], total: float, tmpdir: str,
                       engine: str = "auto") -> Optional[str]:
    """Build the narration track from per-scene audio (None if no scene has audio)."""
    clips = [(s.audio, s.start) for s in slots if s.audio]
    if not clips:
        return None
    os.makedirs(tmpdir, exist_ok=True)
    errors: List[str] = []
    engines = ["moviepy", "ffmpeg"] if engine == "auto" else [engine]
    for eng in engines:
        out = os.path.join(tmpdir, f"narration_{eng}.wav")
        try:
            if eng == "moviepy":
                path = assemble_moviepy(clips, total, out)
            else:
                path = assemble_ffmpeg(clips, total, out)
            dur = probe_duration(path)
            if abs(dur - total) > 0.75:
                raise MediaError(
                    f"assembled narration is {dur:.2f}s, expected {total:.2f}s")
            return path
        except Exception as exc:
            errors.append(f"{eng}: {exc}")
            continue
    raise MediaError("narration assembly failed - " + " | ".join(errors))


def mix(narration: Optional[str], bgm: Optional[str], total: float,
        out_path: str) -> str:
    """Combine narration + background music with ducking and loudnorm.

    * narration only  -> loudnorm to -16 LUFS
    * bgm only        -> trimmed/faded + loudnorm
    * both            -> bgm sidechain-ducked by narration, then loudnorm
    """
    if not narration and not bgm:
        raise MediaError("mix() needs at least one of narration/bgm")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    cmd: List[str] = [ffmpeg_exe(), "-y", "-hide_banner", "-loglevel", "error"]
    filters: List[str] = []
    t = f"{total:.3f}"

    if narration and bgm:
        cmd += ["-i", narration, "-stream_loop", "-1", "-i", bgm]
        filters += [
            f"[1:a]aresample={NARR_FPS},aformat=channel_layouts=stereo,"
            f"atrim=0:{t},asetpts=PTS-STARTPTS,"
            f"afade=t=out:st={max(0.0, total - 2.0):.2f}:d=2.0[bg]",
            f"[0:a]aresample={NARR_FPS},aformat=channel_layouts=stereo[nar]",
            "[bg][nar]sidechaincompress=threshold=0.03:ratio=16:attack=10:"
            "release=600[duck]",
            "[duck][nar]amix=inputs=2:duration=first:normalize=0[m]",
            "[m]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=" + str(NARR_FPS) + "[out]",
        ]
        mapping = ["[out]"]
    elif narration:
        cmd += ["-i", narration]
        filters += [
            f"[0:a]aresample={NARR_FPS},aformat=channel_layouts=stereo,"
            f"loudnorm=I=-16:TP=-1.5:LRA=11,aresample={NARR_FPS}[out]"
        ]
        mapping = ["[out]"]
    else:  # bgm only
        cmd += ["-stream_loop", "-1", "-i", bgm]  # type: ignore[list-item]
        filters += [
            f"[0:a]aresample={NARR_FPS},aformat=channel_layouts=stereo,"
            f"atrim=0:{t},asetpts=PTS-STARTPTS,"
            f"afade=t=in:d=0.5,afade=t=out:st={max(0.0, total - 2.0):.2f}:d=2.0,"
            f"loudnorm=I=-16:TP=-1.5:LRA=11,aresample={NARR_FPS}[out]"
        ]
        mapping = ["[out]"]

    cmd += [
        "-filter_complex", ";".join(filters),
        "-map", mapping[0], "-t", t,
        "-ar", str(NARR_FPS), "-ac", "2", out_path,
    ]
    run(cmd, timeout=600)
    dur = probe_duration(out_path)
    if dur <= 0:
        raise MediaError("mixed audio has zero duration")
    return out_path


def build_audio(timeline: Timeline, bgm: Optional[str], tmpdir: str,
                log: Optional[Callable[[str], None]] = None) -> Optional[str]:
    """Full audio path for a timeline: assemble (or reuse full track) + mix."""
    say = log or (lambda _m: None)
    narration = timeline.full_audio
    if not narration:
        narration = assemble_narration(timeline.slots, timeline.total, tmpdir)
        if narration:
            say(f"audio: narration assembled ({timeline.total:.1f}s)")
    if not narration and not bgm:
        return None
    out = os.path.join(tmpdir, "mix.wav")
    mixed = mix(narration, bgm, timeline.total, out)
    say("audio: mixed + ducked + loudnorm(-16 LUFS)")
    return mixed
