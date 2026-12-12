"""ReelForge - an offline, script-to-video studio.

Pipeline:  script.md  ->  scenes  ->  timeline (audio-synced)  ->  frames
           (Pillow + motion engine)  ->  FFmpeg  ->  1080p MP4 (16:9 / 9:16)

Everything runs locally: no paid APIs, no cloud services, no GPU required.
Heavy imports (moviepy, numpy) are deferred so ``import reelforge`` stays cheap.
"""

__version__ = "1.0.0"

__all__ = ["__version__", "build", "load_project", "doctor"]


def build(script_path, **kwargs):
    """Build a video project. Thin wrapper around :func:`reelforge.exporter.build`."""
    from .exporter import build as _build

    return _build(script_path, **kwargs)


def load_project(script_path):
    """Parse a script file into a Project. See :mod:`reelforge.script_parser`."""
    from .script_parser import load_project as _load

    return _load(script_path)


def doctor():
    """Return an environment report dict (ffmpeg, fonts, TTS, deps)."""
    from .env import doctor as _doctor

    return _doctor()
