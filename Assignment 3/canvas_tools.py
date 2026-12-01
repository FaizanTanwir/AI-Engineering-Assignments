"""Drawing tools for the Painter agent.

Design (Lecture 3, tool design):
- The canvas lives on disk as a PNG; its path is in session state under CANVAS_KEY. Every tool loads the
  file, draws with Pillow, and saves it, so the drawing never depends on what the model remembers.
- Arguments are flat (int / str / bool, polygon points as a flat list of ints) because small models
  call flat tools more reliably. Docstrings state the coordinate system: they become the tool
  descriptions the model reads.
- Tools never raise on bad model input. They return an error string so the model can correct itself.
- Every result reports how many pixels changed, so a call that drew nothing visible is easy to notice.
- Guardrail: at most MAX_OPS tool calls per round, counted in session state (`ops_this_round`). The
  counter is reset at the start of each Painter turn by a callback (see agents.py).

`tool_context` is injected by ADK and hidden from the tool schema (ADK drops the parameter named
`tool_context` when it builds the function declaration).
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops, ImageColor, ImageDraw

from google.adk.tools.tool_context import ToolContext

SIZE = 200                      # canvas is SIZE x SIZE pixels
BACKGROUND = (255, 255, 255)    # white
MAX_OPS = 15                    # tool calls allowed per Painter turn
MAX_LINE_WIDTH = 20
COORD_MIN, COORD_MAX = -SIZE, 2 * SIZE   # beyond this a coordinate is certainly a mistake
CANVAS_KEY = "canvas_path"
OPS_KEY = "ops_this_round"
CALLS_KEY = "calls_this_round"      # signatures of this round's calls (repeat guard)
ROUND_KEY = "round"                 # completed rounds (set by the Painter's after_agent_callback)
CHANGE_CAP = SIZE * SIZE * 10 // 100  # after round 1, one call may change at most 10% of the canvas
LIMIT_MSG = "Operation limit reached for this round. Stop drawing and summarise your changes."

# ADK runs sync tools one at a time on the event loop by default; the lock keeps load-draw-save atomic
# even if a thread pool is configured later.
_lock = threading.Lock()


# ------------------------------------------------------------------ canvas file helpers (not tools)
def new_canvas(path: str | Path) -> Path:
    """Create a blank white SIZE x SIZE canvas PNG (overwrites an existing file)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (SIZE, SIZE), BACKGROUND).save(path)
    return path


def load_canvas(path: str | Path) -> Image.Image:
    with Image.open(path) as im:
        return im.convert("RGB")


# ------------------------------------------------------------------ validation helpers
class ToolInputError(ValueError):
    """Bad argument from the model; its message is returned to the model."""


def _guard(tool_context: ToolContext) -> str | None:
    """Count this call; return the limit message once the round's budget is used up. Testing showed the
    Painter ignoring that message for 5 more batches of calls, so the call also sets ADK's
    skip_summarization: the Painter's turn then ends without another model call."""
    n = tool_context.state.get(OPS_KEY, 0) + 1
    tool_context.state[OPS_KEY] = n
    if n <= MAX_OPS:
        return None
    actions = getattr(tool_context, "actions", None)
    if actions is not None:
        actions.skip_summarization = True
    return LIMIT_MSG


def _int(name: str, value: Any) -> int:
    """Accept ints, integral floats and numeric strings (models sometimes send 40.0 or "40")."""
    try:
        f = float(value)
    except (TypeError, ValueError):
        raise ToolInputError(f"{name} must be an integer, got {value!r}.") from None
    if f != f or f in (float("inf"), float("-inf")):
        raise ToolInputError(f"{name} must be a finite integer, got {value!r}.")
    return int(round(f))


def _coord(name: str, value: Any) -> int:
    v = _int(name, value)
    if not COORD_MIN <= v <= COORD_MAX:
        raise ToolInputError(f"{name}={v} is far outside the canvas. Valid range is 0-{SIZE - 1}.")
    return v


