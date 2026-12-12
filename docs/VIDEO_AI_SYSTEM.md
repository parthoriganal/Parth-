# ReelForge — Offline AI-Powered Video Creation & Editing System

**Research + integration report, capability matrix and user guide**
Built for this repository on branch `arena/38f3d191-parth`. Everything below was
**executed and measured in this environment** — every ✅ has a passing test or a
measured artifact behind it; every ❌ states the exact blocking reason.

---

## 1. TL;DR — what works (all tested)

| Capability | Status | How it's implemented | Evidence |
|---|---|---|---|
| Script → video automation | ✅ | `reelforge build script.md` (Markdown → scenes → timeline → MP4) | `tests/test_build_e2e.py` (6 tests) |
| Scene creation (7 templates) | ✅ | title, bullets, quote, code, stats, compare, outro — Pillow renderers | `tests/test_scenes.py` (16 tests) |
| Typography | ✅ | Font autodetection (DejaVu/Roboto/Noto/Termux), auto-wrap, auto-fit, 3 themes (dark/paper/neon) | `tests/test_scenes.py::test_paper_theme_renders` |
| Transitions | ✅ | crossfade, slide, slide_up, wipe, zoom, dip — pure Pillow/numpy blends | `tests/test_transitions.py` (24 tests) |
| Subtitles (burn-in + sidecar) | ✅ | SRT generation/parse, styled captions, **active-word highlight** | `tests/test_subtitles.py` (7 tests) |
| Audio synchronization | ✅ | per-scene narration audio measured with FFmpeg → frame-exact scene durations; full-track mode = proportional word alignment | `tests/test_timeline.py` (12 tests) |
| 1080p export 16:9 | ✅ | 1920×1080, H.264 yuv420p, +faststart, AAC audio | `test_native_1080p_both_aspects` |
| 1080p export 9:16 | ✅ | 1080×1920 (Shorts/Reels/TikTok) | `test_native_1080p_both_aspects` |
| Offline TTS (narration) | ✅ | espeak-ng shared library via `espeakng-loader` (PyPI wheel — no system package, no network) | `tests/test_tts.py` |
| Background music + ducking | ✅ | FFmpeg `sidechaincompress` (music lowered under voice) + `loudnorm I=-16` (YouTube/Spotify target) | `tests/test_audio.py` (8 tests) |
| FFmpeg integration | ✅ | static binary from `imageio-ffmpeg` (PyPI), `$FFMPEG` override supported | `tests/test_media.py` |
| MoviePy integration | ✅ | narration track assembly via `CompositeAudioClip` (with pure-FFmpeg fallback, both tested) | `test_assemble_moviepy_places_clips` + `test_assemble_ffmpeg_places_clips` |
| GIF preview export | ✅ | palette-perfect GIF from the first seconds of the build | `test_preview_gif` |
| Whisper.cpp (ASR) | ❌ | see §3.3 — three independent blockers in this sandbox | verified, not claimed |
| OpenCut (web/desktop editor) | ❌ | see §3.4 — GUI editor, cannot run headless here | verified, not claimed |
| Motion Canvas (TS animation) | ❌ | see §3.5 — requires Chromium; capability reimplemented natively | verified, not claimed |
| GPU / Blender rendering | ❌ | not present, not required — CPU rendering is fast enough (measured §7) | — |

**Test suite: 130 tests, all passing** (`.venv/bin/python -m pytest tests/ -q`).

---

## 2. Environment reality check

The brief said *Python 3.9, 3.17 GB RAM, FFmpeg available, no GPU/Blender/Git/npm*.
Measured in this sandbox (`reelforge doctor`):

| Item | Brief | Measured | Action taken |
|---|---|---|---|
| Python | 3.9 | **3.11.2** (only 3.x installed) | code avoids all 3.10+ syntax (grep-verified: no `match`, no `X \| Y` unions); targets ≥3.9, tested on 3.11.2 |
| RAM | 3.17 GB | 3.85 GB | pipeline built for streaming — **peak process RSS measured at 62 MB** |
| FFmpeg | available | **not installed** | installed as a static binary via `pip install imageio-ffmpeg` (FFmpeg 9.0.2); `$FFMPEG` env override for system installs |
| GPU | none | none | CPU-only by design; no CUDA/OpenCL path claimed |
| Blender | none | none | not used (no 3D dependency anywhere) |
| Git / npm | none? | **both present** (git 2.39, node 22, npm 10) | the system does **not** depend on either at runtime — pure Python + FFmpeg |
| Network | paid APIs banned | only `github.com`, `pypi.org`, `registry.npmjs.org` reachable | zero network calls at render time; all deps from PyPI |

