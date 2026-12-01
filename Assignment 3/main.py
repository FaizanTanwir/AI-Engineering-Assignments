"""Run the Painter/Critic studio once.

Usage (repo root, VPN on):
    .venv-a3\\Scripts\\python "Assignment 3\\main.py"              # up to 30 rounds
    .venv-a3\\Scripts\\python "Assignment 3\\main.py" --rounds 3   # short test run

Output: Assignment 3/runs/<timestamp>/round_001.png, round_002.png, ..., canvas.png (working file)
and conversation_log.md.

There is exactly ONE runner.run_async() call. The `async for` only streams the events of that single run
into the log; the rounds themselves are driven by ADK's LoopAgent (see agents.py).
"""

from __future__ import annotations

import argparse
import asyncio
import socket
import sys
import warnings
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import os  # noqa: E402

from dotenv import load_dotenv  # noqa: E402

load_dotenv(HERE / ".env")
warnings.filterwarnings("ignore", category=DeprecationWarning)   # LoopAgent deprecation notice in ADK 2.14.1

from google.adk.runners import InMemoryRunner  # noqa: E402
from google.genai import types  # noqa: E402

import canvas_tools as ct  # noqa: E402
import vision  # noqa: E402
from agents import MAX_ROUNDS, SUBJECT, build_studio  # noqa: E402
from logging_utils import ConversationLog  # noqa: E402

APP, USER = "painting_studio", "student"


def check_network() -> None:
    host = urlparse(os.environ["LEHMUS_BASE_URL"]).hostname
    try:
        socket.create_connection((host, 443), timeout=5).close()
    except OSError as exc:
        sys.exit(f"Cannot reach {host}:443 ({exc}). Connect to the University VPN and retry.")


LIVE_VIEW = HERE / "runs" / "live_view.png"   # fixed path: keep it open in VS Code to watch a run live


async def run(max_rounds: int, subject: str, out: str | None) -> Path:
    run_dir = HERE / "runs" / (out or datetime.now().strftime("%Y%m%d-%H%M%S"))
    if run_dir.exists() and any(run_dir.iterdir()):
        sys.exit(f"{run_dir} already exists and is not empty; choose another --out name.")
    canvas = ct.new_canvas(run_dir / "canvas.png")
    ct.new_canvas(run_dir / "round_000.png")            # the blank starting canvas, for the progression
    log = ConversationLog(run_dir, subject, max_rounds)
    LIVE_VIEW.write_bytes(vision.view_png_bytes(canvas))
    print(f"Watch live: open {LIVE_VIEW} in VS Code (it refreshes before every model call).\n")

    runner = InMemoryRunner(agent=build_studio(max_rounds), app_name=APP)
    session = await runner.session_service.create_session(app_name=APP, user_id=USER, state={
        "subject": subject, ct.CANVAS_KEY: str(canvas), "run_dir": str(run_dir),
        vision.ROUND_KEY: 0, "critique": "", "score_history": "", "quality_history": [], "progress_note": "", "score_log": [],
        vision.LIVE_KEY: str(LIVE_VIEW),
    })
    async for event in runner.run_async(
        user_id=USER, session_id=session.id,
        new_message=types.Content(role="user", parts=[types.Part(text=f"Paint this subject: {subject}")]),
    ):
        log.event(event)

    final = await runner.session_service.get_session(app_name=APP, user_id=USER, session_id=session.id)
    log.summary(final.state)
    print(f"\nImages and log saved in {run_dir}")
    return run_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Painter/Critic drawing studio (Google ADK)")
    parser.add_argument("--rounds", type=int, default=MAX_ROUNDS, help=f"max rounds, 1-{MAX_ROUNDS}")
    parser.add_argument("--subject", default=SUBJECT, help="subject prompt")
    parser.add_argument("--out", help="run folder name under runs/ (default: a timestamp); use 'final' for "
                                      "the submitted run, the only run folder that is committed")
    args = parser.parse_args()
    if not 1 <= args.rounds <= MAX_ROUNDS:
        parser.error(f"--rounds must be between 1 and {MAX_ROUNDS}")
    check_network()
    asyncio.run(run(args.rounds, args.subject, args.out))


if __name__ == "__main__":
    main()
