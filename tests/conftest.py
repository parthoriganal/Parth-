import os
import sys
import wave

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from reelforge.media import ffmpeg_exe, run  # noqa: E402


@pytest.fixture(scope="session")
def ff():
    return ffmpeg_exe()


@pytest.fixture
def wav_factory(tmp_path):
    """Write a PCM wav: silence or sine, `seconds` long, 44.1k mono."""
    import math
    import struct

    def make(name: str, seconds: float = 0.5, freq: float = 440.0,
             amplitude: float = 0.4) -> str:
        path = str(tmp_path / name)
        sr = 44100
        n = int(sr * seconds)
        with wave.open(path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(sr)
            frames = bytearray()
            for i in range(n):
                if amplitude > 0:
                    v = int(amplitude * 32767 * math.sin(2 * math.pi * freq * i / sr))
                else:
                    v = 0
                frames += struct.pack("<h", v)
            w.writeframes(bytes(frames))
        return path

    return make


@pytest.fixture
def tiny_script(tmp_path):
    """A small 4-scene script covering title/bullets/stats/outro."""
    text = """---
title: Tiny Test
theme: dark
fps: 24
transition_duration: 0.4
---

## Opening
visual: title
label: test label
narration: Hello from the tiny test script.

## Points
visual: bullets
narration: These are the points being made here.
- first point
- second point

## Numbers
visual: stats
narration: Look at these numbers go.
- 42 — answers
- 7 — templates

## Done
visual: outro
narration: That is the end of the test.
"""
    path = tmp_path / "tiny.md"
    path.write_text(text)
    return str(path)
