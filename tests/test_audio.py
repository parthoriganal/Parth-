"""Audio: narration assembly (MoviePy + FFmpeg fallback) and mixing."""
import os

import pytest

from reelforge.audio import (assemble_ffmpeg, assemble_moviepy,
                             assemble_narration, mix)
from reelforge.media import MediaError, probe, probe_duration
from reelforge.timeline import Slot
from reelforge.script_parser import Scene


def _slots(*specs):
    """specs: (wav_path, start, dur)"""
    out = []
    for i, (path, start, dur) in enumerate(specs):
        s = Scene(index=i, title=f"s{i}", narration="x")
        out.append(Slot(scene=s, start=start, dur=dur, audio=path))
    return out


def test_assemble_moviepy_places_clips(wav_factory, tmp_path):
    a = wav_factory("a.wav", seconds=0.5, amplitude=0.5)
    b = wav_factory("b.wav", seconds=0.4, amplitude=0.5)
    slots = _slots((a, 0.0, 1.0), (b, 1.0, 1.0))
    out = str(tmp_path / "narr_moviepy.wav")
    path = assemble_moviepy([(s.audio, s.start) for s in slots], 2.0, out)
    info = probe(path)
    assert info["has_audio"]
    assert info["duration"] == pytest.approx(2.0, abs=0.3)
    assert info["sample_rate"] == 44100


def test_assemble_ffmpeg_places_clips(wav_factory, tmp_path):
    a = wav_factory("a2.wav", seconds=0.5, amplitude=0.5)
    b = wav_factory("b2.wav", seconds=0.4, amplitude=0.5)
    slots = _slots((a, 0.0, 1.0), (b, 1.0, 1.0))
    out = str(tmp_path / "narr_ffmpeg.wav")
    path = assemble_ffmpeg([(s.audio, s.start) for s in slots], 2.0, out)
    info = probe(path)
    assert info["has_audio"]
    assert info["duration"] == pytest.approx(2.0, abs=0.3)


def test_assemble_auto_picks_engine(wav_factory, tmp_path):
    a = wav_factory("a3.wav", seconds=0.6, amplitude=0.5)
    slots = _slots((a, 0.0, 1.5))
    out = assemble_narration(slots, 1.5, str(tmp_path), engine="auto")
    assert out and os.path.exists(out)
    assert probe_duration(out) == pytest.approx(1.5, abs=0.3)


def test_assemble_no_clips_returns_none(tmp_path):
    slots = _slots()
    assert assemble_narration(slots, 2.0, str(tmp_path)) is None


def test_mix_narration_only(wav_factory, tmp_path):
    narr = wav_factory("n.wav", seconds=1.5, amplitude=0.6)
    out = str(tmp_path / "mix1.wav")
    path = mix(narr, None, 1.5, out)
    info = probe(path)
    assert info["has_audio"]
    assert info["duration"] == pytest.approx(1.5, abs=0.3)


def test_mix_with_bgm_ducks(wav_factory, tmp_path):
    narr = wav_factory("n2.wav", seconds=2.0, amplitude=0.7, freq=440)
    bgm = wav_factory("bgm.wav", seconds=0.5, amplitude=0.5, freq=220)
    out = str(tmp_path / "mix2.wav")
    path = mix(narr, bgm, 2.0, out)
    info = probe(path)
    assert info["has_audio"]
    assert info["duration"] == pytest.approx(2.0, abs=0.35)
    assert info["sample_rate"] == 44100
    assert info["channels"] == 2


def test_mix_bgm_only(wav_factory, tmp_path):
    bgm = wav_factory("bgm2.wav", seconds=0.8, amplitude=0.5)
    out = str(tmp_path / "mix3.wav")
    path = mix(None, bgm, 2.5, out)
    info = probe(path)
    assert info["duration"] == pytest.approx(2.5, abs=0.35)


def test_mix_requires_input(tmp_path):
    with pytest.raises(MediaError):
        mix(None, None, 1.0, str(tmp_path / "x.wav"))
