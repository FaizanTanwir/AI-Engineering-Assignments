"""Viewing copy of the canvas for the vision model.

A 200x200 image is tiny for a vision model, and without a reference frame the model must guess
coordinates. The viewing copy is therefore:
- scaled up SCALE times with nearest-neighbour resampling (pixels stay sharp, colours unchanged);
- overlaid with a light, semi-transparent grid every GRID canvas pixels;
- framed by a margin with the grid lines' canvas coordinates as labels (0, 20, ..., 200).

Both agents see this view, so they share one coordinate system: the Critic can say "move the sun to
(160, 40)" and the Painter can act on it. The clean 200x200 canvas stays the artwork (round_NNN.png).
The model-facing callbacks that inject this image are added in a later step.
"""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from canvas_tools import SIZE, load_canvas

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
