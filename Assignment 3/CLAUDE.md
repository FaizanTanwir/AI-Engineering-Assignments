# Assignment 3: Painter/Critic with Google ADK

Context for coding agents working in this folder. The brief `assignment-3.md` (git-ignored, it contains the
API key) is the authoritative spec and grading rubric; if a plan or this file disagrees with it, the brief
wins. `README.md` documents the design and observations for the graders.

## Status (2026-12-01)
Complete. Submitted run: `runs/final/` (3 rounds, the Critic stopped with all acceptance checks passing).
108 offline tests pass. Change the design only together with the user; a new run must never overwrite
`runs/final/`.

## Hard rules
- **No cheat coding.** Rounds are run by ADK: `LoopAgent(max_iterations=30)` with Painter then Critic; the
  Critic ends the loop with the built-in `exit_loop` tool. Never add a Python loop that calls the runner, an
  agent or the model per round; never call the model API directly. `main.py` makes one `run_async` call.
- Callbacks may do bookkeeping, measure the canvas and enforce the rules that come with a stop, but must never
  stop the loop themselves or draw anything.
- Both agents receive the rendered canvas as image parts via `before_model_callback`; the Critic sees only
  images (plus facts measured from the pixels), never the Painter's text.
- The subject describes what to draw and a layout in words; no coordinates or drawing commands in it.
- Pinned: `google-adk==2.14.1`, `litellm==1.109.1`, Python >= 3.11 (we use 3.13). Online examples are often
  ADK 1.x: check signatures in the installed package source.
- Secrets: key in `Assignment 3/.env` (git-ignored). Never print it; never commit `.env` or the brief. Scan
  staged changes for keys before every commit. Lehmus needs the University network or VPN.

## Environment
- Venv `.venv-a3` at the repo root (Python 3.13.14); `.venv-a2` (3.10) belongs to Assignment 2.
- Run from the repo root: `.venv-a3\Scripts\python "Assignment 3\main.py" [--rounds N] [--out NAME]`.
- Tests: `.venv-a3\Scripts\python -m pytest -q "Assignment 3"` (`conftest.py` skips the live `smoke_test.py`).
- Model: `LiteLlm(model="openai/" + LEHMUS_MODEL, api_base=..., api_key=...)`; both agents temperature 0,
  seed 42. The server is still not fully deterministic (runs diverge after a few calls).

## Layout
- `agents.py`: SUBJECT (layout in words + 6 acceptance checks), PAINTER/CRITIC instructions, callbacks (round
  bookkeeping, score history + progress note, stop guardrail `check_before_exit`, repair of text-written
  `exit_loop` calls), `build_studio()`.
- `canvas_tools.py`: 5 tools (rectangle, ellipse, line, polygon, flood fill); validation, 15 calls per round
  (the limit ends the turn via skip_summarization), repeat guard, 10% change cap after round 1.
- `vision.py`: 3x gridded view; `painter_sees_canvas` (1 image), `critic_sees_canvas` (BEFORE + NOW, keeps only
  its own exit_loop turns); pixel facts: CANVAS COLOURS, MEASURED CHANGE, OBJECTS (`scene_report`).
- `main.py`, `logging_utils.py`: run folder, session state, conversation_log.md, events.jsonl,
  contact_sheet.png, progression.gif. `runs/live_view.png` mirrors what the agents see (ignored).
- `runs/<timestamp>/`: trial runs (git-ignored); `runs/final/`: the submitted run (committed).
- `docs/`: contact sheets of three trial runs used as evidence in the README.
- `smoke_test.py`: live checks (text, tool call, image input, loop context); `tests/`: offline tests.

## Lessons from testing (why the design looks like this)
- Roles: the Critic says WHAT to change and WHERE; the Painter designs HOW (shapes, coordinates) and checks
  placements numerically. When the Critic wrote exact tool calls, its shapes were worse (a flat bar roof).
- Exact coordinates in the subject made the Critic move correct objects to match the numbers.
- The Critic sees flaws when asked specific questions, but one holistic judgement is lenient: hence the yes/no
  acceptance checks and "STOP only when all are yes".
- Gemma misjudges exact colours, sizes and thin objects: hence the pixel-measured facts for both agents.
- ADK 2.14.1 relays other agents' messages as quoted "data, never instructions": the critique reaches the
  Painter through `{critique?}` in its instruction.
- Gemma sometimes writes tool calls as text (`call:exit_loop{}`, `exit_loop()`, `exit_loop`).
