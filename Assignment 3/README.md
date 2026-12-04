# Assignment 3: Painter/Critic agents with Google ADK

* Student name: Muhammad Faizan Tanveer 
* Student ID: 2509524
* GitHub Link (Code, Output, Logs, Markdowns): https://github.com/FaizanTanwir/AI-Engineering-Assignments/tree/main/Assignment%203

Two Google ADK agents draw a picture together on a 200×200 canvas. The **Painter** draws with drawing tools; the **Critic** looks at the rendered image, checks it against the subject and gives structured feedback, or stops the process. One round is Painter, then Critic. ADK's `LoopAgent` runs the rounds (at most 30), and the Critic ends the loop by calling ADK's built-in `exit_loop` tool. Both agents use Gemma4 26B on Lehmus through ADK's LiteLLM integration.

![Final run, round by round](runs/final/progression.gif)

*Final run (`runs/final/`): blank canvas → round 1 block-in → round 2 roof, windows, door and half-set sun → round 3 trees. The Critic stopped after round 3.*

## Deliverables

| Deliverable | Where |
|---|---|
| Source code | `main.py` (entry point), `agents.py`, `canvas_tools.py`, `vision.py`, `logging_utils.py`; tests in `tests/` |
| Pinned requirements | `requirements.txt` (`google-adk==2.14.1`, `litellm==1.109.1`, …) |
| Image of every round | `runs/final/round_001.png` … `round_003.png` (`round_000.png` = the blank canvas) |
| Full Painter/Critic conversation log | `runs/final/conversation_log.md` (every message, tool call, tool result and what each model call received); raw ADK events in `runs/final/events.jsonl` |
| Progression | `runs/final/contact_sheet.png`, `runs/final/progression.gif` |
| README | this file |

## How to run

1. **Python 3.11 or newer** (tested with 3.13.14). From the repository root:
   ```bash
   python -m venv .venv-a3
   .venv-a3\Scripts\pip install -r "Assignment 3/requirements.txt"      # Windows (Linux/macOS: .venv-a3/bin/pip)
   .venv-a3\Scripts\python -c "import google.adk; print(google.adk.__version__)"   # 2.14.1
   ```
2. **Credentials.** Copy `Assignment 3/.env.example` to `Assignment 3/.env` and fill in `LEHMUS_API_KEY` from the assignment brief (`LEHMUS_BASE_URL` and `LEHMUS_MODEL` are prefilled). `.env` is git-ignored and was never committed.
3. **VPN.** Lehmus is reachable only from the University network or VPN. `main.py` checks the connection first and stops with a clear message if it is down.
4. **Run** (from the repository root):
   ```bash
   .venv-a3\Scripts\python "Assignment 3\main.py"                 # up to 30 rounds, output in runs/<timestamp>/
   .venv-a3\Scripts\python "Assignment 3\main.py" --out final     # the submitted run, output in runs/final/
   ```
   Flags: `--rounds N` (cap, 1–30, default 30; e.g. `--rounds 3` for a quick test), `--out NAME` (run folder), `--subject "..."` (another subject).
   A run takes 1–3 minutes when the Lehmus server is not busy. To **watch it live**, open `Assignment 3/runs/live_view.png` in VS Code: it is the image the agents receive and refreshes before every model call.
5. **Tests** (offline, no model needed): `.venv-a3\Scripts\python -m pytest -q "Assignment 3"` → 108 tests. `smoke_test.py` contains the live checks used while building (text, tool call, image input, context of a real loop).

## Subject prompt

