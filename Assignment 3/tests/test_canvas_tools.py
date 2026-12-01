"""Step 2 checks: drawing tools and the viewing copy, without any LLM.

A SimpleNamespace with a plain `state` dict stands in for ADK's ToolContext: the tools only use
`tool_context.state`. The schema tests use ADK's real FunctionTool to check what the model will see.
"""

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # Assignment 3/, for direct runs

import pytest
from PIL import Image

import canvas_tools as ct
import vision
from google.adk.tools.function_tool import FunctionTool

WHITE = ct.BACKGROUND


@pytest.fixture
def ctx(tmp_path):
    path = ct.new_canvas(tmp_path / "canvas.png")
    return SimpleNamespace(state={ct.CANVAS_KEY: str(path)})


def px(ctx, x, y):
    return ct.load_canvas(ctx.state[ct.CANVAS_KEY]).getpixel((x, y))


def canvas_bytes(ctx):
    return ct.load_canvas(ctx.state[ct.CANVAS_KEY]).tobytes()


# ------------------------------------------------------------------ each shape draws many pixels
def test_new_canvas_is_white_200x200(ctx):
    img = ct.load_canvas(ctx.state[ct.CANVAS_KEY])
    assert img.size == (200, 200) and img.getcolors() == [(200 * 200, WHITE)]


def test_filled_rectangle(ctx):
    msg = ct.draw_rectangle(10, 20, 50, 60, "#FF0000", True, ctx)
    assert msg.startswith("Drew filled rectangle") and "1681 pixels changed" in msg   # 41 x 41
    assert px(ctx, 30, 40) == (255, 0, 0) and px(ctx, 60, 70) == WHITE


def test_rectangle_corners_in_any_order(ctx):
    ct.draw_rectangle(50, 60, 10, 20, "red", True, ctx)
    assert px(ctx, 10, 20) == (255, 0, 0) and px(ctx, 50, 60) == (255, 0, 0)


def test_outlined_ellipse_leaves_centre_empty(ctx):
    msg = ct.draw_ellipse(100, 100, 30, 20, "blue", False, ctx)
    assert "outlined ellipse" in msg
    assert px(ctx, 100, 100) == WHITE and px(ctx, 70, 100) == (0, 0, 255)


def test_filled_circle(ctx):
    ct.draw_ellipse(100, 100, 20, 20, "gold", True, ctx)
    assert px(ctx, 100, 100) == (255, 215, 0) and px(ctx, 100, 85) == (255, 215, 0)
    assert px(ctx, 85, 85) == WHITE   # outside the circle, inside its bounding box


def test_line_thickness(ctx):
    msg = ct.draw_line(10, 100, 190, 100, "black", 5, ctx)
    changed = int(msg.split(" pixels changed")[0].rsplit(" ", 1)[1])
    assert changed >= 180 * 5 and px(ctx, 100, 102) == (0, 0, 0) and px(ctx, 100, 104) == WHITE


def test_polygon_triangle(ctx):
    msg = ct.draw_polygon([100, 20, 60, 80, 140, 80], "#2E8B57", True, ctx)
    assert "3 vertices" in msg
    assert px(ctx, 100, 60) == (46, 139, 87) and px(ctx, 65, 25) == WHITE


def test_flood_fill_stays_inside_outline(ctx):
    ct.draw_rectangle(40, 40, 160, 160, "black", False, ctx)
    msg = ct.flood_fill(100, 100, "skyblue", ctx)
    assert px(ctx, 100, 100) == (135, 206, 235) and px(ctx, 10, 10) == WHITE
    assert "% of the canvas" in msg


def test_flood_fill_empty_canvas_fills_everything(ctx):
    msg = ct.flood_fill(0, 0, "skyblue", ctx)
    assert "40000 pixels changed" in msg and "(100% of the canvas)" in msg


# ------------------------------------------------------------------ clipping at the edges
def test_circle_partly_outside_is_clipped_not_squashed(ctx):
    msg = ct.draw_ellipse(195, 195, 20, 20, "red", True, ctx)
    assert "clipped" in msg and px(ctx, 199, 199) == (255, 0, 0)
    # A squashed (clamped) ellipse would cover (180, 180) only if the box were moved; the true circle
    # of radius 20 around (195, 195) reaches x=175 on its row.
    assert px(ctx, 176, 195) == (255, 0, 0) and px(ctx, 174, 195) == WHITE


