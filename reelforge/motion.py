"""Easing curves and keyframe-style helpers.

Inspired by Motion Canvas' animation model (time -> eased progress), implemented
as pure functions so every frame is deterministic and testable without a browser.
All functions accept/return floats clamped to sane ranges.
"""
from __future__ import annotations

from typing import Callable, Sequence, Tuple, Union

Number = Union[int, float]
Color = Tuple[int, ...]


def clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else 1.0 if x > 1.0 else float(x)


def linear(t: float) -> float:
    return clamp01(t)


def smoothstep(t: float) -> float:
    t = clamp01(t)
    return t * t * (3.0 - 2.0 * t)


def ease_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 1.0 - (1.0 - t) ** 3


def ease_in_cubic(t: float) -> float:
    t = clamp01(t)
    return t ** 3


def ease_in_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 4.0 * t * t * t if t < 0.5 else 1.0 - (-2.0 * t + 2.0) ** 3 / 2.0


def ease_out_back(t: float, overshoot: float = 1.70158) -> float:
    t = clamp01(t)
    c3 = overshoot + 1.0
    return 1.0 + c3 * (t - 1.0) ** 3 + overshoot * (t - 1.0) ** 2


def ease_out_elastic(t: float) -> float:
    """Damped spring settle; clamped at both ends (no hard snaps)."""
    t = clamp01(t)
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    import math

    return 1.0 - math.cos(t * math.pi * 3.5) * (1.0 - t) * 0.4 - (1.0 - t) * 0.6


EASINGS: dict = {
    "linear": linear,
    "smooth": smoothstep,
    "out_cubic": ease_out_cubic,
    "in_cubic": ease_in_cubic,
    "in_out_cubic": ease_in_out_cubic,
    "out_back": ease_out_back,
    "out_elastic": ease_out_elastic,
}


def seg(t: float, start: float, dur: float, ease: Callable[[float], float] = smoothstep) -> float:
    """Progress of a segment [start, start+dur] on a timeline, eased, clamped 0..1."""
    if dur <= 0:
        return 1.0 if t >= start else 0.0
    return ease((t - start) / dur)


def fade_in(t: float, start: float = 0.0, dur: float = 0.4,
            ease: Callable[[float], float] = ease_out_cubic) -> float:
    """0 -> 1 opacity factor."""
    return seg(t, start, dur, ease)


def stagger(i: int, t: float, step: float = 0.14, dur: float = 0.45,
            ease: Callable[[float], float] = ease_out_cubic) -> float:
    """Entrance progress for item `i` of a list."""
    return seg(t, i * step, dur, ease)


def lerp(a: Number, b: Number, t: float) -> float:
    return a + (b - a) * clamp01(t)


def mix(color_a: Sequence[Number], color_b: Sequence[Number], t: float) -> Color:
    """Linear interpolation between two RGB(A) tuples - cheap 'fade' on solid art."""
    t = clamp01(t)
    return tuple(int(round(a + (b - a) * t)) for a, b in zip(color_a, color_b))  # type: ignore[return-value]


def count_up(target: float, t: float, start: float = 0.0, dur: float = 0.9,
             ease: Callable[[float], float] = ease_out_cubic) -> float:
    """Animated counter value from 0 to target."""
    return target * seg(t, start, dur, ease)


def fmt_num(value: float) -> str:
    """Human formatting for counters: 1234567 -> '1,234,567', 4.20 -> '4.2'."""
    if abs(value - round(value)) < 0.5 * (10 ** -max(0, 0)):
        iv = int(round(value))
        if abs(iv) >= 1000:
            return f"{iv:,}"
        return str(iv)
    return f"{value:,.1f}"
