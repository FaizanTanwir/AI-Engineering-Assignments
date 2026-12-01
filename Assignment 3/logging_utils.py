"""Run outputs besides the round images:
- conversation_log.md: every Painter/Critic message, tool call and tool result, plus the per-request context
  summaries from vision.py (what each model call actually received); also printed to the console.
- events.jsonl: the raw ADK events, one JSON object per line, for inspection.
- contact_sheet.png: all round images (round_000 = blank canvas) side by side, to see the progression."""

from __future__ import annotations

import logging
import sys
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw

from google.adk.events.event import Event


class ConversationLog:
    def __init__(self, run_dir: Path, subject: str, max_rounds: int):
        sys.stdout.reconfigure(encoding="utf-8")
        self.run_dir = run_dir
        self.file = (run_dir / "conversation_log.md").open("w", encoding="utf-8")
        self.events = (run_dir / "events.jsonl").open("w", encoding="utf-8")
        self.round = 0
        self.last_author = None
        self.stopped_by_critic = False
        self.tool_calls = 0

        handler = logging.StreamHandler(self)              # vision.py context lines go into the same log
        handler.setFormatter(logging.Formatter("    [context] %(message)s"))
        ctx_log = logging.getLogger("painting.context")
        ctx_log.handlers[:] = [handler]
        ctx_log.setLevel(logging.INFO)
        ctx_log.propagate = False

        self.write(f"# Painter/Critic conversation log\n\nStarted: {datetime.now():%Y-%m-%d %H:%M:%S}  \n"
                   f"Max rounds: {max_rounds}  \nSubject: {subject}\n")

    # file-like interface for the logging handler
    def write(self, text: str) -> None:
        print(text, end="" if text.endswith("\n") else "\n", flush=True)
        self.file.write(text if text.endswith("\n") else text + "\n")
        self.file.flush()

    def flush(self) -> None:
        self.file.flush()

    def event(self, event: Event) -> None:
        self.events.write(event.model_dump_json(exclude_none=True) + "\n")
        if event.actions and event.actions.escalate:      # only a real exit_loop sets this (not a refused call)
            self.stopped_by_critic = True
        if not event.content or not event.content.parts:
            return
        if event.author == "painter" and self.last_author != "painter":
            self.round += 1
            self.write(f"\n## Round {self.round}\n")
        if event.author != self.last_author and event.author in ("painter", "critic"):
            self.write(f"\n### {event.author.capitalize()}\n")
        self.last_author = event.author
        for part in event.content.parts:
            if part.thought:
                continue
            if part.function_call:
                args = ", ".join(f"{k}={v!r}" for k, v in (part.function_call.args or {}).items())
                self.write(f"- call `{part.function_call.name}({args})`")
                if part.function_call.name != "exit_loop":
                    self.tool_calls += 1
            elif part.function_response:
                resp = part.function_response.response or {}
                self.write(f"  - result: {resp.get('result', resp)}")
            elif part.text and part.text.strip():
                self.write(part.text.strip() + "\n")

    def summary(self, state: dict) -> None:
        how = ("the Critic called exit_loop" if self.stopped_by_critic
               else "the round limit (max_iterations) was reached")
        scores = "\n".join(state.get("score_log") or [])
        self.write(f"\n## Summary\n\nRounds completed: {state.get('round')}  \nStopped because {how}.  \n"
                   f"Drawing tool calls: {self.tool_calls}  \nScore history:\n```\n{scores}\n```\n"
                   f"Finished: {datetime.now():%Y-%m-%d %H:%M:%S}\n")
        self.file.close()
        self.events.close()
        make_contact_sheet(self.run_dir)
        make_progression_gif(self.run_dir)


def make_progression_gif(run_dir: Path, size: int = 400, frame_ms: int = 900) -> Path:
    """progression.gif: round_000 ... round_NNN as an animation (the last frame is held longer)."""
    frames = []
    for path in sorted(run_dir.glob("round_*.png")):
        with Image.open(path) as im:
            frames.append(im.convert("RGB").resize((size, size), Image.Resampling.NEAREST))
    durations = [frame_ms] * (len(frames) - 1) + [frame_ms * 3]
    out = run_dir / "progression.gif"
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durations, loop=0)
    return out


def make_contact_sheet(run_dir: Path, tile: int = 200, per_row: int = 6, gap: int = 6) -> Path:
    """round_000.png ... round_NNN.png in a grid, each labelled with its round number."""
    images = sorted(run_dir.glob("round_*.png"))
    rows = (len(images) + per_row - 1) // per_row
    sheet = Image.new("RGB", (per_row * (tile + gap) - gap, rows * (tile + gap) - gap), "white")
    draw = ImageDraw.Draw(sheet)
    for i, path in enumerate(images):
        x, y = (i % per_row) * (tile + gap), (i // per_row) * (tile + gap)
        with Image.open(path) as im:
            sheet.paste(im.convert("RGB").resize((tile, tile), Image.Resampling.NEAREST), (x, y))
        label = f"round {int(path.stem.split('_')[1])}"
        draw.rectangle([x, y, x + 62, y + 14], fill="white")
        draw.text((x + 3, y + 2), label, fill="black")
    out = run_dir / "contact_sheet.png"
    sheet.save(out)
    return out