def _color(value: Any) -> tuple[int, int, int]:
    try:
        # strip stray quotes ('"#FFFFFF"' was seen in testing) and drop the alpha of #RRGGBBAA
        return ImageColor.getrgb(str(value).strip().strip("\"'` ").strip())[:3]
    except ValueError:
        raise ToolInputError(f"Invalid color {value!r}. Use hex like '#228B22' or a CSS name like 'forestgreen'.") from None


def _clip_note(xs: list[int], ys: list[int]) -> str:
    if min(xs) < 0 or min(ys) < 0 or max(xs) > SIZE - 1 or max(ys) > SIZE - 1:
        return " Part of the shape is outside the canvas and was clipped."
    return ""


def _count_changed(before: Image.Image, after: Image.Image) -> int:
    diff = ImageChops.difference(before, after).convert("L").point(lambda p: 255 if p else 0)
    return diff.histogram()[255]


def _apply(tool_context: ToolContext, draw_fn) -> int:
    """Load the canvas, run draw_fn(img), save, and return the number of pixels that changed.
    After round 1, a call that would change more than CHANGE_CAP pixels is NOT saved (ToolInputError):
    in testing single calls repainted 30% (a flood fill) or covered the cottage (a lake rectangle)."""
    max_changed = None if tool_context.state.get(ROUND_KEY, 0) == 0 else CHANGE_CAP
    path = tool_context.state[CANVAS_KEY]
    with _lock:
        before = load_canvas(path)
        after = before.copy()
        draw_fn(after)
        changed = _count_changed(before, after)
        if max_changed is not None and changed > max_changed:
            raise ToolInputError(
                f"this would repaint {changed} pixels ({100 * changed / SIZE ** 2:.0f}% of the canvas). After "
                f"round 1, one call may change at most {100 * max_changed // SIZE ** 2}% of the canvas, because a "
                "larger change erases big parts of the drawing. Fix things locally with smaller shapes.")
        after.save(path)
    return changed


def _result(text: str, changed: int, note: str = "") -> str:
    if changed == 0:
        return (f"{text}{note} WARNING: 0 pixels changed: the canvas already has this colour everywhere this "
                "shape covers (so this step is already done), or the shape is outside the canvas. "
                "Do not repeat this call.")
    return f"{text}{note} {changed} pixels changed."


def _sig(name: str, **args: Any) -> str:
    return f"{name}(" + ", ".join(f"{k}={v!r}" for k, v in args.items()) + ")"


def _run(tool_context: ToolContext, body, signature: str) -> str:
    """Common wrapper: operation limit first, then refuse an identical repeat of a call made earlier in the
    same round (it cannot change anything; seen in testing as a 7x loop), then turn input errors into
    messages for the model."""
    if (msg := _guard(tool_context)):
        return msg
    seen = list(tool_context.state.get(CALLS_KEY) or [])
    if signature in seen:
        return (f"Refused: you already made exactly this call in this round: {signature}. Repeating it changes "
                "nothing. Continue with the next step, or finish with your summary.")
    tool_context.state[CALLS_KEY] = seen + [signature]      # assign a new list so ADK records the change
    try:
        return body()
    except ToolInputError as exc:
        return f"Error: {exc} Nothing was drawn."


