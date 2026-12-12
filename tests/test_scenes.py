"""Scene templates: render, animate, cache - in both orientations."""
import pytest

from reelforge.fonts import Fonts
from reelforge.script_parser import VISUALS, Scene
from reelforge.scenes import Ctx, draw_scene, get_plan
from reelforge.themes import get_theme


@pytest.fixture(scope="module")
def ctx_169():
    return Ctx(960, 540, get_theme("dark"), Fonts(), title="T")


@pytest.fixture(scope="module")
def ctx_916():
    return Ctx(540, 960, get_theme("neon"), Fonts(), title="T")


def _scene(visual: str) -> Scene:
    return Scene(
        index=0, title="A heading that is fairly long for wrapping purposes",
        visual=visual,
        narration="Spoken words for the scene go here for captions.",
        bullets=["First item goes here", "Second item here", "42 — the answer"],
        quote="A profound statement about rendering frames offline.",
        code='def build():\n    return "video"  # inline\nx = 12',
        label="kicker label",
    )


@pytest.mark.parametrize("visual", list(VISUALS))
@pytest.mark.parametrize("ctx_fixture", ["ctx_169", "ctx_916"])
def test_template_renders_and_animates(visual, ctx_fixture, request):
    ctx = request.getfixturevalue(ctx_fixture)
    scene = _scene(visual)
    img_early = ctx and None
    from PIL import Image

    img_a = Image.new("RGB", (ctx.W, ctx.H), ctx.theme.bg)
    img_b = Image.new("RGB", (ctx.W, ctx.H), ctx.theme.bg)
    draw_scene(img_a, scene, 0.15, 4.0, ctx)
    draw_scene(img_b, scene, 3.4, 4.0, ctx)
    assert img_a.size == (ctx.W, ctx.H) and img_a.mode == "RGB"
    # animation: early vs late frames must differ
    assert img_a.tobytes() != img_b.tobytes(), f"{visual} did not animate"


@pytest.mark.parametrize("visual", list(VISUALS))
def test_plan_cached(visual, ctx_169):
    scene = _scene(visual)
    p1 = get_plan(scene, ctx_169)
    p2 = get_plan(scene, ctx_169)
    assert p1 is p2


def test_unknown_visual_falls_back_to_title(ctx_169):
    from PIL import Image

    scene = _scene("title")
    scene.visual = "mystery"  # simulate stale data
    img = Image.new("RGB", (ctx_169.W, ctx_169.H), ctx_169.theme.bg)
    draw_scene(img, scene, 1.0, 3.0, ctx_169)   # must not raise
    assert img.getbbox() is not None


def test_paper_theme_renders():
    ctx = Ctx(640, 360, get_theme("paper"), Fonts(), title="P")
    from PIL import Image

    scene = _scene("bullets")
    img = Image.new("RGB", (ctx.W, ctx.H), ctx.theme.bg)
    draw_scene(img, scene, 1.0, 3.0, ctx)
    # paper theme: background must be light
    px = img.getpixel((5, 350))
    assert sum(px) > 600
