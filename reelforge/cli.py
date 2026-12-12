"""Command line interface: build / doctor / probe / tts / srt."""
from __future__ import annotations

import argparse
import json
import sys
from typing import List, Optional

from . import __version__
from .env import doctor as doctor_report
from .env import format_doctor
from .media import MediaError, probe
from .script_parser import ScriptError


def _parse_size(text: Optional[str]):
    if not text:
        return None
    try:
        w, h = text.lower().split("x")
        w, h = int(w), int(h)
        if w < 16 or h < 16 or w > 7680 or h > 7680:
            raise ValueError
        return (w, h)
    except Exception:
        raise SystemExit(f"invalid --size {text!r} (expected e.g. 1280x720)")


def _parse_aspects(values: Optional[List[str]]) -> List[str]:
    if not values:
        return ["16:9", "9:16"]
    out: List[str] = []
    for v in values:
        for part in v.split(","):
            part = part.strip()
            if part:
                out.append(part)
    return out


def _cmd_build(args) -> int:
    from .exporter import ASPECTS, build

    aspects = _parse_aspects(args.aspect)
    for a in aspects:
        if a not in ASPECTS and not args.size:
            raise SystemExit(
                f"unknown aspect {a!r} (valid: {', '.join(ASPECTS)}; "
                "or pass --size WxH)")

    def progress(tag: str, n: int, total: int) -> None:
        if args.quiet:
            return
        pct = 100.0 * n / total
        sys.stderr.write(f"\r  [{tag}] frame {n}/{total} ({pct:3.0f}%)")
        sys.stderr.flush()

    result = build(
        args.script,
        out_dir=args.out,
        aspects=aspects,
        tts=not args.no_tts,
        bgm=args.bgm,
        fps=args.fps,
        crf=args.crf,
        preset=args.preset,
        size=_parse_size(args.size),
        preview=not args.no_preview,
        subtitles=not args.no_subtitles,
        theme=args.theme,
        progress=progress,
        quiet=args.quiet,
    )
    if not args.quiet:
        sys.stderr.write("\n")
        print(result.summary())
    return 0


def _cmd_doctor(_args) -> int:
    print(format_doctor(doctor_report()))
    return 0


def _cmd_probe(args) -> int:
    info = probe(args.file)
    print(json.dumps(info, indent=2))
    return 0 if info.get("has_video") or info.get("has_audio") else 1


def _cmd_tts(args) -> int:
    from .tts import TTSError, available, synthesize

    ok, why = available()
    if not ok:
        print(f"tts unavailable: {why}", file=sys.stderr)
        return 1
    try:
        out = synthesize(args.text, args.out, voice=args.voice, rate=args.rate)
    except TTSError as exc:
        print(f"tts failed: {exc}", file=sys.stderr)
        return 1
    from .media import probe_duration

    print(f"{out}  ({probe_duration(out):.2f}s)")
    return 0


def _cmd_srt(args) -> int:
    from .timeline import build_timeline
    from .subtitles import save_srt

    # no TTS here: durations come from explicit/audio/estimated sources
    project = load_for_srt(args.script)
    timeline = build_timeline(project, tts=None)
    if not timeline.cues:
        print("no narration text found - nothing to subtitle", file=sys.stderr)
        return 1
    out = args.out or (args.script.rsplit(".", 1)[0] + ".srt")
    save_srt(timeline.cues, out)
    print(f"{out}  ({len(timeline.cues)} cues, {timeline.total:.1f}s)")
    return 0


def load_for_srt(path: str):
    from .script_parser import load_project

    return load_project(path)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="reelforge",
        description="Offline script-to-video studio (FFmpeg + Pillow + MoviePy). "
                    "No paid APIs, no GPU, no network at render time.",
    )
    p.add_argument("--version", action="version", version=f"reelforge {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="build MP4(s) from a script")
    b.add_argument("script", help="path to the script (.md)")
    b.add_argument("-o", "--out", default="out/reelforge", help="output directory")
    b.add_argument("--aspect", action="append", metavar="ASPECT",
                   help="16:9, 9:16, 1:1, 4:5 (repeatable; default: 16:9 + 9:16)")
    b.add_argument("--size", metavar="WxH", help="override output size (tests/previews)")
    b.add_argument("--no-tts", action="store_true",
                   help="skip offline TTS; estimate scene timing from words")
    b.add_argument("--bgm", help="background music file (ducked under narration)")
    b.add_argument("--fps", type=int, help="override frame rate")
    b.add_argument("--crf", type=int, default=20, help="x264 quality (lower=better)")
    b.add_argument("--preset", default="medium", choices=[
        "ultrafast", "superfast", "veryfast", "faster", "fast",
        "medium", "slow", "slower", "veryslow"], help="x264 speed/quality preset")
    b.add_argument("--theme", choices=["dark", "paper", "neon"],
                   help="override the script's theme")
    b.add_argument("--no-preview", action="store_true", help="skip the GIF preview")
    b.add_argument("--no-subtitles", action="store_true", help="disable burn-in")
    b.add_argument("--quiet", action="store_true")
    b.set_defaults(func=_cmd_build)

    d = sub.add_parser("doctor", help="report what this machine can do")
    d.set_defaults(func=_cmd_doctor)

    pr = sub.add_parser("probe", help="probe a media file (JSON)")
    pr.add_argument("file")
    pr.set_defaults(func=_cmd_probe)

    t = sub.add_parser("tts", help="synthesise speech with offline espeak-ng")
    t.add_argument("text")
    t.add_argument("-o", "--out", default="tts_out.wav")
    t.add_argument("--voice", default="en-us")
    t.add_argument("--rate", type=int, default=165, help="words per minute-ish")
    t.set_defaults(func=_cmd_tts)

    s = sub.add_parser("srt", help="generate subtitles from a script (no render)")
    s.add_argument("script")
    s.add_argument("-o", "--out", help="output .srt path")
    s.set_defaults(func=_cmd_srt)

    return p


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ScriptError, MediaError, FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\ninterrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
