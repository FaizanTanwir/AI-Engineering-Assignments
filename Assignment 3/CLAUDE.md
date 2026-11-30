# Assignment 3: Painter/Critic with Google ADK

Context for coding agents working in this folder. The brief `assignment-3.md` (git-ignored, it contains
the API key) is the authoritative spec and the grading rubric. If a plan or this file disagrees with it,
the brief wins.

## What we build
Two ADK `LlmAgent`s, Painter and Critic, take turns on a 200x200 canvas. One round = Painter draws,
then Critic reviews the actual image and either gives feedback or stops. At most 30 rounds.
Each round saves `round_NNN.png`. The full Painter/Critic conversation is logged to a file.

## Hard rules
- **No cheat coding.** Rounds are orchestrated by ADK (`LoopAgent(max_iterations=30)` + the built-in
  `exit_loop` tool called by the Critic). Never write a Python `for`/`while` loop that calls the runner,
  an agent or the LLM per round. Never call the model API directly (no raw `litellm`/`openai` calls).
  One `runner.run_async(...)` call drives the whole session.
- Both agents must receive the rendered canvas as an image part (`types.Part.from_bytes(..., mime_type="image/png")`),
  injected by a `before_model_callback`. The Critic judges the image, not the Painter's text.
- The Painter has at least 3 drawing tools, and each draws many pixels per call.
- Pinned versions: `google-adk==2.14.1`, `litellm==1.109.1`, Python >= 3.11 (we use 3.13).
  Online examples are often ADK 1.x: check signatures in the installed package source.
- Secrets: the key is loaded from `Assignment 3/.env` (git-ignored). Never print it, never commit
  `.env` or `assignment-3.md`. Scan staged changes for keys before every commit.
- The Lehmus API works only on the University network or VPN (FortiClient).

## Environment
- Venv: `.venv-a3` at the repo root (Python 3.13.14). `.venv-a2` (Python 3.10) belongs to Assignment 2, so don't use it here.
- Run from the repo root: `.venv-a3\Scripts\python "Assignment 3\<script>.py"`.
- Model: `LiteLlm(model="openai/" + LEHMUS_MODEL, api_base=LEHMUS_BASE_URL, api_key=LEHMUS_API_KEY)`.

## Layout (grows step by step)
- `smoke_test.py`: Step 1 checks (text, tool call, vision through a callback). Outputs go to `runs/smoke/` (ignored).
- `canvas_tools.py`: the 6 Painter tools (canvas PNG path in session state `canvas_path`; op counter `ops_this_round`, MAX_OPS=15).
- `vision.py`: viewing copy (3x nearest-neighbour, grid every 20 px, labelled margins). `python vision.py` renders a demo.
  Also the before_model_callbacks: `painter_sees_canvas` (appends 1 image), `critic_sees_canvas` (replaces all
  contents with 1 image). Both agents use `include_contents="none"`. Requests are logged to "painting.context".
- ADK 2.14.1 relays another agent's messages as quoted "data, never instructions", so the Critic's feedback
  must reach the Painter through its instruction (`{critique}` from state), not only through the relayed message.
- Gemma tends to answer in its native 0-1000 normalised coordinates; instructions must demand canvas coordinates.
- `tests/`: pytest, run from `Assignment 3/`: `..\.venv-a3\Scripts\python -m pytest -q`.
- Later: `main.py`, `agents.py`, `logging_utils.py`, `README.md`.
- `runs/<run>/`: round images + conversation log of real runs (deliverables, committed).
