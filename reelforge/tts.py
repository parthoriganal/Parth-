"""Offline text-to-speech via the espeak-ng shared library.

The ``espeakng-loader`` wheel bundles espeak-ng's data files and library, so
this works without system packages, network access or a GPU. Quality is
robotic (formant synthesis) - it exists to drive the *audio-sync* pipeline and
quick drafts; for production voice-over, record your own narration and point
scenes at it with ``audio:`` (per scene) or ``audio:`` in front matter (full
track).

API:
    available() -> (bool, reason)
    synthesize(text, out_path, voice="en-us", rate=165) -> out_path
"""
from __future__ import annotations

import ctypes
import os
import threading
import wave
from typing import Optional, Tuple

AUDIO_OUTPUT_SYNCHRONOUS = 1
ESPEAKCHARS_UTF8 = 0x08
PARAM_RATE = 1


class TTSError(RuntimeError):
    """Raised when espeak-ng cannot be loaded or synthesis fails."""


_state = {"lib": None, "rate": 0, "callback": None, "error": None}
_lock = threading.Lock()


def _load() -> bool:
    if _state["lib"] is not None:
        return True
    if _state["error"] is not None:
        return False
    try:
        import espeakng_loader as el

        lib = el.load_library()
        data_path = el.get_data_path()

        chunks = []
        CALLBACK = ctypes.CFUNCTYPE(
            None, ctypes.POINTER(ctypes.c_short), ctypes.c_int, ctypes.c_void_p
        )

        def _cb(samples, count, _user):
            # raw little-endian PCM bytes straight out of espeak's buffer
            chunks.append(ctypes.string_at(samples, int(count) * 2))

        cb_ref = CALLBACK(_cb)
        lib.espeak_SetSynthCallback(cb_ref)

        rate = int(lib.espeak_Initialize(AUDIO_OUTPUT_SYNCHRONOUS, 0,
                                         data_path.encode("utf-8"), 0))
        if rate == 0:
            parent = os.path.dirname(data_path)
            rate = int(lib.espeak_Initialize(AUDIO_OUTPUT_SYNCHRONOUS, 0,
                                             parent.encode("utf-8"), 0))
        if rate == 0:
            raise TTSError("espeak_Initialize returned 0 (data path not found)")

        _state.update(lib=lib, rate=rate, callback=cb_ref, chunks=chunks,
                      data_path=data_path)
        return True
    except ImportError:
        _state["error"] = "espeakng-loader is not installed (pip install espeakng-loader)"
        return False
    except Exception as exc:  # pragma: no cover - defensive
        _state["error"] = f"espeak-ng failed to load: {exc}"
        return False


def available() -> Tuple[bool, str]:
    """(ok, reason)."""
    ok = _load()
    return ok, ("" if ok else str(_state.get("error") or "unknown error"))


def synthesize(text: str, out_path: str, voice: str = "en-us",
               rate: int = 165) -> str:
    """Speak `text` into a 16-bit mono WAV at the engine's native rate."""
    text = " ".join((text or "").split())
    if not text:
        raise TTSError("cannot synthesise empty text")
    if not _load():
        raise TTSError(str(_state.get("error") or "espeak-ng unavailable"))

    with _lock:
        lib = _state["lib"]
        chunks = _state["chunks"]
        chunks.clear()
        lib.espeak_SetParameter(PARAM_RATE, int(rate), 0)
        # voice by language tag, then by name, then engine default
        for name in (voice.encode("utf-8"), b"english", b"default"):
            if lib.espeak_SetVoiceByName(name) == 0:
                break
        data = text.encode("utf-8")
        rc = lib.espeak_Synth(data, len(data) + 1, 0, 0, 0, ESPEAKCHARS_UTF8,
                              None, 0)
        if rc != 0:
            raise TTSError(f"espeak_Synth failed rc={rc}")
        lib.espeak_Synchronize()
        pcm = b"".join(chunks)

    if not pcm:
        raise TTSError("espeak produced no audio samples")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    with wave.open(out_path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(_state["rate"])
        w.writeframes(pcm)
    return out_path


def close() -> None:
    """Release the engine (process exit does this anyway)."""
    with _lock:
        lib = _state.get("lib")
        if lib is not None:
            try:
                lib.espeak_Terminate()
            except Exception:
                pass
        _state.update(lib=None, rate=0, chunks=None)
