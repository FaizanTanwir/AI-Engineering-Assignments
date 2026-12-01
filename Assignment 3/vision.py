"""Viewing copy of the canvas for the vision model.

A 200x200 image is tiny for a vision model, and without a reference frame the model must guess
coordinates. The viewing copy is therefore:
- scaled up SCALE times with nearest-neighbour resampling (pixels stay sharp, colours unchanged);
- overlaid with a light, semi-transparent grid every GRID canvas pixels;
- framed by a margin with the grid lines' canvas coordinates as labels (0, 20, ..., 200).

Both agents see this view, so they share one coordinate system: the Critic can say "move the sun to
(160, 40)" and the Painter can act on it. The clean 200x200 canvas stays the artwork (round_NNN.png).

Image injection and context isolation (before_model_callbacks, bottom of this file):
A tool result can only be text, so the image enters the request through a before_model_callback, which
runs before EVERY model call. Both agents use include_contents="none", so ADK passes only the current
turn: for the Painter, the turn opener (user message or the Critic's relayed reply) plus its own tool
calls and results of this round; never earlier rounds. The callbacks then
- Painter: append ONE image of the current canvas at the end (the canvas after its latest tool call),
- Critic: replace the whole conversation with ONE image message, so it judges the pixels and cannot
  read what the Painter claims it drew.
Each callback logs a one-line summary of what the model receives (logger "painting.context").
"""

from __future__ import annotations

import io
import logging
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

from google.adk.agents.callback_context import CallbackContext
from google.adk.models.llm_request import LlmRequest
from google.genai import types

from canvas_tools import CANVAS_KEY, ROUND_KEY, SIZE, load_canvas

log = logging.getLogger("painting.context")

SCALE = 3
GRID = 20
MARGIN = 34                       # room for the coordinate labels
GRID_RGBA = (110, 110, 110, 110)  # light grey, semi-transparent, so the drawing shows through
LABEL_RGB = (60, 60, 60)
FRAME_RGB = (235, 235, 235)


def _font(size: int = 15) -> ImageFont.ImageFont:
    try:
        return ImageFont.load_default(size=size)   # scalable default font (Pillow >= 10.1)
    except TypeError:
        return ImageFont.load_default()


