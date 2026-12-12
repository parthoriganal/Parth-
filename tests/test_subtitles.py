"""Subtitles: SRT roundtrip, cue timing, burn-in."""
import pytest
from PIL import Image

from reelforge.fonts import Fonts
from reelforge.subtitles import (MAX_CHARS, Cue, burn_subtitle, cues_for_text,
                                 format_srt, parse_srt)


def test_srt_roundtrip():
    cues = [
        Cue(0.0, 1.2, "Hello there"),
        Cue(1.2, 3.45, "Second line\ncan wrap"),
        Cue(3.45, 4.0, "Done."),
    ]
    text = format_srt(cues)
    back = parse_srt(text)
    assert len(back) == 3
    for a, b in zip(cues, back):
        assert a.start == pytest.approx(b.start, abs=0.001)
        assert a.end == pytest.approx(b.end, abs=0.001)
        assert a.text == b.text


def test_parse_srt_tolerates_crlf_and_dot_ms():
    raw = "1\r\n00:00:00.000 --> 00:00:01.500\r\nHi\r\n\r\n2\r\n00:00:01,500 --> 00:00:02,000\r\nYo\r\n"
    cues = parse_srt(raw)
    assert len(cues) == 2
    assert cues[0].end == pytest.approx(1.5)
    assert cues[1].text == "Yo"


def test_cues_cover_slot_exactly():
    text = ("one two three four five six seven eight nine ten eleven twelve "
            "thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty "
            "twentyone twentytwo twentythree twentyfour twentyfive")
    cues = cues_for_text(text, 2.0, 10.0)
    assert cues
    assert cues[0].start == pytest.approx(2.0)
    assert cues[-1].end == pytest.approx(10.0)
    # contiguous
    for a, b in zip(cues, cues[1:]):
        assert a.end == pytest.approx(b.start, abs=1e-6)
    for c in cues:
        assert len(c.text) <= MAX_CHARS + 40  # one long word may overflow slightly
        assert c.end > c.start


def test_cues_min_duration():
    text = "short slot text here with several words"
    cues = cues_for_text(text, 0.0, 6.0)
    assert all(c.end - c.start >= 0.5 for c in cues)


def test_active_word_progression():
    cues = cues_for_text("alpha beta gamma delta", 0.0, 4.0)
    cue = cues[0]
    assert cue.active_word(-0.1) == -1
    assert cue.active_word(0.1) == 0
    assert cue.active_word(3.9) == 3
    assert cue.active_word(4.0) == -1


def test_empty_text():
    assert cues_for_text("", 0.0, 5.0) == []
    assert cues_for_text("x", 5.0, 5.0) == []


def test_burn_changes_pixels():
    img1 = Image.new("RGB", (640, 360), (10, 10, 10))
    img2 = Image.new("RGB", (640, 360), (10, 10, 10))
    cue = Cue(0.0, 5.0, "Subtitle words appear here")
    fonts = Fonts()
    burn_subtitle(img2, cue, 1.0, fg=(255, 255, 255), accent=(0, 200, 255),
                  unit=360, fonts=fonts, margin=28)
    assert img1.tobytes() != img2.tobytes()


def test_burn_inactive_cue_noop():
    img1 = Image.new("RGB", (320, 180), (10, 10, 10))
    img2 = Image.new("RGB", (320, 180), (10, 10, 10))
    cue = Cue(10.0, 20.0, "later")
    burn_subtitle(img2, cue, 1.0, fg=(255, 255, 255), accent=(0, 200, 255),
                  unit=180, fonts=Fonts(), margin=20)
    assert img1.tobytes() == img2.tobytes()
