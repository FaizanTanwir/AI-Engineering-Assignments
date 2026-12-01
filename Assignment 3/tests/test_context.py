"""Step 3 checks (offline): what the Painter and the Critic receive after their before_model_callbacks.

Uses ADK's real LlmRequest with contents shaped like the ones ADK builds with include_contents="none".
The live check with the real model and a real LoopAgent is `smoke_test.py context`.
"""

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # Assignment 3/, for direct runs

import pytest
from google.adk.models.llm_request import LlmRequest
from google.genai import types

import canvas_tools as ct
import vision


@pytest.fixture
def cb_ctx(tmp_path):
    path = ct.new_canvas(tmp_path / "canvas.png")
    tctx = SimpleNamespace(state={ct.CANVAS_KEY: str(path)})
    ct.draw_ellipse(160, 40, 18, 18, "gold", True, tctx)                 # something to look at
    return SimpleNamespace(state={ct.CANVAS_KEY: str(path), vision.ROUND_KEY: 2})


def painter_turn_contents() -> list[types.Content]:
    """Round 3 of the Painter mid tool loop: relayed critique, one tool call and its result."""
    return [
        types.Content(role="user", parts=[types.Part(text="For context: [critic] said: move the sun left")]),
        types.Content(role="model", parts=[types.Part(function_call=types.FunctionCall(
            name="draw_ellipse", args={"cx": 140, "cy": 40, "rx": 18, "ry": 18, "color": "gold", "filled": True}))]),
        types.Content(role="user", parts=[types.Part(function_response=types.FunctionResponse(
            name="draw_ellipse", response={"result": "Drew filled ellipse ... 1073 pixels changed."}))]),
    ]


def images(req: LlmRequest) -> list[types.Part]:
    return [p for c in req.contents for p in (c.parts or []) if p.inline_data]


def texts(req: LlmRequest) -> str:
    return " ".join(p.text for c in req.contents for p in (c.parts or []) if p.text)


# ------------------------------------------------------------------ Painter
def test_painter_keeps_its_turn_and_appends_one_image(cb_ctx):
    req = LlmRequest(contents=painter_turn_contents())
    assert vision.painter_sees_canvas(cb_ctx, req) is None               # continue with the model call
    assert len(req.contents) == 4                                         # 3 turn contents + 1 image message
    assert req.contents[1].parts[0].function_call.name == "draw_ellipse"  # its tool turns are kept
    assert req.contents[2].parts[0].function_response.name == "draw_ellipse"
    last = req.contents[-1]
    assert last.role == "user" and last.parts[1].inline_data.mime_type == "image/png"
    assert len(images(req)) == 1


def test_painter_image_is_the_current_canvas_view(cb_ctx):
    req = LlmRequest(contents=painter_turn_contents())
    vision.painter_sees_canvas(cb_ctx, req)
    assert images(req)[0].inline_data.data == vision.view_png_bytes(cb_ctx.state[ct.CANVAS_KEY])
    assert "Round 3." in req.contents[-1].parts[0].text                  # round in progress = completed + 1
    assert "NOT part of the drawing" in req.contents[-1].parts[0].text


def test_painter_first_round_without_round_key(tmp_path):
    path = ct.new_canvas(tmp_path / "c.png")
    ctx = SimpleNamespace(state={ct.CANVAS_KEY: str(path)})
    req = LlmRequest(contents=[types.Content(role="user", parts=[types.Part(text="Draw a sun")])])
    vision.painter_sees_canvas(ctx, req)
    assert "Round 1." in req.contents[-1].parts[0].text and len(images(req)) == 1


# ------------------------------------------------------------------ Critic
def test_critic_gets_only_the_image(cb_ctx):
    painter_claims = types.Content(role="user", parts=[types.Part(
        text="For context: [painter] said: I drew a beautiful sun, a house and a tree.")])
    req = LlmRequest(contents=[painter_claims, *painter_turn_contents()])
    assert vision.critic_sees_canvas(cb_ctx, req) is None
    assert len(req.contents) == 1 and len(images(req)) == 1
    t = texts(req)
    assert "painter" not in t.lower() and "tree" not in t and "move the sun" not in t
    assert "Round 2." in t                                                # the round the Painter just finished
    assert not any(p.function_call or p.function_response for c in req.contents for p in c.parts)


def test_critic_image_matches_canvas(cb_ctx):
    req = LlmRequest(contents=[])
    vision.critic_sees_canvas(cb_ctx, req)
    assert images(req)[0].inline_data.data == vision.view_png_bytes(cb_ctx.state[ct.CANVAS_KEY])