```
A dark maroon Finnish summer cottage with a dark grey triangular (gable) roof, two white windows and a brown
wooden door between them, standing on a rich green grassy shore beside a calm dark-teal lake (about #017371);
three tall trees with brown trunks (about #8B5A2B), each with one round dark-green leafy crown (about #0B5D1E,
clearly darker than the grass) sitting on top of its trunk, high up in the sky; and an orange evening sun
setting into the lake in a pink-orange sky.
Layout: the sky in the upper half, the lake as a band across the middle, the grassy shore at the bottom; the
cottage on the shore on the left; the three trees side by side on the shore on the right, their crowns in the
sky above the lake; the setting sun between the cottage and the trees, half sunk: only its upper half shows,
sitting on the lake's top edge, and the lower half is hidden by the lake.
Acceptance checks (the drawing is finished only when all are yes):
1. The roof is a triangle centred over the cottage walls, as wide as the walls, with no overhang on one side only.
2. Both windows and the door are on the cottage wall; the door is between the windows and ends at the bottom of the wall.
3. The sun is a half circle on the lake's top edge: no orange below that edge, the part below the edge is lake
   colour (no sky-coloured patch in the lake), and no gap between sun and lake.
4. The trees are clearly taller than the cottage (about twice its height), and each crown touches the top of its own trunk.
5. The three trees are separate, and the crowns are clearly darker than the grass.
6. There are no leftover copies, stray marks or holes anywhere.
```

The subject says **what** to draw, the colours and a **layout in words**, like an art director's brief. It contains no coordinates and no drawing commands: every shape, size and position is decided by the agents. The acceptance checks define "finished" (see *Observations* for why they exist).

## Architecture

```mermaid
flowchart LR
    U([user message: subject]) --> L
    subgraph L["LoopAgent painting_studio (max_iterations = 30)"]
        direction LR
        P["Painter (LlmAgent)<br/>5 drawing tools"] --> C["Critic (LlmAgent)<br/>tool: exit_loop"]
        C -- "critique in session state<br/>(next round)" --> P
    end
    P <-- "load / draw / save" --> K[(canvas.png)]
    K -. "before_model_callback:<br/>gridded image" .-> P
    K -. "before_model_callback:<br/>BEFORE + NOW images" .-> C
    P -- "after_agent_callback:<br/>round += 1, save round_NNN.png" --> R[(runs/…/round_NNN.png)]
    C -- "exit_loop → escalate" --> E([end])
```