def render_view(canvas: str | Path | Image.Image) -> Image.Image:
    """Return the upscaled, gridded, labelled view of a canvas (path or image)."""
    img = canvas if isinstance(canvas, Image.Image) else load_canvas(canvas)
    big = img.convert("RGB").resize((SIZE * SCALE, SIZE * SCALE), Image.Resampling.NEAREST)

    side = SIZE * SCALE + 2 * MARGIN
    view = Image.new("RGB", (side, side), FRAME_RGB)
    view.paste(big, (MARGIN, MARGIN))

    overlay = Image.new("RGBA", view.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    lo, hi = MARGIN, MARGIN + SIZE * SCALE
    for c in range(0, SIZE + 1, GRID):
        p = MARGIN + c * SCALE
        od.line([(p, lo), (p, hi)], fill=GRID_RGBA, width=1)   # vertical line at x = c
        od.line([(lo, p), (hi, p)], fill=GRID_RGBA, width=1)   # horizontal line at y = c
    view = Image.alpha_composite(view.convert("RGBA"), overlay).convert("RGB")

    d, font = ImageDraw.Draw(view), _font()
    for c in range(0, SIZE + 1, GRID):
        p = MARGIN + c * SCALE
        label = str(c)
        for xy, anchor in (((p, MARGIN // 2), "mm"), ((p, hi + MARGIN // 2), "mm"),          # x labels top/bottom
                           ((MARGIN - 4, p), "rm"), ((hi + 4, p), "lm")):                   # y labels left/right
            d.text(xy, label, fill=LABEL_RGB, font=font, anchor=anchor)
    return view


def to_png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def view_png_bytes(canvas: str | Path | Image.Image) -> bytes:
    """PNG bytes of the viewing copy, ready for types.Part.from_bytes(..., mime_type="image/png")."""
    return to_png_bytes(render_view(canvas))


# ------------------------------------------------------------------ model-facing callbacks
VIEW_LEGEND = (f"The image is the {SIZE}x{SIZE} canvas enlarged {SCALE}x. The grey grid lines every {GRID} px and "
               "the numbers in the margin are canvas coordinates ((0,0) = top-left, x right, y down); "
               "the grid and margin are NOT part of the drawing.")


def image_message(text: str, png: bytes) -> types.Content:
    return types.Content(role="user", parts=[types.Part(text=text),
                                             types.Part.from_bytes(data=png, mime_type="image/png")])


def summarize_request(llm_request: LlmRequest) -> str:
    """One line describing what the model receives, e.g. 'user[text] model[call:draw_line] ... | images=1'."""
    items, images = [], 0
    for c in llm_request.contents:
        kinds = []
        for p in c.parts or []:
            if p.inline_data:
                images += 1
                kinds.append("image")
            elif p.function_call:
                kinds.append(f"call:{p.function_call.name}")
            elif p.function_response:
                kinds.append(f"resp:{p.function_response.name}")
            elif p.text is not None:
                kinds.append("text")
        items.append(f"{c.role}[{','.join(kinds)}]")
    return f"{len(llm_request.contents)} contents: {' '.join(items)} | images={images}"


LIVE_KEY = "live_view_path"      # optional: where to mirror the view for watching a run live


def _view_for(state) -> bytes:
    """Render the view the model will receive; also mirror it to the live-view file if one is set."""
    png = view_png_bytes(state[CANVAS_KEY])
    if state.get(LIVE_KEY):
        Path(state[LIVE_KEY]).write_bytes(png)
    return png


def painter_sees_canvas(callback_context: CallbackContext, llm_request: LlmRequest) -> None:
    """Painter, before every model call: append the current canvas as the last message."""
    state = callback_context.state
    rnd = state.get(ROUND_KEY, 0) + 1                      # the round in progress
    llm_request.contents.append(image_message(
        f"Round {rnd}. This is the CURRENT canvas, including everything you have drawn so far. {VIEW_LEGEND} "
        f"{canvas_colours(state[CANVAS_KEY])}\n{scene_report(state[CANVAS_KEY])}",
        _view_for(state)))
    critique = (state.get("critique") or "").strip()
    system = str(llm_request.config.system_instruction or "") if llm_request.config else ""
    has_critique = "n/a (round 1)" if not critique else ("yes" if critique[:80] in system else "NO")
    log.info("painter round %d request: %s | critique in instruction: %s", rnd, summarize_request(llm_request),
             has_critique)
    return None                                            # None = send the modified request


NAMED_COLOURS = {
    "black": (0, 0, 0), "white": (255, 255, 255), "grey": (128, 128, 128), "dark grey": (60, 60, 60),
    "red": (220, 20, 20), "maroon": (128, 0, 0), "orange": (255, 140, 0), "yellow": (255, 230, 0),
    "pink": (255, 182, 193), "peach": (255, 180, 160), "brown": (139, 90, 43), "dark brown": (90, 60, 40),
    "green": (34, 139, 34), "dark green": (11, 93, 30), "light green": (144, 238, 144), "teal": (1, 115, 113),
    "aquamarine": (95, 201, 211), "blue": (30, 60, 220), "navy": (0, 0, 128), "sky blue": (135, 206, 235),
    "purple": (128, 0, 128),
}


def colour_name(rgb: tuple[int, int, int]) -> str:
    return min(NAMED_COLOURS, key=lambda n: sum((a - b) ** 2 for a, b in zip(rgb, NAMED_COLOURS[n])))


def scene_report(canvas_path: str | Path, min_px: int = 30, limit: int = 25) -> str:
    """Objects measured from the pixels: every connected region of one exact colour (4-neighbourhood) with its
    colour, size and bounding box. Gemma recognises WHAT is in an image but misjudges exact colours, sizes,
    thin objects and relations (in testing it called an #FFA500 sun yellow for three rounds and missed 5 px
    trunks), so both agents get these measurements next to the image. They come from the canvas itself,
    never from the Painter's words."""
    img = load_canvas(canvas_path)
    w, h = img.size
    px = img.load()
    seen = [[False] * w for _ in range(h)]
    regions = []
    for y0 in range(h):
        for x0 in range(w):
            if seen[y0][x0]:
                continue
            colour = px[x0, y0]
            stack, n = [(x0, y0)], 0
            seen[y0][x0] = True
            x1 = x2 = x0
            y1 = y2 = y0
            while stack:
                x, y = stack.pop()
                n += 1
                x1, x2, y1, y2 = min(x1, x), max(x2, x), min(y1, y), max(y2, y)
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < w and 0 <= ny < h and not seen[ny][nx] and px[nx, ny] == colour:
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            if n >= min_px:
                regions.append((n, colour, x1, x2, y1, y2))
    regions.sort(reverse=True)
    lines = [f"{i}. #{c[0]:02X}{c[1]:02X}{c[2]:02X} ({colour_name(c)}), {n} px, x {x1}-{x2}, y {y1}-{y2}"
             for i, (n, c, x1, x2, y1, y2) in enumerate(regions[:limit], start=1)]
    return ("OBJECTS ON THE CANVAS (measured from the pixels: each connected region of one colour with its size "
            "and bounding box; trust these numbers over your visual estimate):\n" + "\n".join(lines))


def canvas_colours(canvas_path: str | Path, min_share: float = 0.005, limit: int = 10) -> str:
    """The exact colours on the canvas, largest area first. Vision models cannot read exact hex values from
    pixels: in testing a guessed sky colour (#F8B7B7 instead of #FFB6C1) left visible patches."""
    img = load_canvas(canvas_path)
    total = SIZE * SIZE
    counts = sorted(img.getcolors(total), reverse=True)
    items = [f"#{r:02X}{g:02X}{b:02X} {100 * n / total:.0f}%" for n, (r, g, b) in counts if n / total >= min_share]
    return "CANVAS COLOURS (exact hex, largest area first): " + ", ".join(items[:limit]) + "."


def measured_change(before_path: str | Path, now_path: str | Path) -> str:
    """A fact computed from the two images (not the Painter's claims): how many pixels changed and where.
    Testing showed the Critic calling tiny, correctly-done steps 'ignored' because it could not see them."""
    before, now = load_canvas(before_path), load_canvas(now_path)
    mask = ImageChops.difference(before, now).convert("L").point(lambda p: 255 if p else 0)
    n = mask.histogram()[255]
    if n == 0:
        return "MEASURED CHANGE: 0 pixels changed since BEFORE; the Painter's actions had no visible effect."
    x1, y1, x2, y2 = mask.getbbox()
    return (f"MEASURED CHANGE: {n} pixels changed since BEFORE, all inside the area ({x1}, {y1})-({x2 - 1}, "
            f"{y2 - 1}).")


def critic_sees_canvas(callback_context: CallbackContext, llm_request: LlmRequest) -> None:
    """Critic, before its model call: images are its ONLY content (subject and previous critique are in its
    instruction), so it judges pixels, never the Painter's claims. From round 2 on it gets two images:
    BEFORE (the saved image of the previous round) and NOW, so it can SEE what changed instead of guessing
    whether its feedback was carried out (testing showed it repeating steps that had been done).
    Normally the Critic makes one model call per round (exit_loop sets skip_summarization). The exception is
    a refused exit_loop (agents.check_before_exit): then the Critic is called again and must see its own call
    and the refusal, so its own function-call / function-response turns are kept after the images. Relayed
    Painter messages are text, never function parts, so the Painter's words are still dropped."""
    state = callback_context.state
    own_tool_turns = [c for c in llm_request.contents if any(
        (p.function_call and p.function_call.name == "exit_loop")
        or (p.function_response and p.function_response.name == "exit_loop") for p in c.parts or [])]
    rnd = state.get(ROUND_KEY, 0)                          # the Painter has just finished this round
    now = _view_for(state)
    previous = Path(state["run_dir"]) / f"round_{rnd - 1:03d}.png" if state.get("run_dir") else None
    if rnd > 1 and previous is not None and previous.exists():
        parts = [types.Part(text=f"Round {rnd}. {measured_change(previous, state[CANVAS_KEY])}\n"
                                 f"IMAGE 1 = BEFORE: the drawing at the end of round {rnd - 1}, for comparison only."),
                 types.Part.from_bytes(data=view_png_bytes(previous), mime_type="image/png"),
                 types.Part(text=f"IMAGE 2 = NOW: the drawing to evaluate, at the end of round {rnd}. {VIEW_LEGEND} "
                                 f"{canvas_colours(state[CANVAS_KEY])}\n{scene_report(state[CANVAS_KEY])}"),
                 types.Part.from_bytes(data=now, mime_type="image/png")]
        llm_request.contents = [types.Content(role="user", parts=parts)]
    else:
        llm_request.contents = [image_message(
            f"Round {rnd}. This is the drawing to evaluate, exactly as it is now. {VIEW_LEGEND} "
            f"{canvas_colours(state[CANVAS_KEY])}\n{scene_report(state[CANVAS_KEY])}", now)]
    llm_request.contents.extend(own_tool_turns)
    log.info("critic round %d request: %s", rnd, summarize_request(llm_request))
    return None


if __name__ == "__main__":
    # Demo for inspection by eye: draw a small scene with the real tools and save canvas + view.
    import sys
    from types import SimpleNamespace

    import canvas_tools as ct

    out = Path(__file__).resolve().parent / "runs" / "smoke"
    path = ct.new_canvas(out / "demo_canvas.png")
    ctx = SimpleNamespace(state={ct.CANVAS_KEY: str(path)})
    steps = [
        ct.flood_fill(100, 100, "#87CEEB", ctx),                              # sky
        ct.draw_rectangle(0, 150, 199, 199, "#3CB371", True, ctx),            # grass
        ct.draw_ellipse(160, 40, 18, 18, "#FFD700", True, ctx),               # sun
        ct.draw_rectangle(50, 100, 120, 160, "#CD853F", True, ctx),           # house wall
        ct.draw_polygon([40, 100, 85, 60, 130, 100], "#8B0000", True, ctx),   # roof
        ct.draw_rectangle(75, 125, 95, 160, "#5C3317", True, ctx),            # door
        ct.draw_line(0, 150, 199, 150, "darkgreen", 3, ctx),                  # horizon
    ]
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(steps))
    render_view(path).save(out / "demo_view.png")
    print(f"saved {out / 'demo_canvas.png'} and {out / 'demo_view.png'}")
