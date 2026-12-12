"""FFmpeg discovery + media probing."""
import os

import pytest

from reelforge.media import (MediaError, ffmpeg_exe, ffmpeg_version,
                             make_preview_gif, probe, probe_duration, run)


def test_ffmpeg_resolves():
    exe = ffmpeg_exe()
    assert os.path.exists(exe)
    assert "ffmpeg" in ffmpeg_version().lower()


def test_run_failure_raises(ff):
    with pytest.raises(MediaError):
        run([ff, "-i", "/nonexistent/file/xyz.mp4"], check=True, timeout=20)


def test_probe_generated_video(ff, tmp_path):
    out = str(tmp_path / "clip.mp4")
    run([
        ff, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", "testsrc=duration=1:size=320x240:rate=10",
        "-pix_fmt", "yuv420p", out,
    ], timeout=120)
    info = probe(out)
    assert info["has_video"] and not info["has_audio"]
    assert info["width"] == 320 and info["height"] == 240
    assert info["fps"] == pytest.approx(10, abs=0.01)
    assert info["duration"] == pytest.approx(1.0, abs=0.15)
    assert info["video_codec"] == "h264"


def test_probe_wav(wav_factory):
    path = wav_factory("probe.wav", seconds=0.75, amplitude=0.0)
    info = probe(path)
    assert info["has_audio"] and not info["has_video"]
    assert info["duration"] == pytest.approx(0.75, abs=0.05)
    assert info["sample_rate"] == 44100
    assert probe_duration(path) == pytest.approx(0.75, abs=0.05)


def test_probe_missing_file():
    with pytest.raises(MediaError):
        probe("/definitely/not/here.mp4")


def test_preview_gif(ff, tmp_path, wav_factory):
    mp4 = str(tmp_path / "p.mp4")
    run([
        ff, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", "testsrc=duration=3:size=320x240:rate=12",
        "-pix_fmt", "yuv420p", mp4,
    ], timeout=120)
    gif = make_preview_gif(mp4, str(tmp_path / "p.gif"), seconds=1.0, width=160, fps=8)
    with open(gif, "rb") as fh:
        assert fh.read(6) in (b"GIF89a", b"GIF87a")
    assert os.path.getsize(gif) > 500
