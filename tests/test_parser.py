"""Script parser: format, defaults and error reporting."""
import pytest

from reelforge.script_parser import (ScriptError, load_project, parse_project)

FULL = """---
title: Full Featured
theme: neon
fps: 30
bgm: music/bed.mp3
transition_duration: 0.7
aspect: 9:16
---

# Ignored because title set

## Scene One
visual: quote
transition: wipe
label: someone famous
narration: The first spoken line.
> Quoted words go here.

## Scene Two
visual: code
duration: 4.5
narration: Now some code.
```python
def hi():
    return "x"  # comment
```

## Scene Three
Prose line one becomes narration.
Prose line two joins too.
- bullet a
- bullet b
"""


def test_full_features():
    p = parse_project(FULL, path="x.md", base_dir=".")
    assert p.title == "Full Featured"
    assert p.theme == "neon"
    assert p.fps == 30
    assert p.bgm == "music/bed.mp3"
    assert p.transition_duration == 0.7
    assert p.aspect == "9:16"
    assert len(p.scenes) == 3

    s0 = p.scenes[0]
    assert s0.visual == "quote" and s0.transition == "wipe"
    assert s0.quote.startswith("Quoted words")
    assert s0.narration == "The first spoken line."
    assert s0.label == "someone famous"

    s1 = p.scenes[1]
    assert s1.duration == 4.5
    assert "def hi():" in s1.code and "# comment" in s1.code
    assert s1.visual == "code"

    s2 = p.scenes[2]
    assert s2.bullets == ["bullet a", "bullet b"]
    assert "Prose line one" in s2.narration and "joins too" in s2.narration
    # no explicit visual -> guessed from content
    assert s2.visual == "bullets"


def test_visual_guessing_quote():
    p = parse_project("## Q\n> deep words\n")
    assert p.scenes[0].visual == "quote"


def test_title_from_h1():
    p = parse_project("# My Movie\n\n## A\nnarration: hi\n")
    assert p.title == "My Movie"


def test_unknown_visual():
    with pytest.raises(ScriptError, match="unknown visual"):
        parse_project("## A\nvisual: fireworks\n")


def test_unknown_transition():
    with pytest.raises(ScriptError, match="unknown transition"):
        parse_project("## A\ntransition: teleport\n")


def test_content_before_scene():
    with pytest.raises(ScriptError, match="before first scene"):
        parse_project("random text\n## A\n")


def test_no_scenes():
    with pytest.raises(ScriptError, match="no scenes"):
        parse_project("---\ntitle: x\n---\n")


def test_bad_front_key():
    with pytest.raises(ScriptError, match="unknown front-matter key"):
        parse_project("---\ntitle: x\ncolor: red\n---\n## A\n")


def test_bad_duration():
    with pytest.raises(ScriptError, match="duration must be a number"):
        parse_project("## A\nduration: soon\n")


def test_error_has_line_number():
    with pytest.raises(ScriptError, match=r"line \d+"):
        parse_project("## A\nvisual: nope\n")


def test_load_project_missing(tmp_path):
    with pytest.raises(ScriptError, match="not found"):
        load_project(str(tmp_path / "missing.md"))


def test_load_project_resolves_title_from_filename(tmp_path):
    path = tmp_path / "my-episode.md"
    path.write_text("## A\nnarration: hi\n")
    p = load_project(str(path))
    assert p.title == "my-episode"
    assert p.base_dir == str(tmp_path)