- **One round = one `LoopAgent` iteration** = Painter, then Critic. `main.py` makes **one** `runner.run_async()` call; the `async for` around it only streams events into the log. No Python loop calls the runner, an agent or the model per round (requirement 7).
- **Shared state** (ADK session state): `subject`, `round`, `critique` (the Critic's `output_key`) and a few bookkeeping keys. The instructions read them through ADK placeholders (`{subject}`, `{critique?}`, …).
- **Deterministic bookkeeping in callbacks, judgement in the LLMs.** Callbacks count rounds, save `round_NNN.png` after every Painter turn (even if it drew nothing), reset the tool budget, and keep a score history for the Critic.
- **Why `LoopAgent` and not `Workflow`:** the brief names `LoopAgent`, `max_iterations` and `exit_loop`, and the version is pinned. With `exit_loop` the Critic itself ends the loop through a tool call, the most literal reading of "the Critic decides when to stop". A `Workflow` would parse the Critic's text in a routing function, so the stop decision would sit in code. `LoopAgent` prints a `DeprecationWarning` in ADK 2.14.1, which the brief allows.

## Design pattern and why

**Reflection / evaluator–optimizer:** a generator (Painter) and an independent evaluator (Critic) alternate until the evaluator is satisfied. The Painter also runs its own **ReAct** loop inside each round: it calls tools, sees the updated canvas after each batch of calls (the image is re-injected before every model call), and continues.

- **Why two agents, not one that critiques itself:** a model judging its own work tends to approve it; separate instructions and a separate context give an independent judgement.
- **Why not a supervisor or group chat:** there are two roles with a fixed order. An LLM choosing the next speaker adds cost and unpredictability without benefit.
- **Division of labour** (from testing, see *Observations*): the **Critic says what should change and where**, relative to what is already drawn ("a triangular dark grey roof on top of the walls, as wide as the walls"); the **Painter decides how**: it designs shapes and coordinates and checks placements with its own numbers. The picture is built step by step: the Painter blocks in the big masses in round 1, and the Critic adds the parts round by round.

**Agent instructions** (in `agents.py`): both state that the agent is an AI and its purpose, then the subject, what the agent receives, its rules, the output format, fallbacks and an example. The Critic answers in a fixed format: `SEEN` (each element present or missing), `CHECKS` (every acceptance check yes/no with what is wrong), `SCORES` (fidelity, composition, colour, detail, progress, 1–5), `WHAT WORKS`, `WHAT TO CHANGE`, `NEXT STEPS`, `DECISION`. This covers the brief's "what works well, what should be changed, and specific suggestions for the next iteration". A fixed text format rather than `output_schema`: the Painter reads the critique as text, and structured output through LiteLLM to Lehmus was an untested risk.

## Tools and why

Five tools in `canvas_tools.py`, each drawing many pixels per call:

| Tool | Used for |
|---|---|
| `draw_rectangle(x1, y1, x2, y2, color, filled)` | sky, lake, shore, walls, windows, door |
| `draw_ellipse(cx, cy, rx, ry, color, filled)` | sun, tree crowns |
| `draw_line(x1, y1, x2, y2, color, thickness)` | trunks |
| `draw_polygon(points, color, filled)` | roof (flat list `[x1, y1, x2, y2, …]`) |
| `flood_fill(x, y, color)` | filling or recolouring a connected region |

- **The canvas lives on disk.** Every tool loads the PNG, draws with Pillow and saves it, so the picture never depends on what the model remembers.
- **Flat arguments** (int, str, bool) and docstrings that state the coordinate system: the docstring is the tool description the model reads. Gemma made structured calls reliably with these signatures (3/3 in the smoke test).
- **Validate, never crash.** Bad colours or numbers return an error message the model can act on (`"Error: Invalid color … Nothing was drawn."`); numbers such as `40.0` or `"40"` and stray quotes around colours are accepted. Shapes partly outside the canvas are clipped by Pillow, not squashed.
- **Feedback in every result:** the number of pixels changed, with a warning at 0 ("already there, or off the canvas").
- **Guardrails inside the tools** (from testing): at most 15 calls per round (reaching the limit ends the Painter's turn through ADK's `skip_summarization`); an identical call repeated within a round is refused (a 7× loop was seen); after round 1 a single call may change at most 10% of the canvas (one fill once repainted 30%).
- **Why five and not six:** an `erase_area` tool (rectangle to white) was removed. This scene has no white background, so every erase left a white hole; painting over with the surrounding colour does the same job.

## Multimodality: both agents see the canvas

- A tool result can only be text, so the image enters through a **`before_model_callback`**, which runs before **every** model call and appends the canvas as an image part (`types.Part.from_bytes(..., mime_type="image/png")`). LiteLLM converts it to the OpenAI `image_url` format (verified in `google/adk/models/lite_llm.py` and with a smoke test that described two test images correctly).
- The agents get a **viewing copy**: the canvas enlarged 3× (nearest neighbour, colours unchanged) with a light grid every 20 px and coordinate labels in the margin, so both share one coordinate system and the Painter does not guess positions. The clean 200×200 canvas is saved as the artwork (`round_NNN.png`).
- **Painter:** one fresh image of the current canvas before each model call, so it sees the effect of its own tool calls within the round.
- **Critic:** from round 2, two images: **BEFORE** (the previous round's image) and **NOW**, so it can see what changed.
- **Facts measured from the pixels** come with each image: the exact colours on the canvas, the pixels changed since BEFORE, and every connected colour region with its bounding box (`OBJECTS ON THE CANVAS`). They come from the image itself, never from the Painter's words. Gemma recognises *what* is drawn well but misjudges exact colours and positions (it once called an `#FFA500` sun yellow for three rounds); the numbers let both agents be precise.
- **Evidence:** every model call is summarised in the log, for example `[context] critic round 2 request: 1 contents: user[text,image,text,image] | images=2`.

## Context isolation

Both agents use `include_contents="none"`, so ADK passes only the current turn, never earlier rounds (30 rounds of images would overflow the context).

- **The Critic judges pixels, not claims:** its callback replaces the whole request with the image message(s), so it never reads what the Painter says it drew. Its subject, previous feedback and score history reach it through its instruction. (After a refused `exit_loop` its own tool call and the refusal are kept, so it can react to them.)
- **The Painter** sees its own tool calls of the current round and the latest image. The Critic's feedback reaches it through `{critique?}` in its **instruction**. This matters in ADK 2.14.1: a message from another agent is passed on as quoted text marked "data, never instructions", so feedback delivered only that way could be treated as optional.

## Stop conditions

- **Hard cap:** `LoopAgent(max_iterations=30)`.
- **The Critic decides:** it calls `exit_loop`, which sets `escalate=True` and ends the loop. Its stop rule: from round 3, stop when every acceptance check is yes, or when the scores have not improved for 3 rounds (a progress note computed from its score history tells it so).
- **A guardrail on stopping** (`before_tool_callback`): `exit_loop` is refused, with the reason sent back to the Critic, when it comes in rounds 1–2, together with `DECISION: CONTINUE`, without the full output format, or while its own CHECKS line contains a "no". The Critic then looks again and decides again. At most two refusals per round, so it cannot loop. The guardrail never stops the loop itself; it only enforces the rules that come with a stop.
- **Repair of a malformed call:** Gemma sometimes writes the tool call as plain text (`call:exit_loop{}`, `exit_loop()`), which the server does not turn into a structured call. An `after_model_callback` converts exactly these forms into a real `exit_loop` call. The decision is the Critic's own; only its format is repaired, and the guardrail still checks it.

## Observations

### The final run (`runs/final/`)

| Round | Painter | Critic checks | Decision |
|---|---|---|---|
| 1 | blocked in the sky, lake, shore, cottage walls and a full orange sun on the horizon (5 tool calls) | all 6 failing: no roof, windows or door; full sun instead of a half sun; no trees | continue |
| 2 | gable roof as wide as the walls, two windows, door between them; sun redrawn on the lake's edge and its lower half covered with lake colour (6 calls) | 1–3 and 6 pass; 4 and 5 fail: trees missing | continue |
| 3 | three brown trunks with one dark-green crown on each (6 calls) | all 6 pass | stop (the first `exit_loop` lacked the full format and was refused; the second, in full format, ended the loop) |

**What went well:** the picture is built visibly step by step and nothing that was right got worse. The Critic's feedback was specific and the Painter carried it out within one round each time. The half-set sun shows the role split: the Critic said *what* was wrong ("a full circle, not a half circle on the lake's edge"); the Painter designed the fix itself (circle on the edge, then a lake-coloured rectangle over its lower half).

**What could be better:** the picture is simple by design (flat shapes, no texture), the trees stand close together, and the sun is small in relation to the trees. These are within the acceptance checks, so the Critic stopped.

### What went wrong in the 31 trial runs, and what we changed

Each problem below was found in the conversation logs. The fixes are in the code with a comment pointing to the observation.

1. **The layout drifted and the canvas filled with copies** ([first full 30-round run](docs/trial1_first_30_round_run.png)). The Critic invented new positions every round, its coordinates for existing objects were 10–30 px off, and it repeated steps that had been carried out because it could not tell what had changed. One flood fill repainted 30% of the canvas. → BEFORE/NOW images, the pixel measurements, a change cap per tool call, and a layout in the subject.
2. **Exact coordinates in the subject made things worse** ([run](docs/trial2_exact_coordinates.png)). With every position given as numbers, the Painter's first round was already nearly right; the Critic then measured it against the numbers ("the sun is off its target (110, 65)") and moved correct objects, and each move (remove, redraw) damaged something. → the layout is described in words only, and the Critic judges whether things look right.
3. **The Critic designed shapes worse than the Painter** ([run](docs/trial3_critic_designs_shapes.png)). When NEXT STEPS had to be exact tool calls, the roof became "a dark grey rectangle from (20,130) to (70,140)", a flat bar. → the Critic describes what and where; the Painter designs how.
4. **The Critic approved flawed pictures.** It stopped with all 5s while a roof was shifted and the sun overlapped the lake. A direct test settled whether it was "blind": asked specific questions about the same image, the same model answered correctly ("the roof is shifted to the left by 10 pixels"; "the sun extends from y=80 down to y=105, while the lake begins at y=100"). It sees the flaws; one holistic judgement made it lenient. → six yes/no **acceptance checks** answered every round; STOP only when all are yes. This mirrors LLM-as-judge practice, where separate specific criteria (as in Ragas metrics) are more reliable than one overall score.
5. **Too-small details failed:** birch bark markings (3 px marks landed beside 5 px trunks), white window frames and pier planks led to contradictory feedback and overdrawn marks. → the subject was simplified to details that are visible at 200×200.
6. **Stopping was unreliable:** the Critic decided STOP in text but did not call the tool (or wrote the call as text), called `exit_loop` while writing CONTINUE, or stopped without listing flaws. → the stop guardrail and the repair of text-written calls.
7. **Smaller fixes:** guessed colours left visible patches (→ exact colour list); the Painter repainted the background over objects (→ change cap and "no full repaints"); trunks drawn over crowns (→ drawing-order rule); the Critic asked to "refine" correct shapes and deadlocked for 18 rounds (→ "flat shapes are the style"; repeated steps are reported to it).

### How the Critic behaved, and the limits of the model

- With specific checks the Critic is precise and fair; with one overall judgement it was lenient and approved too early. Its eye is good for *what* is in the picture and weaker for exact colours, sizes and thin objects, which is why the measured facts help.
- Gemma's tool calling was reliable for drawing (structured calls with valid arguments), but the stop call was sometimes written as text.
- **Runs differ.** Both agents use temperature 0 and a fixed seed (42), which narrowed the variation, but two runs of the same code were identical only for the first five tool calls: the Lehmus server is not fully deterministic. A single run can therefore not prove or disprove a change; we judged changes by whether the mechanisms held across runs.
- The Lehmus server was sometimes slow (one model call waited more than 10 minutes), so the running time of a run varies.

## Agent design canvas (Lecture 4)

**Problem framing**

| Field | Content |
|---|---|
| Users and stakeholders | Course graders and the student, observing how an iterative two-agent drawing system behaves |
| Purpose | Produce a recognisable 200×200 drawing of the subject through rounds of drawing and visual critique |
| Scope | In: drawing with primitive shapes, visual feedback, at most 30 rounds. Out: image-generation models, manual edits. Should not: draw single pixels, change correct parts, judge from text instead of the image, loop without stopping |
| Tasks | Block in the scene; add parts; check the image against the subject; give actionable feedback; decide when to stop |
| Challenges | Spatial precision of a vision model at small scale; tool calls written as text; lenient self-assessment; nondeterministic inference |
| Human in the loop | None while running (the brief requires a fully agentic system); a human reviews the result afterwards |
| Success criteria | A valid PNG every round; all acceptance checks pass; feedback carried out in the next round; stop by the Critic; no errors; at most 30 rounds |
| Data sources | Subject prompt (session state); the canvas PNG |

**Agents**

| Agent | Purpose | Inputs | Success / stop | Capabilities | Memory | Guardrails |
|---|---|---|---|---|---|---|
| Painter | Draw and fix the canvas | Subject, latest critique, current canvas image with measured facts | NEXT STEPS carried out, short factual summary | 5 drawing tools | Latest critique (state); the canvas file is its long-term memory | Coordinate and colour validation, 15 calls per round, repeat guard, 10% change cap |
| Critic | Visual evaluation and stop decision | Subject, round, its previous feedback and scores, BEFORE and NOW images with measured facts | Structured feedback every round; `exit_loop` when all checks pass | `exit_loop` | Previous critique and score history (state) | Sees only images; fixed output format; stop guardrail |

## Code layout

| File | Content |
|---|---|
| `main.py` | Entry point: run folder, blank canvas, session state, one `run_async` call |
| `agents.py` | Subject, both instructions, the callbacks (round bookkeeping, scores, stop guardrail, text-call repair) and `build_studio()` |
| `canvas_tools.py` | The five drawing tools and their guardrails |
| `vision.py` | Viewing copy, image injection callbacks, pixel measurements |
| `logging_utils.py` | Conversation log, raw events, contact sheet, progression GIF |
| `smoke_test.py` | Live checks used while building (text, tool call, image input, loop context) |
| `tests/` | 108 offline tests |
| `CLAUDE.md` | Context file for the coding agent used in this assignment |

## AI use

Claude (claude.ai) was used to study the lecture material and to plan the assignment step by step; Claude Code was used to implement, test and debug the code and to draft this README, under my direction: I ran the system, reviewed every run and its images, decided the subject and the colours, and pointed out the problems that led to the main design changes. The design decisions and observations above come from our runs and logs.
