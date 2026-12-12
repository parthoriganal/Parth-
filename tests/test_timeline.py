"""Timeline: duration resolution, audio sync, proportional full-track mode."""
import os

import pytest

from reelforge.script_parser import parse_project
from reelforge.timeline import (LEAD_IN, TAIL, build_timeline)


def test_audio_driven_duration(wav_factory):
    wav = wav_factory("scene.wav", seconds=0.8, amplitude=0.3)
    p = parse_project(f"## A\nnarration: hi there\naudio: {wav}\n")
    tl = build_timeline(p)
    slot = tl.slots[0]
    assert slot.audio == wav
    assert slot.dur == pytest.approx(0.8 + LEAD_IN + TAIL, abs=0.05)
    assert tl.total == pytest.approx(slot.dur, abs=1e-9)


def test_explicit_duration():
    p = parse_project("## A\nduration: 2.5\n## B\nduration: 1.5\n")
    tl = build_timeline(p)
    assert [s.dur for s in tl.slots] == [2.5, 1.5]
    assert tl.slots[1].start == pytest.approx(2.5)
    assert tl.total == pytest.approx(4.0)


def test_word_estimate():
    narration = " ".join(["word"] * 25)  # 25 words -> 25/2.5 + 0.7 = 10.7s
    p = parse_project(f"## A\nnarration: {narration}\n")
    tl = build_timeline(p)
    assert tl.slots[0].dur == pytest.approx(10.7, abs=0.1)


def test_default_duration_visual_only():
    p = parse_project("## A\n- only a bullet\n")
    tl = build_timeline(p)
    assert tl.slots[0].dur == 3.0


def test_tts_callable_used(wav_factory):
    wav = wav_factory("tts.wav", seconds=1.25, amplitude=0.5)
    calls = []

    def tts(text):
        calls.append(text)
        return wav

    p = parse_project("## A\nnarration: speak this\n")
    tl = build_timeline(p, tts=tts)
    assert calls == ["speak this"]
    assert tl.slots[0].audio == wav
    assert tl.slots[0].dur == pytest.approx(1.25 + LEAD_IN + TAIL, abs=0.05)


def test_tts_failure_falls_back_to_estimate():
    def tts(text):
        return None

    p = parse_project("## A\nnarration: one two three four five\n")
    tl = build_timeline(p, tts=tts)
    assert tl.slots[0].audio is None
    assert tl.slots[0].dur == pytest.approx(5 / 2.5 + 0.7, abs=0.1)


def test_full_track_proportional_alignment(wav_factory):
    track = wav_factory("full.wav", seconds=4.0, amplitude=0.4)
    script = (
        f"---\naudio: {track}\n---\n"
        "## One\nnarration: " + " ".join(["a"] * 10) + "\n"
        "## Two\nnarration: " + " ".join(["b"] * 30) + "\n"
    )
    p = parse_project(script)
    tl = build_timeline(p)
    assert tl.full_audio == track
    assert tl.total == pytest.approx(4.0, abs=0.05)
    assert sum(s.dur for s in tl.slots) == pytest.approx(4.0, abs=0.05)
    # 10 vs 30 words -> roughly 1:3 split
    ratio = tl.slots[1].dur / tl.slots[0].dur
    assert 2.5 < ratio < 3.5
    # scenes no longer carry individual audio (full track is muxed as-is)
    assert all(s.audio is None for s in tl.slots)
    assert any("proportionally" in w for w in tl.warnings)


def test_external_srt(wav_factory, tmp_path):
    srt = tmp_path / "in.srt"
    srt.write_text("1\n00:00:00,000 --> 00:00:01,000\nHello\n")
    p = parse_project(f"---\nsrt: {srt}\n---\n## A\nnarration: hello world\n")
    tl = build_timeline(p)
    assert len(tl.cues) == 1
    assert tl.cues[0].text == "Hello"
    assert any("loaded from" in w for w in tl.warnings)


def test_cues_generated_without_srt():
    p = parse_project("## A\nnarration: one two three four five\n")
    tl = build_timeline(p)
    assert tl.cues
    assert tl.cues[0].start == pytest.approx(0.0)
    assert tl.cues[-1].end == pytest.approx(tl.total, abs=0.01)


def test_at_lookup_and_boundaries():
    p = parse_project(
        "## A\nduration: 2\ntransition: wipe\n"
        "## B\nduration: 2\ntransition: dip\n"
        "## C\nduration: 2\n"
    )
    tl = build_timeline(p)
    slot, local = tl.at(0.5)
    assert slot.scene.title == "A" and local == pytest.approx(0.5)
    slot, local = tl.at(2.4)
    assert slot.scene.title == "B" and local == pytest.approx(0.4)
    slot, local = tl.at(99.0)
    assert slot.scene.title == "C" and local == pytest.approx(2.0)  # clamped
    bounds = tl.boundaries()
    assert [b[1] for b in bounds] == ["wipe", "dip"]
    assert bounds[0][0] == pytest.approx(2.0)


def test_missing_audio_file_raises():
    p = parse_project("## A\naudio: /no/such/file.wav\n")
    with pytest.raises(FileNotFoundError):
        build_timeline(p)


def test_missing_bgm_raises():
    p = parse_project("---\nbgm: /no/such/bgm.mp3\n---\n## A\nduration: 1\n")
    with pytest.raises(FileNotFoundError):
        build_timeline(p)


def test_subtitle_override():
    p = parse_project("## A\nduration: 3\nsubtitle: fixed caption\n")
    tl = build_timeline(p)
    assert len(tl.cues) == 1
    assert tl.cues[0].text == "fixed caption"
    assert tl.cues[0].end == pytest.approx(3.0)
