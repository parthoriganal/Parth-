"""Transitions: pure blend functions."""
import pytest
from PIL import Image

from reelforge.transitions import (IMPLEMENTATIONS, TRANSITIONS, blend,
                                   window_duration)


@pytest.fixture
def a():
    img = Image.new("RGB", (160, 90), (30, 30, 30))
    return img


@pytest.fixture
def b():
    img = Image.new("RGB", (160, 90), (220, 120, 40))
    return img


@pytest.mark.parametrize("name", list(TRANSITIONS))
def test_start_is_a(name, a, b):
    out = blend(name, a, b, 0.0)
    assert out.size == a.size
    if name != "none":
        # first frame ≈ outgoing frame
        assert out.tobytes() == a.tobytes()


@pytest.mark.parametrize("name", [n for n in TRANSITIONS if n != "none"])
def test_end_is_b(name, a, b):
    out = blend(name, a, b, 1.0)
    assert out.size == a.size
    assert out.tobytes() == b.tobytes()


@pytest.mark.parametrize("name", [n for n in TRANSITIONS if n != "none"])
def test_mid_differs_from_both(name, a, b):
    out = blend(name, a, b, 0.5)
    assert out.tobytes() != a.tobytes()
    assert out.tobytes() != b.tobytes()


def test_none_transition_is_hard_cut(a, b):
    assert blend("none", a, b, 0.4).tobytes() == a.tobytes()
    assert blend("none", a, b, 1.0).tobytes() == b.tobytes()


def test_all_types_registered():
    assert set(TRANSITIONS) == set(IMPLEMENTATIONS)


def test_window_duration():
    assert window_duration("none", 0.5) == 0.0
    assert window_duration("crossfade", 0.6) == 0.6
    assert window_duration("wipe", 0.0) == 0.0
    with pytest.raises(KeyError):
        window_duration("warp", 0.5)


def test_unknown_blend_raises(a, b):
    with pytest.raises(KeyError):
        blend("warp", a, b, 0.5)


def test_progress_clamped(a, b):
    out = blend("crossfade", a, b, 7.5)
    assert out.tobytes() == b.tobytes()
    out = blend("crossfade", a, b, -2.0)
    assert out.tobytes() == a.tobytes()