def test_shape_fully_off_canvas_warns(ctx):
    msg = ct.draw_rectangle(250, 250, 300, 300, "red", True, ctx)
    assert "WARNING: 0 pixels changed" in msg


def test_absurd_coordinate_is_rejected(ctx):
    msg = ct.draw_line(0, 0, 5000, 10, "red", 3, ctx)
    assert msg.startswith("Error:") and "x2=5000" in msg and canvas_bytes(ctx) == Image.new("RGB", (200, 200), WHITE).tobytes()


def test_flood_fill_outside_canvas_is_rejected(ctx):
    assert ct.flood_fill(200, 10, "red", ctx).startswith("Error:")


# ------------------------------------------------------------------ bad input returns messages, never raises
@pytest.mark.parametrize("bad", ["not-a-colour", "#12345", "", "rgb(300)"])
def test_bad_colour(ctx, bad):
    before = canvas_bytes(ctx)
    msg = ct.draw_ellipse(100, 100, 10, 10, bad, True, ctx)
    assert msg.startswith("Error: Invalid color") and "Nothing was drawn" in msg
    assert canvas_bytes(ctx) == before


def test_colour_formats_accepted(ctx):
    ct.draw_rectangle(0, 0, 9, 9, "#FFD70080", True, ctx)     # alpha is dropped
    ct.draw_rectangle(10, 0, 19, 9, "ForestGreen", True, ctx)  # names are case-insensitive
    assert px(ctx, 5, 5) == (255, 215, 0) and px(ctx, 15, 5) == (34, 139, 34)


def test_float_and_string_numbers_are_coerced(ctx):
    msg = ct.draw_rectangle(10.0, "20", 30.4, 40, "red", True, ctx)
    assert msg.startswith("Drew") and px(ctx, 20, 30) == (255, 0, 0)


def test_non_numeric_coordinate(ctx):
    assert "x1 must be an integer" in ct.draw_rectangle("left", 0, 10, 10, "red", True, ctx)


@pytest.mark.parametrize("points, expected", [
    ([10, 10, 50, 10, 30], "even count"),
    ([10, 10, 50, 10], "at least 6"),
    ("10,10,50,10,30,40", "flat list"),
    ([10, 10, 50, "x", 30, 40], "points[3] must be an integer"),
])
def test_polygon_bad_points(ctx, points, expected):
    msg = ct.draw_polygon(points, "red", True, ctx)
    assert msg.startswith("Error:") and expected in msg


def test_bad_radius_and_thickness(ctx):
    assert "radii must be" in ct.draw_ellipse(100, 100, 0, 10, "red", True, ctx)
    assert "thickness must be" in ct.draw_line(0, 0, 10, 10, "red", 50, ctx)


# ------------------------------------------------------------------ operation limit (guardrail)
def test_operation_limit(ctx):
    for i in range(ct.MAX_OPS):
        assert ct.draw_rectangle(i, 0, i, 5, "red", True, ctx).startswith("Drew")
    before = canvas_bytes(ctx)
    assert ct.draw_ellipse(100, 100, 10, 10, "blue", True, ctx) == ct.LIMIT_MSG
    assert canvas_bytes(ctx) == before and ctx.state[ct.OPS_KEY] == ct.MAX_OPS + 1


def test_failed_calls_count_towards_limit(ctx):
    for _ in range(ct.MAX_OPS):
        ct.draw_ellipse(100, 100, 10, 10, "nope", True, ctx)
    assert ct.flood_fill(0, 0, "red", ctx) == ct.LIMIT_MSG


def test_limit_resets_when_counter_reset(ctx):
    ctx.state[ct.OPS_KEY] = ct.MAX_OPS
    assert ct.flood_fill(0, 0, "red", ctx) == ct.LIMIT_MSG
    ctx.state[ct.OPS_KEY] = 0          # what the Painter's before_agent_callback will do each round
    assert ct.flood_fill(0, 0, "blue", ctx).startswith("Flood-filled")


