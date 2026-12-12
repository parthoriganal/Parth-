"""Timeline: assign durations to scenes and synchronise audio + subtitles.

Timing rules (in priority order, per scene):
  1. measured duration of the scene's narration audio (TTS or provided file)
     -> scene gets audio duration + small lead/tail padding  (exact sync)
  2. explicit ``duration:`` in the script                   (authoritative)
  3. word-count estimate at ~150 wpm                        (honest estimate)

When the front matter declares a FULL narration track (``audio:``), all scene
durations are rescaled proportionally to word counts so they sum to the track's
measured length (no ASR - proportional alignment, documented as such).
"""
from __future__ import annotations

import bisect
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Tuple

from .media import probe_duration
from .script_parser import Project, Scene
from .subtitles import Cue, cues_for_text, load_srt

LEAD_IN = 0.15
TAIL = 0.30
MIN_EST = 1.8
MAX_EST = 30.0
WPM = 150.0

TTSFn = Optional[Callable[[str], Optional[str]]]


@dataclass
class Slot:
    scene: Scene
    start: float
    dur: float
    audio: Optional[str] = None

    @property
    def end(self) -> float:
        return self.start + self.dur


@dataclass
class Timeline:
    slots: List[Slot]
    total: float
    fps: int
    cues: List[Cue]
    title: str
    theme: str
    transition_duration: float
    full_audio: Optional[str] = None
    warnings: List[str] = field(default_factory=list)

    @property
    def starts(self) -> List[float]:
        return [s.start for s in self.slots]

    def at(self, t: float) -> Tuple[Slot, float]:
        """Slot covering time t and the local time within it (clamped)."""
        starts = self.starts
        i = bisect.bisect_right(starts, t) - 1
        i = max(0, min(i, len(self.slots) - 1))
        slot = self.slots[i]
        local = min(max(0.0, t - slot.start), slot.dur)
        return slot, local

    def boundaries(self) -> List[Tuple[float, str]]:
        """[(time, transition_type)] for every scene boundary (transition into next)."""
        out = []
        for i in range(1, len(self.slots)):
            out.append((self.slots[i].start, self.slots[i - 1].scene.transition))
        return out


def _estimate(words: int) -> float:
    return min(MAX_EST, max(MIN_EST, words / (WPM / 60.0) + 0.7))


def _measure_audio(path: str) -> float:
    return probe_duration(path)


def build_timeline(project: Project, tts: TTSFn = None,
                   log: Optional[Callable[[str], None]] = None) -> Timeline:
    """Turn a parsed Project into an audio-synced Timeline."""
    warnings: List[str] = []
    say = log or (lambda _m: None)

    # resolve declared media paths
    for s in project.scenes:
        if s.audio:
            resolved = project.resolve(s.audio)
            if resolved and not _exists(resolved):
                raise FileNotFoundError(f"scene '{s.title}': audio not found: {s.audio}")
            s.audio = resolved
    bgm = project.resolve(project.bgm)
    if project.bgm and bgm and not _exists(bgm):
        raise FileNotFoundError(f"bgm not found: {project.bgm}")
    project.bgm = bgm
    full_audio = project.resolve(project.audio) if project.audio else None
    if full_audio and not _exists(full_audio):
        raise FileNotFoundError(f"narration track not found: {project.audio}")
    srt_path = project.resolve(project.srt) if project.srt else None
    if srt_path and not _exists(srt_path):
        raise FileNotFoundError(f"srt not found: {project.srt}")

    # ---- 1. per-scene duration resolution
    slots: List[Slot] = []
    cursor = 0.0
    used_tts = False
    for scene in project.scenes:
        audio_path: Optional[str] = scene.audio
        dur: Optional[float] = None

        if audio_path:
            dur = _measure_audio(audio_path) + LEAD_IN + TAIL
        elif tts and scene.narration:
            made = tts(scene.narration)
            if made:
                audio_path = made
                used_tts = True
                dur = _measure_audio(audio_path) + LEAD_IN + TAIL
        if dur is None and scene.duration is not None:
            dur = float(scene.duration)
        if dur is None and scene.narration:
            dur = _estimate(scene.words)
        if dur is None:
            dur = 3.0  # visual-only scene

        slots.append(Slot(scene=scene, start=cursor, dur=dur, audio=audio_path))
        cursor += dur

    total = cursor

    # ---- 2. full-track proportional alignment
    if full_audio:
        track_dur = _measure_audio(full_audio)
        weights = []
        for slot in slots:
            w = slot.scene.words
            weights.append(w if w > 0 else max(1.0, slot.dur * 2.5))
        wsum = sum(weights) or 1.0
        raw = [track_dur * w / wsum for w in weights]
        # clamp absurdly short scenes, then renormalise exactly to track length
        for _ in range(6):
            fixed = [max(1.0, r) for r in raw]
            scale = track_dur / (sum(fixed) or 1.0)
            raw = [f * scale for f in fixed]
        cursor = 0.0
        for slot, d in zip(slots, raw):
            slot.start, slot.dur = cursor, d
            slot.audio = None      # the full track is muxed as-is
            cursor += d
        total = track_dur
        warnings.append(
            f"full narration track ({track_dur:.1f}s): scene boundaries aligned "
            "proportionally to word counts (no speech recognition used)"
        )
    if used_tts:
        say("tts: per-scene narration synthesised with espeak-ng")

    # ---- 3. subtitles
    if srt_path:
        cues = [c for c in load_srt(srt_path) if c.start <= total + 1.0]
        if cues and cues[-1].end > total:
            cues[-1].end = total
        warnings.append(f"subtitles loaded from {project.srt} ({len(cues)} cues)")
    else:
        cues = []
        for slot in slots:
            text = slot.scene.subtitle or slot.scene.narration
            if text:
                cues.extend(cues_for_text(text, slot.start, slot.end))
        cues.sort(key=lambda c: c.start)

    return Timeline(
        slots=slots,
        total=total,
        fps=int(project.fps),
        cues=cues,
        title=project.title,
        theme=project.theme,
        transition_duration=float(project.transition_duration),
        full_audio=full_audio,
        warnings=warnings,
    )


def _exists(p: Optional[str]) -> bool:
    import os

    return bool(p) and os.path.exists(p)
