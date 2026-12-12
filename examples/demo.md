---
title: ReelForge Demo
theme: dark
fps: 24
transition_duration: 0.5
---

## ReelForge
visual: title
label: offline video studio
narration: This is ReelForge. A complete video studio that runs entirely on this machine.

## What it does
visual: bullets
narration: You write a script. ReelForge turns it into scenes, narration, subtitles and a finished ten-eighty-p video.
- Script to video, fully automated
- Seven animated scene templates
- Crossfades, slides, wipes and dips
- Subtitles with active-word highlight
- Narration synced to the frame

## By the numbers
visual: stats
narration: Seven templates, two aspect ratios, and zero paid APIs.
- 7 — scene templates
- 2 — aspect ratios
- 0 — paid APIs

## Why offline
visual: compare
narration: Cloud editors charge rent and need a network. ReelForge needs neither.
- Cloud editors: accounts, subscriptions, internet
- ReelForge: local files, open source, works offline

## Under the hood
visual: code
narration: The whole pipeline is plain Python and FFmpeg. Every frame is drawn with Pillow and piped straight into the encoder.
```python
from reelforge import build
result = build("examples/demo.md", aspects=["16:9", "9:16"])
print(result.summary())
```

## Remember
visual: quote
label: The ReelForge motto
narration: If you cannot run it and verify it, it does not count.
> If you cannot run it and verify it, it does not count.

## ReelForge
visual: outro
label: pip install -e .  •  reelforge build script.md
narration: Grab the script, run the build, and ship your video.