# ------------------------------------------------------------------ tools
def draw_rectangle(x1: int, y1: int, x2: int, y2: int, color: str, filled: bool, tool_context: ToolContext) -> str:
    """Draw an axis-aligned rectangle on the 200x200 canvas.

    Coordinates: (0, 0) is the top-left corner, x grows to the right, y grows downwards, valid range 0-199.

    Args:
        x1: x of one corner.
        y1: y of one corner.
        x2: x of the opposite corner.
        y2: y of the opposite corner.
        color: hex like "#8B4513" or a CSS colour name like "saddlebrown".
        filled: true fills the rectangle; false draws a 2-pixel outline only.

    Returns:
        A short confirmation with the number of pixels changed, or an error message.
    """
    def body() -> str:
        xa, ya, xb, yb = (_coord(n, v) for n, v in (("x1", x1), ("y1", y1), ("x2", x2), ("y2", y2)))
        rgb = _color(color)
        box = [min(xa, xb), min(ya, yb), max(xa, xb), max(ya, yb)]
        changed = _apply(tool_context, lambda img: ImageDraw.Draw(img).rectangle(
            box, fill=rgb if filled else None, outline=rgb, width=1 if filled else 2))
        kind = "filled" if filled else "outlined"
        return _result(f"Drew {kind} rectangle ({box[0]},{box[1]})-({box[2]},{box[3]}) in {color}.",
                       changed, _clip_note([xa, xb], [ya, yb]))
    return _run(tool_context, body, _sig("draw_rectangle", x1=x1, y1=y1, x2=x2, y2=y2, color=color, filled=filled))


def draw_ellipse(cx: int, cy: int, rx: int, ry: int, color: str, filled: bool, tool_context: ToolContext) -> str:
    """Draw an ellipse or circle (use rx == ry for a circle) on the 200x200 canvas.

    Coordinates: (0, 0) is the top-left corner, x grows to the right, y grows downwards, valid range 0-199.

    Args:
        cx: x of the centre.
        cy: y of the centre.
        rx: horizontal radius in pixels (at least 1).
        ry: vertical radius in pixels (at least 1).
        color: hex like "#FFD700" or a CSS colour name like "gold".
        filled: true fills the ellipse; false draws a 2-pixel outline only.

    Returns:
        A short confirmation with the number of pixels changed, or an error message.
    """
    def body() -> str:
        x, y = _coord("cx", cx), _coord("cy", cy)
        a, b = _int("rx", rx), _int("ry", ry)
        if a < 1 or b < 1 or a > SIZE or b > SIZE:
            raise ToolInputError(f"radii must be between 1 and {SIZE}, got rx={a}, ry={b}.")
        rgb = _color(color)
        box = [x - a, y - b, x + a, y + b]   # not clamped: clamping would squash the shape; Pillow clips instead
        changed = _apply(tool_context, lambda img: ImageDraw.Draw(img).ellipse(
            box, fill=rgb if filled else None, outline=rgb, width=1 if filled else 2))
        kind = "filled" if filled else "outlined"
        return _result(f"Drew {kind} ellipse centre ({x},{y}) radii ({a},{b}) in {color}.",
                       changed, _clip_note([x - a, x + a], [y - b, y + b]))
    return _run(tool_context, body, _sig("draw_ellipse", cx=cx, cy=cy, rx=rx, ry=ry, color=color, filled=filled))


def draw_line(x1: int, y1: int, x2: int, y2: int, color: str, thickness: int, tool_context: ToolContext) -> str:
    """Draw a straight line between two points on the 200x200 canvas.

    Coordinates: (0, 0) is the top-left corner, x grows to the right, y grows downwards, valid range 0-199.

    Args:
        x1: x of the start point.
        y1: y of the start point.
        x2: x of the end point.
        y2: y of the end point.
        color: hex like "#000000" or a CSS colour name like "black".
        thickness: line width in pixels, 1-20. Use 3 or more so the line is clearly visible.

    Returns:
        A short confirmation with the number of pixels changed, or an error message.
    """
    def body() -> str:
        xa, ya, xb, yb = (_coord(n, v) for n, v in (("x1", x1), ("y1", y1), ("x2", x2), ("y2", y2)))
        w = _int("thickness", thickness)
        if not 1 <= w <= MAX_LINE_WIDTH:
            raise ToolInputError(f"thickness must be between 1 and {MAX_LINE_WIDTH}, got {w}.")
        rgb = _color(color)
        changed = _apply(tool_context, lambda img: ImageDraw.Draw(img).line(
            [(xa, ya), (xb, yb)], fill=rgb, width=w, joint="curve"))
        return _result(f"Drew line ({xa},{ya})-({xb},{yb}) thickness {w} in {color}.",
                       changed, _clip_note([xa, xb], [ya, yb]))
    return _run(tool_context, body, _sig("draw_line", x1=x1, y1=y1, x2=x2, y2=y2, color=color, thickness=thickness))


