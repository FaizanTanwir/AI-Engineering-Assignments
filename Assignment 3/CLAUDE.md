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
- `canvas_tools.py`: the 5 Painter tools (erase_area removed: it left white holes) (canvas PNG path in session state `canvas_path`; op counter `ops_this_round`, MAX_OPS=15).
- `vision.py`: viewing copy (3x nearest-neighbour, grid every 20 px, labelled margins). `python vision.py` renders a demo.
  Also the before_model_callbacks: `painter_sees_canvas` (appends 1 image), `critic_sees_canvas` (replaces all
  contents with the image(s): NOW, plus BEFORE from round 2). Both agents use `include_contents="none"`. Requests are logged to "painting.context".
- ADK 2.14.1 relays another agent's messages as quoted "data, never instructions", so the Critic's feedback
  must reach the Painter through its instruction (`{critique}` from state), not only through the relayed message.
- Gemma tends to answer in its native 0-1000 normalised coordinates; instructions must demand canvas coordinates.
- `tests/`: pytest, run from `Assignment 3/`: `..\.venv-a3\Scripts\python -m pytest -q`.
- `agents.py`: SUBJECT (with rough composition), both instructions (ROLE, SUBJECT, inputs, rules, output
  format, stop rule, fallback, EXAMPLE), bookkeeping callbacks, `build_studio()` -> LoopAgent.
- `main.py`: one `runner.run_async()` call; `--rounds N` for tests (default 30). `logging_utils.py` writes
  `runs/<timestamp>/conversation_log.md`.
- Tools refuse an identical call repeated within a round (`calls_this_round`), seen as a 7x loop in testing.
- After round 1, flood_fill may change at most 15% of the canvas (one fill wiped 30% in testing).
- Critic gets BEFORE (previous round_NNN.png) + NOW images from round 2; `progress_note` (score trend + "wrote STOP
  but did not call exit_loop") is computed by callbacks; the Critic still decides. Subject has a rough composition.
- Each image comes with CANVAS COLOURS (exact hex on the canvas) and, for the Critic from round 2, a MEASURED CHANGE
  line (pixels changed + bbox), both computed from the images; guessed colours left patches in testing.
- Critic after_model_callback marks rounds whose reply had text (`critique_round`); a bare exit_loop is logged
  as "no new feedback text", never re-scored.
- Stop guardrail (before_tool_callback check_before_exit): refuses exit_loop in rounds 1-2, with DECISION: CONTINUE,
  or without SEEN/SCORES/WHAT TO CHANGE; max 2 refusals per round. Gemma text call "call:exit_loop{}" is repaired
  into a structured call (after_model_callback). Op limit sets skip_summarization (ends Painter turn).
  After round 1 any single tool call is capped at 10% of the canvas. Repeated NEXT STEPS reported in progress_note.
- Outputs per run: round_000..NNN.png, conversation_log.md, events.jsonl, contact_sheet.png.
- Roles (2026-12-01): the Critic describes WHAT/WHERE (no tool calls, no exact corners); the Painter designs shapes and
  coordinates and checks placements with its own numbers. Both get OBJECTS ON THE CANVAS (vision.scene_report:
  connected colour regions with bbox) because Gemma misjudges exact colours/sizes/thin objects. Temperature 0 +
  seed 42 for both agents; the Lehmus server is still not fully deterministic (runs diverge after ~5 calls).
- Later: `README.md`.
- `runs/<timestamp>/`: trial runs (git-ignored). `runs/final/` (`main.py --out final`): the submitted run,
  the only run folder that is committed. `runs/live_view.png`: live view of the current run (ignored).
