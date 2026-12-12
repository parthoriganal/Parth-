"""FFmpeg discovery, process helpers and media probing.

FFmpeg is resolved in this order:
  1. ``$FFMPEG`` / ``$FFMPEG_BINARY`` (explicit override, used by Termux/Android installs)
  2. ``ffmpeg`` on PATH
  3. the static binary bundled in the ``imageio-ffmpeg`` wheel (pip install imageio-ffmpeg)

Probing parses ``ffmpeg -i`` stderr so no separate ffprobe binary is required.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from typing import Dict, Optional


class MediaError(RuntimeError):
    """Raised when FFmpeg is missing or a media operation fails."""


_ffmpeg_cache: Optional[str] = None


def ffmpeg_exe() -> str:
    """Return a path to a usable ffmpeg executable or raise MediaError."""
    global _ffmpeg_cache
    if _ffmpeg_cache and os.path.exists(_ffmpeg_cache):
        return _ffmpeg_cache

    for key in ("FFMPEG", "FFMPEG_BINARY"):
        val = os.environ.get(key)
        if val and os.path.exists(val):
            _ffmpeg_cache = val
            return val

    on_path = shutil.which("ffmpeg")
    if on_path:
        _ffmpeg_cache = on_path
        return on_path

    try:
        import imageio_ffmpeg

        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and os.path.exists(exe):
            _ffmpeg_cache = exe
            return exe
    except Exception:  # pragma: no cover - imageio-ffmpeg is a hard dep in practice
        pass

    raise MediaError(
        "FFmpeg not found. Install it (apt install ffmpeg / pkg install ffmpeg on Termux) "
        "or `pip install imageio-ffmpeg` to get a bundled static binary."
    )


def ffmpeg_version() -> str:
    """First line of `ffmpeg -version`, or ``""`` if unavailable."""
    try:
        out = subprocess.run(
            [ffmpeg_exe(), "-version"], capture_output=True, text=True, timeout=20
        )
        return out.stdout.splitlines()[0] if out.returncode == 0 else ""
    except Exception:
        return ""


def run(cmd, *, input_bytes=None, timeout=None, check=True) -> subprocess.CompletedProcess:
    """Run a command, capturing output. Raises MediaError on failure when check=True."""
    try:
        proc = subprocess.run(
            cmd,
            input=input_bytes,
            capture_output=True,
            timeout=timeout,
        )
    except FileNotFoundError as exc:
        raise MediaError(f"executable not found: {cmd[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise MediaError(f"command timed out after {timeout}s: {' '.join(cmd[:6])}...") from exc
    if check and proc.returncode != 0:
        tail = (proc.stderr or b"")[-2500:].decode(errors="replace")
        raise MediaError(
            f"command failed (rc={proc.returncode}): {' '.join(cmd[:8])}...\n{tail}"
        )
    return proc


_DUR_RE = re.compile(r"Duration:\s*(\d+):(\d{2}):(\d{2})\.(\d{1,3})")
_VID_RE = re.compile(r"Video:\s*([^,\s]+)(?:[^,]*),\s*[^,]*?,\s*(\d{2,5})x(\d{2,5})[^,]*,\s*(\d+(?:\.\d+)?)\s*fps")
_VID_LOOSE_RE = re.compile(r"Video:\s*([^,\s]+).*?(\d{2,5})x(\d{2,5})")
_FPS_RE = re.compile(r"(\d+(?:\.\d+)?)\s*fps")
_AUD_RE = re.compile(r"Audio:\s*([^,\s]+).*?(\d+)\s*Hz.*?(mono|stereo|(?:(\d+)\s*channels))", re.S)


def probe(path: str) -> Dict[str, object]:
    """Probe a media file via ``ffmpeg -i`` stderr parsing.

    Returns a dict with keys: duration (float seconds), width, height, fps,
    video_codec, audio_codec, sample_rate, channels, has_video, has_audio.
    Missing values are None. Raises MediaError if the file cannot be demuxed.
    """
    if not os.path.exists(path):
        raise MediaError(f"file not found: {path}")
    # `ffmpeg -i` without an output prints stream info and exits 1 - that is expected.
    proc = run([ffmpeg_exe(), "-hide_banner", "-i", path], check=False, timeout=60)
    text = (proc.stderr or b"").decode(errors="replace")
    if "Invalid data found" in text or "No such file" in text:
        raise MediaError(f"cannot probe {path}: invalid input")

    info: Dict[str, object] = {
        "duration": None,
        "width": None,
        "height": None,
        "fps": None,
        "video_codec": None,
        "audio_codec": None,
        "sample_rate": None,
        "channels": None,
        "has_video": False,
        "has_audio": False,
    }

    m = _DUR_RE.search(text)
    if m:
        h, mi, s, frac = m.groups()
        info["duration"] = int(h) * 3600 + int(mi) * 60 + int(s) + float("0." + frac)

    lines = text.splitlines()
    for line in lines:
        if "Video:" in line and not info["has_video"]:
            # skip attached pictures (cover art)
            if "mjpeg" in line and "Video:" in line and "Attached pic" in line:
                continue
            info["has_video"] = True
            mv = _VID_RE.search(line) or _VID_LOOSE_RE.search(line)
            if mv:
                info["video_codec"] = mv.group(1)
                info["width"] = int(mv.group(2))
                info["height"] = int(mv.group(3))
                if mv.re is _VID_RE:
                    info["fps"] = float(mv.group(4))
            if info["fps"] is None:
                mf = _FPS_RE.search(line)
                if mf:
                    info["fps"] = float(mf.group(1))
        elif "Audio:" in line and not info["has_audio"]:
            info["has_audio"] = True
            ma = _AUD_RE.search(line)
            if ma:
                info["audio_codec"] = ma.group(1)
                info["sample_rate"] = int(ma.group(2))
                if ma.group(3) == "mono":
                    info["channels"] = 1
                elif ma.group(3) == "stereo":
                    info["channels"] = 2
                elif ma.group(4):
                    info["channels"] = int(ma.group(4))

    if not info["has_video"] and not info["has_audio"]:
        raise MediaError(f"no streams found in {path}")
    return info


def probe_duration(path: str) -> float:
    """Duration in seconds (raises MediaError when unknown)."""
    d = probe(path).get("duration")
    if not d:
        raise MediaError(f"duration unknown for {path}")
    return float(d)


def make_preview_gif(mp4: str, out_gif: str, *, seconds: float = 6.0, width: int = 640,
                     fps: int = 12, start: float = 0.0) -> str:
    """Export a short GIF preview from an MP4 (palette-perfect, single pass).

    `start` skips the opening frames so the GIF's first frame is not a blank
    entrance-animation beat.
    """
    vf = (
        f"fps={fps},scale={width}:-2:flags=lanczos,"
        "split[s0][s1];[s0]palettegen=max_colors=128[p];[s1][p]paletteuse=dither=bayer:bayer_scale=5"
    )
    cmd = [ffmpeg_exe(), "-y", "-hide_banner", "-loglevel", "error"]
    if start > 0:
        cmd += ["-ss", f"{start}"]
    cmd += ["-t", f"{seconds}", "-i", mp4, "-vf", vf, "-loop", "0", out_gif]
    run(cmd, timeout=300)
    return out_gif