# ------------------------------------------------------------------ request summary used in the logs
def test_summarize_request(cb_ctx):
    req = LlmRequest(contents=painter_turn_contents())
    vision.painter_sees_canvas(cb_ctx, req)
    assert vision.summarize_request(req) == (
        "4 contents: user[text] model[call:draw_ellipse] user[resp:draw_ellipse] user[text,image] | images=1")


def test_live_view_is_mirrored_when_path_set(cb_ctx, tmp_path):
    live = tmp_path / "live.png"
    cb_ctx.state[vision.LIVE_KEY] = str(live)
    vision.critic_sees_canvas(cb_ctx, LlmRequest(contents=[]))
    assert live.read_bytes() == vision.view_png_bytes(cb_ctx.state[ct.CANVAS_KEY])


def test_critic_gets_before_and_after_from_round_two(cb_ctx, tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    ct.new_canvas(run_dir / "round_001.png")                  # BEFORE = blank canvas of round 1
    cb_ctx.state["run_dir"] = str(run_dir)
    cb_ctx.state[vision.ROUND_KEY] = 2
    req = LlmRequest(contents=[])
    vision.critic_sees_canvas(cb_ctx, req)
    assert len(req.contents) == 1 and len(images(req)) == 2
    t = texts(req)
    assert "IMAGE 1 = BEFORE" in t and "IMAGE 2 = NOW" in t
    assert images(req)[0].inline_data.data == vision.view_png_bytes(run_dir / "round_001.png")
    assert images(req)[1].inline_data.data == vision.view_png_bytes(cb_ctx.state[ct.CANVAS_KEY])



def test_measured_change(tmp_path):
    a = ct.new_canvas(tmp_path / "a.png")
    b = ct.new_canvas(tmp_path / "b.png")
    assert vision.measured_change(a, b).startswith("MEASURED CHANGE: 0 pixels changed")
    ct.draw_rectangle(10, 20, 29, 39, "red", True, SimpleNamespace(state={ct.CANVAS_KEY: str(b)}))
    assert vision.measured_change(a, b) == (
        "MEASURED CHANGE: 400 pixels changed since BEFORE, all inside the area (10, 20)-(29, 39).")


def test_critic_round_two_text_has_measured_change(cb_ctx, tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    ct.new_canvas(run_dir / "round_001.png")
    cb_ctx.state.update({"run_dir": str(run_dir), vision.ROUND_KEY: 2})
    req = LlmRequest(contents=[])
    vision.critic_sees_canvas(cb_ctx, req)
    assert "MEASURED CHANGE:" in texts(req) and "(142, 22)-(178, 58)" in texts(req)   # the gold circle



def test_canvas_colours(tmp_path):
    path = ct.new_canvas(tmp_path / "c.png")
    ctx = SimpleNamespace(state={ct.CANVAS_KEY: str(path)})
    ct.draw_rectangle(0, 0, 199, 89, "#FFB6C1", True, ctx)       # 45% sky
    ct.draw_rectangle(0, 0, 0, 0, "#000000", True, ctx)          # 1 px: below the 0.5% threshold
    line = vision.canvas_colours(path)
    assert line.startswith("CANVAS COLOURS") and "#FFB6C1 45%" in line and "#FFFFFF 55%" in line
    assert "#000000" not in line


def test_both_agents_get_the_colours(cb_ctx):
    req = LlmRequest(contents=painter_turn_contents())
    vision.painter_sees_canvas(cb_ctx, req)
    assert "CANVAS COLOURS" in texts(req) and "#FFD700" in texts(req)        # the gold circle
    req = LlmRequest(contents=[])
    vision.critic_sees_canvas(cb_ctx, req)
    assert "CANVAS COLOURS" in texts(req)



def test_scene_report_measures_regions(tmp_path):
    path = ct.new_canvas(tmp_path / "c.png")
    ctx = SimpleNamespace(state={ct.CANVAS_KEY: str(path)})
    ct.draw_rectangle(0, 100, 199, 149, "#017371", True, ctx)            # lake
    ct.draw_ellipse(100, 95, 15, 15, "#FFA500", True, ctx)                # sun crossing the lake line
    report = vision.scene_report(path)
    assert "#FFA500 (orange)" in report and "x 85-115, y 80-110" in report
    assert "#017371 (teal)" in report


def test_both_agents_get_the_object_report(cb_ctx):
    req = LlmRequest(contents=painter_turn_contents())
    vision.painter_sees_canvas(cb_ctx, req)
    assert "OBJECTS ON THE CANVAS" in texts(req)
    req = LlmRequest(contents=[])
    vision.critic_sees_canvas(cb_ctx, req)
    assert "OBJECTS ON THE CANVAS" in texts(req)


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v", "-W", "ignore::pytest.PytestAssertRewriteWarning"]))
