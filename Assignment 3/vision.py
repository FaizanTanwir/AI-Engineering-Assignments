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

from PIL import Image, ImageDraw, ImageFont

from google.adk.agents.callback_context import CallbackContext
from google.adk.models.llm_request import LlmRequest
from google.genai import types

from canvas_tools import CANVAS_KEY, SIZE, load_canvas

log = logging.getLogger("painting.context")
ROUND_KEY = "round"               # completed rounds; incremented after each Painter turn (agents.py)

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


def painter_sees_canvas(callback_context: CallbackContext, llm_request: LlmRequest) -> None:
    """Painter, before every model call: append the current canvas as the last message."""
    state = callback_context.state
    rnd = state.get(ROUND_KEY, 0) + 1                      # the round in progress
    llm_request.contents.append(image_message(
        f"Round {rnd}. This is the CURRENT canvas, including everything you have drawn so far. {VIEW_LEGEND}",
        view_png_bytes(state[CANVAS_KEY])))
    log.info("painter round %d request: %s", rnd, summarize_request(llm_request))
    return None                                            # None = send the modified request


def critic_sees_canvas(callback_context: CallbackContext, llm_request: LlmRequest) -> None:
    """Critic, before its model call: the image is its ONLY content (subject and previous critique are in
    its instruction). Safe to replace everything: exit_loop sets skip_summarization, so the Critic makes
    one model call per round and has no tool turns of its own to keep."""
    state = callback_context.state
    rnd = state.get(ROUND_KEY, 0)                          # the Painter has just finished this round
    llm_request.contents = [image_message(
        f"Round {rnd}. This is the drawing to evaluate, exactly as it is now. {VIEW_LEGEND}",
        view_png_bytes(state[CANVAS_KEY]))]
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