def draw_polygon(points: list[int], color: str, filled: bool, tool_context: ToolContext) -> str:
    """Draw a polygon (triangle, roof, mountain, tree crown, ...) on the 200x200 canvas.

    Coordinates: (0, 0) is the top-left corner, x grows to the right, y grows downwards, valid range 0-199.

    Args:
        points: flat list of vertex coordinates [x1, y1, x2, y2, x3, y3, ...], at least 3 vertices
            (6 numbers). Example triangle: [100, 20, 60, 80, 140, 80].
        color: hex like "#2E8B57" or a CSS colour name like "seagreen".
        filled: true fills the polygon; false draws a 2-pixel outline only.

    Returns:
        A short confirmation with the number of pixels changed, or an error message.
    """
    def body() -> str:
        if not isinstance(points, (list, tuple)):
            raise ToolInputError(f"points must be a flat list of numbers [x1, y1, x2, y2, ...], got {points!r}.")
        if len(points) % 2 or len(points) < 6:
            raise ToolInputError(
                f"points needs an even count of at least 6 numbers (3 vertices as x, y pairs), got {len(points)}.")
        vals = [_coord(f"points[{i}]", v) for i, v in enumerate(points)]
        xy = list(zip(vals[0::2], vals[1::2]))
        rgb = _color(color)
        changed = _apply(tool_context, lambda img: ImageDraw.Draw(img).polygon(
            xy, fill=rgb if filled else None, outline=rgb, width=1 if filled else 2))
        kind = "filled" if filled else "outlined"
        return _result(f"Drew {kind} polygon with {len(xy)} vertices {xy} in {color}.",
                       changed, _clip_note(vals[0::2], vals[1::2]))
    return _run(tool_context, body, _sig("draw_polygon", points=points, color=color, filled=filled))


def flood_fill(x: int, y: int, color: str, tool_context: ToolContext) -> str:
    """Fill the connected region of same-coloured pixels that contains (x, y), like a paint bucket.

    Useful for colouring the background (e.g. sky) or the inside of an outlined shape. Filling a
    white pixel of an empty canvas fills the whole canvas.
    Coordinates: (0, 0) is the top-left corner, x grows to the right, y grows downwards, valid range 0-199.

    Args:
        x: x of a pixel inside the region to fill.
        y: y of a pixel inside the region to fill.
        color: hex like "#87CEEB" or a CSS colour name like "skyblue".

    Returns:
        A short confirmation with the number of pixels changed, or an error message.
    """
    def body() -> str:
        px, py = _int("x", x), _int("y", y)
        if not (0 <= px < SIZE and 0 <= py < SIZE):
            raise ToolInputError(f"({px},{py}) is outside the canvas; the start pixel must be within 0-{SIZE - 1}.")
        rgb = _color(color)
        changed = _apply(tool_context, lambda img: ImageDraw.floodfill(img, (px, py), rgb, thresh=0))
        share = f" ({100 * changed / SIZE ** 2:.0f}% of the canvas)" if changed else ""
        return _result(f"Flood-filled the region at ({px},{py}) with {color}{share}.", changed)
    return _run(tool_context, body, _sig("flood_fill", x=x, y=y, color=color))


# erase_area (rectangle to white) was removed after testing: this scene has no white background, so every
# erase left a white hole. Painting over a mistake with the surrounding colour does the same job.
PAINTER_TOOLS = [draw_rectangle, draw_ellipse, draw_line, draw_polygon, flood_fill]