# ------------------------------------------------------------------ schema the model sees (real ADK)
@pytest.mark.parametrize("fn", ct.PAINTER_TOOLS, ids=lambda f: f.__name__)
def test_schema_hides_tool_context(fn):
    decl = FunctionTool(fn)._get_declaration()
    params = decl.parameters_json_schema or decl.parameters.model_dump(exclude_none=True)
    props = params["properties"]
    assert "tool_context" not in props
    assert set(params.get("required", [])) == set(props)       # every visible argument is required
    assert "(0, 0) is the top-left corner" in decl.description


def test_polygon_points_schema_is_int_array():
    decl = FunctionTool(ct.draw_polygon)._get_declaration()
    params = decl.parameters_json_schema or decl.parameters.model_dump(exclude_none=True)
    pts = params["properties"]["points"]
    assert str(pts["type"]).lower().endswith("array") and str(pts["items"]["type"]).lower().endswith("integer")


def test_at_least_three_tools():
    assert len(ct.PAINTER_TOOLS) >= 3


# ------------------------------------------------------------------ viewing copy
def test_view_geometry_and_colours(ctx):
    ct.draw_rectangle(100, 100, 119, 119, "red", True, ctx)
    view = vision.render_view(ctx.state[ct.CANVAS_KEY])
    side = 200 * vision.SCALE + 2 * vision.MARGIN
    assert view.size == (side, side)

    def at(x, y, dx=1, dy=1):   # view pixel inside canvas pixel (x, y), away from grid lines
        return view.getpixel((vision.MARGIN + x * vision.SCALE + dx, vision.MARGIN + y * vision.SCALE + dy))

    assert at(110, 110) == (255, 0, 0)      # drawing preserved exactly (nearest neighbour)
    assert at(50, 50) == WHITE
    grid = at(60, 50, dx=0)                 # x = 60 is a grid line
    assert grid != WHITE and grid[0] == grid[1] == grid[2]   # light grey


def test_view_png_bytes_is_png(ctx):
    data = vision.view_png_bytes(ctx.state[ct.CANVAS_KEY])
    assert data[:8] == b"\x89PNG\r\n\x1a\n"


# ------------------------------------------------------------------ repeat guard (seen as a 7x loop in testing)
def test_identical_repeat_is_refused(ctx):
    assert ct.draw_rectangle(110, 140, 140, 150, "#8B4513", True, ctx).startswith("Drew")
    msg = ct.draw_rectangle(110, 140, 140, 150, "#8B4513", True, ctx)
    assert msg.startswith("Refused: you already made exactly this call")
    assert ct.draw_rectangle(110, 140, 141, 150, "#8B4513", True, ctx).startswith("Drew")   # different args: fine
    assert ctx.state[ct.OPS_KEY] == 3                                                       # refusals still count


def test_repeat_guard_resets_with_new_round(ctx):
    ct.flood_fill(0, 0, "red", ctx)
    ctx.state[ct.CALLS_KEY] = []          # what the Painter's before_agent_callback does
    assert ct.flood_fill(0, 0, "red", ctx).startswith("Flood-filled")


def test_quoted_colour_is_accepted(ctx):
    # Gemma sent color='"#FFFFFF"' in testing
    assert ct.draw_rectangle(0, 0, 9, 9, '"#FFFFFF"', True, ctx).startswith("Drew")
    assert ct.draw_rectangle(0, 0, 9, 9, "'navy'", True, ctx).startswith("Drew") and px(ctx, 5, 5) == (0, 0, 128)


# ------------------------------------------------------------------ flood fill cap after round 1
def test_flood_fill_cap_after_round_one(ctx):
    ctx.state[ct.ROUND_KEY] = 1                               # one round completed
    before = canvas_bytes(ctx)
    msg = ct.flood_fill(0, 0, "pink", ctx)                    # would repaint 100%
    assert msg.startswith("Error:") and "at most 10%" in msg and canvas_bytes(ctx) == before
    ct.draw_rectangle(10, 10, 30, 30, "black", False, ctx)
    assert ct.flood_fill(20, 20, "gold", ctx).startswith("Flood-filled")   # small enclosed region is fine


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v", "-W", "ignore::pytest.PytestAssertRewriteWarning"]))
