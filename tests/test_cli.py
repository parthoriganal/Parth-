"""CLI surface: doctor / probe / tts / srt / build."""
import os

from reelforge.cli import main


def test_doctor(capsys):
    assert main(["doctor"]) == 0
    out = capsys.readouterr().out
    assert "ReelForge" in out and "ffmpeg" in out


def test_probe_missing(capsys):
    assert main(["probe", "/no/such/file.mp4"]) == 1
    assert "error" in capsys.readouterr().err


def test_build_bad_script(tmp_path, capsys):
    bad = tmp_path / "bad.md"
    bad.write_text("## A\nvisual: fireworks\n")
    assert main(["build", str(bad), "-o", str(tmp_path / "o"),
                 "--no-tts", "--no-preview", "--quiet"]) == 1
    assert "unknown visual" in capsys.readouterr().err


def test_build_small(tiny_script, tmp_path, capsys):
    code = main([
        "build", tiny_script, "-o", str(tmp_path / "o"),
        "--aspect", "16:9", "--size", "320x180",
        "--no-tts", "--no-preview", "--quiet",
    ])
    assert code == 0
    files = os.listdir(str(tmp_path / "o"))
    assert any(f.endswith(".mp4") for f in files)
    assert any(f.endswith(".srt") for f in files)


def test_srt_command(tiny_script, tmp_path, capsys):
    out = str(tmp_path / "x.srt")
    assert main(["srt", tiny_script, "-o", out]) == 0
    assert os.path.exists(out)
    content = open(out).read()
    assert "-->" in content


def test_srt_command_no_narration(tmp_path, capsys):
    script = tmp_path / "silent.md"
    script.write_text("## A\n- bullet only\n")
    assert main(["srt", str(script), "-o", str(tmp_path / "y.srt")]) == 1


def test_tts_command(tmp_path, capsys):
    from reelforge import tts as tts_mod

    if not tts_mod.available()[0]:
        assert main(["tts", "hello", "-o", str(tmp_path / "h.wav")]) == 1
        return
    out = str(tmp_path / "h.wav")
    assert main(["tts", "hello world from reelforge", "-o", out]) == 0
    assert os.path.exists(out)


def test_version(capsys):
    import pytest

    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
