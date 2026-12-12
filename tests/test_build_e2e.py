"""End-to-end builds: script -> MP4 (small sizes fast, native 1080p included)."""
import os

import pytest

from reelforge.exporter import build, verify_output
from reelforge.media import probe, run


def _faststart_ok(path: str) -> bool:
    """+faststart puts moov before mdat."""
    with open(path, "rb") as fh:
        head = fh.read(4096)
    moov = head.find(b"moov")
    mdat = head.find(b"mdat")
    if moov == -1:
        return False
    return mdat == -1 or moov < mdat


def test_small_build_16x9_no_tts(tiny_script, tmp_path):
    result = build(
        tiny_script, out_dir=str(tmp_path / "out"),
        aspects=["16:9"], tts=False, preview=False, quiet=True,
        size=(640, 360),
    )
    assert "16x9" in result.outputs
    mp4 = result.outputs["16x9"]
    assert os.path.exists(mp4)
    assert _faststart_ok(mp4)

    info = verify_output(mp4, expect_w=640, expect_h=360,
                         expect_dur=result.duration, tol=0.4)
    assert info["ok"], info["problems"]
    assert info["video_codec"] == "h264"
    assert info["has_video"]
    assert not info["has_audio"]          # no narration, no bgm -> video only

    # sidecar subtitles match the timeline
    assert result.srt and os.path.exists(result.srt)
    from reelforge.subtitles import load_srt

    cues = load_srt(result.srt)
    assert cues
    assert cues[-1].end == pytest.approx(result.duration, abs=0.5)


def test_small_build_with_tts_has_audio(tiny_script, tmp_path):
    pytest.importorskip("espeakng_loader")
    result = build(
        tiny_script, out_dir=str(tmp_path / "out"),
        aspects=["9:16"], tts=True, preview=False, quiet=True,
        size=(360, 640),
    )
    mp4 = result.outputs["9x16"]
    info = verify_output(mp4, expect_w=360, expect_h=640,
                         expect_dur=result.duration, tol=0.5)
    assert info["ok"], info["problems"]
    assert info["has_audio"]
    assert info["audio_codec"] == "aac"
    assert info["sample_rate"] == 44100

    # the audio must contain actual speech (not digital silence)
    from reelforge.media import ffmpeg_exe

    proc = run([ffmpeg_exe(), "-hide_banner", "-i", mp4,
                "-af", "volumedetect", "-f", "null", "-"],
               check=False, timeout=120)
    err = proc.stderr.decode(errors="replace")
    assert "mean_volume" in err
    mean_line = [l for l in err.splitlines() if "mean_volume" in l][0]
    mean_db = float(mean_line.split("mean_volume:")[1].split("dB")[0])
    assert mean_db > -45, f"audio suspiciously quiet: {mean_db} dB"


def test_native_1080p_both_aspects(tiny_script, tmp_path):
    """Production presets: 1920x1080 and 1080x1920, with TTS audio."""
    pytest.importorskip("espeakng_loader")
    result = build(
        tiny_script, out_dir=str(tmp_path / "hd"),
        aspects=["16:9", "9:16"], tts=True, preview=False, quiet=True,
    )
    info169 = verify_output(result.outputs["16x9"], expect_w=1920, expect_h=1080,
                            expect_dur=result.duration, tol=0.5)
    info916 = verify_output(result.outputs["9x16"], expect_w=1080, expect_h=1920,
                            expect_dur=result.duration, tol=0.5)
    assert info169["ok"], info169["problems"]
    assert info916["ok"], info916["problems"]
    for info in (info169, info916):
        assert info["has_audio"] and info["audio_codec"] == "aac"
        assert info["fps"] == 24
        assert _faststart_ok(result.outputs["16x9"])
    # render speed sanity: at least ~2 fps on any CPU (catches pathological slowdowns)
    for tag, fps in result.render_fps.items():
        assert fps >= 2.0, f"{tag} rendered at only {fps:.1f} fps"


def test_full_track_and_external_srt(wav_factory, tmp_path):
    """Front matter audio: + srt: -> proportional sync, verbatim cues."""
    track = wav_factory("track.wav", seconds=3.0, amplitude=0.5)
    srt = tmp_path / "ext.srt"
    srt.write_text(
        "1\n00:00:00,000 --> 00:00:01,400\nExternal cue one\n\n"
        "2\n00:00:01,400 --> 00:00:03,000\nExternal cue two\n"
    )
    script = tmp_path / "full.md"
    script.write_text(f"""---
title: Full Track
audio: {track}
srt: {srt}
---

## One
narration: {" ".join(["alpha"] * 8)}

## Two
narration: {" ".join(["beta"] * 24)}
""")
    result = build(str(script), out_dir=str(tmp_path / "o"),
                   aspects=["16:9"], tts=False, preview=False, quiet=True,
                   size=(480, 270))
    assert result.duration == pytest.approx(3.0, abs=0.1)
    mp4 = result.outputs["16x9"]
    info = verify_output(mp4, expect_dur=3.0, tol=0.4)
    assert info["ok"], info["problems"]
    assert info["has_audio"]     # the full track is muxed + loudnormed

    from reelforge.subtitles import load_srt

    cues = load_srt(result.srt)
    assert [c.text for c in cues] == ["External cue one", "External cue two"]
    assert any("proportionally" in w for w in result.warnings)


def test_preview_gif(tiny_script, tmp_path):
    result = build(
        tiny_script, out_dir=str(tmp_path / "p"),
        aspects=["16:9"], tts=False, preview=True, quiet=True,
        size=(320, 180),
    )
    assert result.preview and os.path.exists(result.preview)
    with open(result.preview, "rb") as fh:
        assert fh.read(6) in (b"GIF89a", b"GIF87a")


def test_theme_override(tiny_script, tmp_path):
    result = build(
        tiny_script, out_dir=str(tmp_path / "t"),
        aspects=["16:9"], tts=False, preview=False, quiet=True,
        size=(320, 180), theme="paper",
    )
    # extract a frame and confirm it is a light background
    from reelforge.media import ffmpeg_exe, run

    frame = str(tmp_path / "f.png")
    run([ffmpeg_exe(), "-y", "-hide_banner", "-loglevel", "error",
         "-ss", "1", "-i", result.outputs["16x9"], "-frames:v", "1", frame],
        timeout=60)
    from PIL import Image

    px = Image.open(frame).getpixel((5, 170))
    assert sum(px) > 500, f"expected paper theme, got {px}"