CMake, ffprobe, browsers, Rust toolchain: absent (reported by `reelforge doctor`).

---

## 3. Research: the five named tools — verified findings & integration verdicts

Metadata pulled live from the GitHub API (`api.github.com`) and the npm
registry on 2026-12-12; requirements read from each repository's own README.

### 3.1 FFmpeg — ✅ integrated (core engine)

* `FFmpeg/FFmpeg` — 69,280★, license NOASSERTION (FFmpeg's own LGPL/GPL mix), pushed 2026-12-12 (active).
* **Integration:** every encode/probe/mix runs through `reelforge/media.py`.
  Resolution order: `$FFMPEG` → `$FFMPEG_BINARY` → `PATH` → static binary bundled
  in the `imageio-ffmpeg` wheel (this sandbox has no system ffmpeg, so the wheel
  path is what actually runs — verified version `n9.0.2`).
* **Used for:** raw-RGB frame piping (`-f rawvideo` stdin → libx264), probing
  (`ffmpeg -i` stderr parsing — *no ffprobe needed*), narration assembly
  fallback (`adelay`+`amix`), music ducking (`sidechaincompress`),
  loudness (`loudnorm I=-16:TP=-1.5:LRA=11`), GIF palette export, TTS/bed WAV prep.

### 3.2 MoviePy — ✅ integrated (narration assembly)

* `Zulko/moviepy` — 15,304★, **MIT**, pushed 2026-08-26 (active), Python.
* **Integration:** `reelforge/audio.py::assemble_moviepy` builds the narration
  track with `AudioFileClip.with_start()` + `CompositeAudioClip` — each scene's
  voice clip is placed at its exact slot start (this *is* the audio sync step).
  Written out as 44.1 kHz WAV, then FFmpeg handles ducking/loudnorm/mux.
* **Honest boundary:** MoviePy is deliberately *not* used for frame compositing
  (its frame loop is ~5-10× slower than our direct Pillow pipeline on CPU-only
  boxes); a tested pure-FFmpeg fallback (`assemble_ffmpeg`) takes over if MoviePy
  ever fails, so a build never depends on a single library.

### 3.3 Whisper.cpp — ❌ not usable in this sandbox (three verified blockers)

* `ggml-org/whisper.cpp` — 56,097★, MIT, pushed 2026-12-11 (active).
* **Blocker 1 — build:** current Makefile shells out to `cmake`; `cmake` is not
  installed and `apt` cannot reach Debian mirrors from this sandbox. (Verified:
  `make build` → `make: cmake: No such file or directory`.)
* **Blocker 2 — prebuilt binaries:** release `b5907` ships
  `whisper-bin-ubuntu-x64.tar.gz`, but the asset redirects to
  `release-assets.githubusercontent.com`, which is **blocked** here
  (`curl: (35) SSL_ERROR_SYSCALL`).
* **Blocker 3 — models:** every GGML model lives on `huggingface.co`
  (`huggingface.co/ggerganov/whisper.cpp`), also unreachable — only
  github.com / pypi.org / registry.npmjs.org are open.
* **Consequence, stated honestly:** *no speech-to-text/ASR is claimed or
  shipped.* For scripted videos this matters less than it looks: subtitles are
  generated from the script text with deterministic timing (word-proportional
  inside each measured scene), which is **more accurate than ASR for scripted
  content**. If you have external captions, drop them in with `srt:` — they are
  used verbatim (tested).

### 3.4 OpenCut — ❌ incompatible with a headless sandbox (researched, not shipped)

* `OpenCut-app/OpenCut` — 100,326★, **MIT**, pushed 2026-09-24 (active).
* It is an *interactive editor*: a Next.js web app plus (since 2026) a GPUI
  desktop app (`apps/desktop`, Rust) and a Rust `crates/media` workspace that
  builds FFmpeg for its in-browser timeline (README + file tree verified on
  GitHub; the repo's own latest commit is `ci(media): add the workflow that
  builds FFmpeg for every platform`).
* **Blockers here:** no browser binary exists in the sandbox (checked:
  chromium/chrome/firefox all absent) so the web UI cannot render; no Rust
  toolchain for the desktop app; its editing/export happens in the user's
  browser (WebCodecs/ffmpeg.wasm) and cannot be driven from a CLI pipeline.
* **What we take from it instead:** the *workflow* OpenCut popularises —
  track-based timeline, per-clip transitions, caption track — exists in
  ReelForge as the machine-readable `timeline` + `srt` outputs, which you can
  also consume from any editor that imports SRT + MP4.

### 3.5 Motion Canvas — ❌ requires Chromium (capability reimplemented)

* `motion-canvas/motion-canvas` — 20,905★, **MIT**, pushed 2026-07-02 (active),
  TypeScript monorepo; npm package `@motion-canvas/core` **3.17.2** exists on
  the registry (verified with `npm view`).
* Rendering is canvas-in-browser: its own CI switched to Playwright (repo
  history verified) and local rendering uses a headless Chrome via Puppeteer.
  Chromium downloads come from `storage.googleapis.com` — unreachable here, and
  no browser is installed (verified).
* **What ReelForge ships instead (tested):** an equivalent *code-driven motion
  model* in `reelforge/motion.py` — time → eased-progress keyframes
  (`ease_out_cubic`, `smoothstep`, `out_back`, `out_elastic`, `stagger`,
  `count_up`, `fade_in`) consumed by every scene template. Same idea
  (animate by writing functions over time, not by dragging keyframes), zero
  browser dependency, deterministic and unit-tested
  (`tests/test_motion.py`).

---

## 4. Architecture

```
script.md ──parse──▶ Project{Scene*}
                        │
        ┌───────────────┼──────────────────────────────┐
        ▼               ▼                              ▼
   offline TTS     per-scene audio files         duration: / estimate
   (espeak-ng)     (probe with FFmpeg)            (150 wpm fallback)
        └───────────────┼──────────────────────────────┘
                        ▼
              Timeline (slot starts/durs, audio-synced)
              + subtitle cues (script-derived or external .srt)
                        │
        ┌───────────────┼────────────────────────┐
        ▼               ▼                        ▼
  audio.py         composer.py              subtitles.py
  MoviePy place    background + template     SRT sidecar +
  → FFmpeg mix     + transition blend +      burn-in with
  (duck+loudnorm)  chrome, streamed as       active-word
        │          raw RGB to FFmpeg stdin          │
        └───────────────┬────────────────────────────┘
                        ▼
        FFmpeg libx264 +faststart, AAC  →  <title>_16x9.mp4 (1920×1080)
                                           <title>_9x16.mp4 (1080×1920)
                                           <title>.srt  +  <title>_preview.gif
```

Design rules that make it fit this machine:

1. **Stream, never materialise** — frames go Pillow → stdin → x264. No PNG
   sequences, no intermediate MP4s. (Peak RSS: 62 MB.)
2. **Precompute layout, animate cheap** — wrapping/positions are computed once
   per scene (`scenes.get_plan`), per-frame work is draw calls only.
3. **One FFmpeg, many jobs** — encode, probe, mix, duck, loudnorm, GIF.
4. **Graceful degradation** — TTS unavailable → word-count timing (warned);
   MoviePy broken → FFmpeg assembler; no fonts → PIL bitmap (warned by doctor).

---

## 5. Quick start

```bash
# setup (once)
python3 -m venv .venv
.venv/bin/pip install -e ".[tts,dev]"

# environment report
.venv/bin/reelforge doctor

# build BOTH aspect ratios with TTS narration, subtitles, GIF preview
.venv/bin/reelforge build examples/demo.md -o out/demo

# with background music (ducked under the voice)
.venv/bin/reelforge build examples/demo.md -o out/demo --bgm music/bed.wav

# one aspect only, faster encode
.venv/bin/reelforge build examples/demo.md --aspect 9:16 --preset fast

# utilities
.venv/bin/reelforge probe out/demo/*.mp4        # JSON media info
.venv/bin/reelforge tts "hello" -o hello.wav    # offline speech
.venv/bin/reelforge srt examples/demo.md        # captions only, no render

# tests (130)
.venv/bin/python -m pytest tests/ -q
```

Python API:

```python
from reelforge import build
result = build("examples/demo.md", aspects=["16:9", "9:16"])
print(result.summary())   # paths, render fps, warnings
```

---

## 6. Script format

```markdown
---
title: My Video            # front matter (all optional)
theme: dark                # dark | paper | neon
fps: 24
bgm: assets/bed.mp3        # background music (ducked automatically)
audio: narration.wav       # FULL narration track -> proportional scene sync
srt: captions.srt          # externally timed subtitles (used verbatim)
transition_duration: 0.5   # overlap seconds for transitions
---

## Scene heading              # each '## ' starts a scene
visual: title                 # title|bullets|quote|code|stats|compare|outro
transition: crossfade         # none|crossfade|slide|slide_up|wipe|zoom|dip
label: KICKER TEXT            # small mono label top-left
narration: What the voice says (also drives subtitles).
duration: 4.5                 # optional; overrides estimation
audio: clips/scene1.wav       # optional; frame-exact sync for this scene
subtitle: fixed caption       # optional; replaces generated cue text
- bullet one                  # bullets (stats: "42 — label", compare: 2 items)
- bullet two
> quote text                  # quote template
​```python                    # code template (syntax-highlighted)
code here
​```
```

**Timing rules** (in priority order): measured scene audio → `duration:` →
150 wpm word estimate → 3 s default. With a full `audio:` track, all scene
durations are rescaled so they sum to the track length (proportional to word
counts — *no speech recognition is involved*, and the build says so in its
warnings).

---

## 7. Performance (measured on this box: 2 cores, no GPU)

| Resolution | Render speed | 37 s video (per aspect) |
|---|---|---|
| 480×270 | 179 fps | ~5 s |
| 1280×720 | 91 fps | ~10 s |
| **1920×1080** | **45 fps** | **~20 s** |
| **1080×1920** | **46 fps** | **~19 s** |

* Full demo build (7 scenes, 37.3 s, TTS narration + ducked music + **both**
  1080p aspects + GIF preview): **42.4 s wall clock**.
* Peak process memory: **62 MB** (of 3.85 GB available) — ffmpeg adds ~100 MB.
* Encode: libx264 `medium/CRF 20` default; `--preset ultrafast --crf 26` for
  drafts, `--preset slow --crf 18` for masters.

---

## 8. Honest limitations (read this)

1. **No ASR/transcription** — whisper.cpp cannot run here (§3.3). Narration
   must come from the script text, per-scene `audio:` files, or a full track.
2. **Full-track scene boundaries are proportional, not word-accurate** — without
   ASR we scale scene durations by word count. Subtitles from an external `srt:`
   are exact; generated ones are deterministic estimates. Per-scene `audio:`
   files give *frame-exact* sync and are the recommended production path.
3. **TTS quality is robotic** — espeak-ng is formant synthesis (open source,
   offline, instant). It exists to make the pipeline fully automatable; for
   shipped videos, record your own voice or use any offline TTS you like and
   pass the WAVs in.
4. **Templates are 7 fixed layouts** — not a general After Effects. The motion
   model and templates are code, so adding one is a ~60-line function
   (`reelforge/scenes.py`).
5. **Tested on Python 3.11.2 here** — the code contains no 3.10+ syntax
   (grep-verified) and declares `requires-python >=3.9`, but 3.9 itself is not
   installed in this sandbox, so it is *targeted*, not *executed*, on 3.9.
6. **Browser editors (OpenCut, Motion Canvas) are not shipped** — §3.4/§3.5
   document exactly why; their capabilities are covered natively instead.

---

## 9. Arena & Android (Termux) compatibility

* **Arena / headless Linux:** no display server needed anywhere — Pillow draws
  in memory, FFmpeg encodes headless. Works in this sandbox as-is.
* **Android (Termux):**
  * `pkg install ffmpeg python` gives a system ffmpeg — ReelForge picks it up
    from `PATH` (or set `FFMPEG=/data/data/com.termux/files/usr/bin/ffmpeg`).
  * Fonts: discovery checks `/system/fonts` (Roboto) and the Termux prefix
    before desktop paths; set `REELFORGE_FONT_DIR` to point at any TTF folder.
  * All dependencies are wheels from PyPI (pillow/numpy ship aarch64 wheels);
    `espeakng-loader` bundles its own data — no root, no apt.
  * Memory: 62 MB peak makes 3 GB devices comfortable.
* **No network at render time.** After `pip install`, every build runs offline.

## 10. Licenses

ReelForge's own code: MIT (see `pyproject.toml`).
Dependencies: Pillow (MIT-CMU), numpy (BSD-3), MoviePy (MIT),
imageio-ffmpeg (Apache-2.0? — binary is FFmpeg, LGPL/GPL build; *encoding
output with it does not impose anything on your videos*), espeak-ng via
espeakng-loader (GPL-3.0, **optional** extra — only used if you install the
`[tts]` extra; uninstalling it degrades to estimated timing, nothing else).

## 11. Repository map

```
reelforge/            the package (media, fonts, motion, themes, script_parser,
                      subtitles, timeline, transitions, scenes, composer,
                      tts, audio, exporter, env, cli)
tests/                130 pytest tests (unit + integration + e2e + CLI)
examples/demo.md      7-scene showcase script (all templates + captions)
docs/VIDEO_AI_SYSTEM.md   this file
out/                  build artifacts (gitignored): mp4 ×2, srt, gif, _tts/, _audio/
```
