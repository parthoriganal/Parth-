"""Easing / keyframe helpers."""
import pytest

from reelforge.motion import (EASINGS, clamp01, count_up, ease_in_out_cubic,
                              ease_out_cubic, fade_in, fmt_num, lerp, mix,
                              seg, smoothstep, stagger)


@pytest.mark.parametrize("name", list(EASINGS))
def test_easing_boundaries(name):
    fn = EASINGS[name]
    assert fn(0.0) == pytest.approx(0.0, abs=1e-6)
    assert fn(1.0) == pytest.approx(1.0, abs=1e-6)


@pytest.mark.parametrize("name", ["linear", "smooth", "out_cubic", "in_out_cubic"])
def test_easing_monotonic(name):
    fn = EASINGS[name]
    vals = [fn(i / 50) for i in range(51)]
    assert all(b >= a - 1e-9 for a, b in zip(vals, vals[1:]))


def test_clamp01():
    assert clamp01(-3) == 0.0
    assert clamp01(0.42) == 0.42
    assert clamp01(9) == 1.0


def test_seg_timing():
    assert seg(0.0, 1.0, 0.5) == 0.0
    assert seg(0.9, 1.0, 0.5) == 0.0
    assert seg(1.5, 1.0, 0.5) == pytest.approx(1.0, abs=1e-9)
    mid = seg(1.25, 1.0, 0.5)
    assert 0.0 < mid < 1.0


def test_zero_duration_seg():
    assert seg(0.5, 1.0, 0.0) == 0.0
    assert seg(1.5, 1.0, 0.0) == 1.0


def test_fade_in_and_stagger():
    assert fade_in(-1.0) == 0.0
    assert fade_in(99.0) == 1.0
    assert stagger(2, 0.0) == 0.0
    assert stagger(0, 9.0) == 1.0
    assert stagger(2, 9.0) > stagger(0, 0.1) - 1  # sanity


def test_count_up():
    assert count_up(100, -5) == 0.0
    assert count_up(100, 99) == pytest.approx(100.0)
    assert 0 < count_up(100, 0.5, 0.0, 1.0) < 100


def test_lerp_mix():
    assert lerp(0, 10, 0.5) == 5
    assert mix((0, 0, 0), (100, 50, 0), 0.5) == (50, 25, 0)
    assert mix((10, 20, 30), (10, 20, 30), 0.7) == (10, 20, 30)


def test_fmt_num():
    assert fmt_num(1234567) == "1,234,567"
    assert fmt_num(42) == "42"


def test_ease_in_out_symmetry():
    assert ease_in_out_cubic(0.25) == pytest.approx(1 - ease_in_out_cubic(0.75), abs=1e-9)
    assert ease_out_cubic(0.5) == pytest.approx(0.875)   # 1 - (1-t)^3
    assert smoothstep(0.5) == pytest.approx(0.5)
