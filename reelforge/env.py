"""Environment report - what this machine can actually do (honest doctor)."""
from __future__ import annotations

import os
import platform
import shutil
import sys
from typing import Dict


def _mem_total_gb() -> float:
    try:
        with open("/proc/meminfo") as fh:
            for line in fh:
                if line.startswith("MemTotal:"):
                    return int(line.split()[1]) / (1024 * 1024)
    except Exception:
        pass
    return 0.0


def doctor() -> Dict[str, object]:
    """Collect a machine-readable environment report."""
    from . import __version__

    report: Dict[str, object] = {
        "reelforge": __version__,
        "python": sys.version.split()[0],
        "python_ok_3_9": sys.version_info >= (3, 9),
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "ram_gb": round(_mem_total_gb(), 2),
        "gpu": False,  # ReelForge is CPU-only by design
    }

    # ffmpeg
    try:
        from .media import ffmpeg_exe, ffmpeg_version

        report["ffmpeg"] = ffmpeg_exe()
        report["ffmpeg_version"] = ffmpeg_version()
    except Exception as exc:
        report["ffmpeg"] = None
        report["ffmpeg_error"] = str(exc)

    # fonts
    try:
        from .fonts import load_fontset

        fs = load_fontset()
        report["fonts_dir"] = fs.dir
        report["fonts_default_fallback"] = fs.is_default
    except Exception as exc:
        report["fonts_error"] = str(exc)

    # offline TTS
    try:
        from . import tts

        ok, why = tts.available()
        report["tts_espeak"] = ok
        if not ok:
            report["tts_reason"] = why
    except Exception as exc:
        report["tts_espeak"] = False
        report["tts_reason"] = str(exc)

    # python deps
    deps = {}
    for mod, name in (("PIL", "pillow"), ("numpy", "numpy"),
                      ("moviepy", "moviepy"), ("imageio_ffmpeg", "imageio-ffmpeg")):
        try:
            m = __import__(mod)
            deps[name] = getattr(m, "__version__", "?")
        except Exception:
            deps[name] = None
    report["deps"] = deps

    # optional tooling present on the box (research-verified availability)
    report["tools"] = {
        "git": bool(shutil.which("git")),
        "node": bool(shutil.which("node")),
        "npm": bool(shutil.which("npm")),
        "cmake": bool(shutil.which("cmake")),
        "blender": bool(shutil.which("blender")),
        "ffprobe": bool(shutil.which("ffprobe")),
    }
    return report


def format_doctor(report: Dict[str, object]) -> str:
    lines = [
        f"ReelForge {report['reelforge']}  -  environment doctor",
        "-" * 56,
        f"  python      : {report['python']}  (target: >= 3.9  "
        f"{'OK' if report['python_ok_3_9'] else 'TOO OLD'})",
        f"  platform    : {report['platform']}",
        f"  cpus / ram  : {report['cpu_count']} cores / {report['ram_gb']} GB "
        f"(GPU: not used - CPU rendering by design)",
    ]
    if report.get("ffmpeg"):
        lines.append(f"  ffmpeg      : {report.get('ffmpeg_version') or 'found'}")
        lines.append(f"                {report['ffmpeg']}")
    else:
        lines.append(f"  ffmpeg      : MISSING - {report.get('ffmpeg_error')}")
    fonts_dir = report.get("fonts_dir")
    if fonts_dir:
        lines.append(f"  fonts       : {fonts_dir}")
    elif report.get("fonts_default_fallback"):
        lines.append("  fonts       : none found - PIL bitmap fallback (install fonts-dejavu)")
    if report.get("tts_espeak"):
        lines.append("  tts         : espeak-ng ready (offline, robotic but real)")
    else:
        lines.append(f"  tts         : unavailable - {report.get('tts_reason')}")
    deps = report.get("deps") or {}
    dep_str = ", ".join(f"{k}={v or 'MISSING'}" for k, v in deps.items())
    lines.append(f"  deps        : {dep_str}")
    tools = report.get("tools") or {}
    present = ", ".join(k for k, v in tools.items() if v) or "none"
    missing = ", ".join(k for k, v in tools.items() if not v) or "none"
    lines.append(f"  tools present: {present}")
    lines.append(f"  tools missing: {missing}")
    lines.append("-" * 56)
    return "\n".join(lines)
