"""Offline TTS (espeak-ng) - skipped cleanly if the optional dep is absent."""
import os
import wave

import pytest

from reelforge import tts


def test_available_returns_tuple():
    ok, why = tts.available()
    assert isinstance(ok, bool)
    assert isinstance(why, str)


@pytest.mark.skipif(not tts.available()[0],
                    reason="espeakng-loader not installed")
def test_synthesize_produces_speech(tmp_path):
    out = str(tmp_path / "speech.wav")
    result = tts.synthesize("Testing one two three.", out, voice="en-us", rate=165)
    assert result == out and os.path.exists(out)

    with wave.open(out, "rb") as w:
        frames = w.getnframes()
        rate = w.getframerate()
        raw = w.readframes(frames)
    dur = frames / rate
    assert 0.4 < dur < 15.0
    # not silence: peak amplitude of 16-bit PCM
    peak = max(abs(int.from_bytes(raw[i:i + 2], "little", signed=True))
               for i in range(0, len(raw), 2))
    assert peak > 1000


@pytest.mark.skipif(not tts.available()[0],
                    reason="espeakng-loader not installed")
def test_empty_text_raises():
    with pytest.raises(tts.TTSError):
        tts.synthesize("   ", "/tmp/never.wav")
