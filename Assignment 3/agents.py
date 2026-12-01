"""Painter and Critic agents, the round bookkeeping callbacks, and the LoopAgent that runs the rounds.

Design pattern: reflection / evaluator-optimizer. The Painter (generator) draws with tools in its own
ReAct loop; the Critic (evaluator) sees only images and returns structured feedback. A LoopAgent
alternates them; the Critic ends the loop by calling ADK's built-in exit_loop tool, and
max_iterations is the hard cap. No Python loop drives the rounds.

Session state (set in main.py before the run, then maintained by the callbacks):
  subject          drawing subject incl. a rough composition, read by both instructions
  canvas_path      the canvas PNG the tools draw on       run_dir          where round_NNN.png files go
  round            completed rounds (Painter after_agent) ops_this_round / calls_this_round  tool guardrails
  critique         the Critic's latest reply (output_key) score_history    one SCORES line per round
  quality_history  fidelity+composition+colour per round  progress_note    stagnation fact for the Critic
  painter_summary  the Painter's latest reply (output_key, for the log only)
"""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

from google.adk.agents import LlmAgent, LoopAgent
from google.adk.agents.callback_context import CallbackContext
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools import exit_loop
from google.genai import types

import canvas_tools as ct
import vision

MAX_ROUNDS = 30

# The subject says WHAT to draw, its colours and a layout in words, like an art director's brief; it gives no
# coordinates. History from testing: without any layout the Critic invented new positions every round and
# copies piled up; with exact coordinates it did the opposite: round 1 was already "complete", and the
# Critic, measuring the drawing against the numbers ("the sun is off its target (110, 65)"), moved correct
# objects and ruined them. A layout in words keeps the scene stable and leaves the judging to the Critic.
# Details too small for 200x200 were dropped (window frames, pier planks, birch markings, the pier itself);
# colours follow the user's choices; hex values steer colours, never shapes or positions.
SUBJECT = (
    "A dark maroon Finnish summer cottage with a dark grey triangular (gable) roof, two white windows and a "
    "brown wooden door between them, "
    "standing on a rich green grassy shore beside a calm dark-teal lake (about #017371); three tall trees with "
    "brown trunks (about #8B5A2B), each with one round dark-green leafy crown (about #0B5D1E, clearly darker "
    "than the grass) sitting on top of its trunk, high up in the sky; and an orange evening sun setting into the "
    "lake in a pink-orange sky.\n"
    "Layout: the sky in the upper half, the lake as a band across the middle, the grassy shore at the bottom; "
    "the cottage on the shore on the left; the three trees side by side on the shore on the right, their "
    "crowns in the sky above the lake; the setting sun between the cottage and the trees, half sunk: only its "
    "upper half shows, sitting on the lake's top edge, and the lower half is hidden by the lake.\n"
    "Acceptance checks (the drawing is finished only when all are yes):\n"
    "1. The roof is a triangle centred over the cottage walls, as wide as the walls, with no overhang on one side only.\n"
    "2. Both windows and the door are on the cottage wall; the door is between the windows and ends at the bottom of the wall.\n"
    "3. The sun is a half circle on the lake's top edge: no orange below that edge, the part below the edge is lake "
    "colour (no sky-coloured patch in the lake), and no gap between sun and lake.\n"
    "4. The trees are clearly taller than the cottage (about twice its height), and each crown touches the top of its own trunk.\n"
    "5. The three trees are separate, and the crowns are clearly darker than the grass.\n"
    "6. There are no leftover copies, stray marks or holes anywhere."
)
# The acceptance checks exist because a direct test showed the Critic is not blind: asked specific questions
# about the same image, Gemma answered correctly (roof shifted 10 px left; sun overlapping the lake; trees
# barely taller than the cottage). In one holistic judgement it only checked presence and approved. Specific
# yes/no checks make its judgement reliable (LLM-as-judge practice; cf. separate metrics in Ragas).

# --------------------------------------------------------------------------------------------- instructions
# {subject}, {round}, {critique?}, {score_history?} and {progress_note?} are ADK state placeholders
# ("?" = may be empty). The examples contain no curly braces, so ADK never mistakes them for placeholders.

PAINTER_INSTRUCTION = """\
ROLE
You are the Painter, an AI drawing agent (not a human) in a two-agent painting studio. You draw the SUBJECT \
on a 200x200 pixel canvas using only your drawing tools, and you improve the drawing round by round. After \
each round the Critic, another AI agent, looks at your canvas and gives you feedback.

SUBJECT
{subject}

WHAT YOU SEE
Before each of your steps you receive an image of the CURRENT canvas, enlarged 3x, with a grey grid every \
20 px and canvas coordinates as numbers in the margin. The grid and margin are not part of the drawing. \
Coordinates are integers 0-199: (0,0) is the top-left, x grows to the right, y grows downwards. Read positions \
from the margin numbers; never use 0-1000 or other normalised coordinates.

CRITIC FEEDBACK FROM THE PREVIOUS ROUND (empty in round 1):
{critique?}

HOW TO WORK
- You build the picture step by step together with the Critic. Round 1: block in only the big masses, \
following the layout in the SUBJECT, back to front: the background areas (sky, lake, shore), then one plain \
shape for each large object (the cottage walls, the tree trunks, the sun). Leave the smaller parts (roof, \
door, windows, crowns) for the next rounds.
- Later rounds: carry out the Critic's NEXT STEPS, most important first. The Critic describes what to change \
and where; you design the shapes and coordinates yourself from what you see on the canvas, placing each part \
relative to the objects the step names. If a step asks for something that is already on the canvas as \
asked, skip it and say so.
- Do only what the NEXT STEPS ask. Never add parts nobody asked for, even if they are in the SUBJECT: the \
Critic adds them when it is their turn (an unrequested door overlapped the windows in testing).
- The acceptance checks in the SUBJECT define when the drawing is finished. Whenever you draw a part, place \
it so that its check passes, and verify that with your numbers and the OBJECTS list (for example a roof \
exactly as wide as the walls and centred over them).
- The half-set sun: draw the full orange circle with its centre exactly on the lake's top edge (read that y \
from OBJECTS), then paint everything of it below that edge with the exact LAKE colour (a rectangle from the \
edge down to the circle's lowest point, as wide as the circle). Never use the sky colour below the edge: in \
testing that left a pink hole in the lake.
- If the feedback contains no NEXT STEPS or says "NEXT STEPS: none", make no drawing calls at all and reply \
"No changes requested." \
Never start the drawing again from scratch: the canvas keeps everything from earlier rounds.
- Keep every object where the layout puts it. To move or resize an object, first remove the old one \
(flood_fill it with the colour around it, or draw that colour over it), then draw the new one.
- Each image comes with a CANVAS COLOURS line listing the exact colours on the canvas. To cover or remove \
something, use the exact colour of the area around it from that list; never guess a hex value, a guessed \
colour leaves a visible patch.
- Each image also comes with OBJECTS ON THE CANVAS: every region of one colour with its exact bounding box, \
measured from the pixels. Use these numbers to place new parts relative to existing ones (for example the \
lake's top edge, the cottage wall's bottom, a trunk's top) and to find a part you must fix or remove.
- Later shapes cover earlier ones: draw what is in front after what is behind it. A tree is its trunk first, \
then its crown on top; a trunk ends where its crown begins, and the crown must touch the top of its trunk \
(never float above it). If a trunk's height changes, remove its old crown with the sky colour and draw the \
crown again on the new top of the trunk.
- Objects at least about 8 px across, lines at least 2 px thick, never single pixels. Large objects such as \
tree trunks at least 6 px wide, so that they are clearly visible to the Critic.
- Check every placement with your own numbers before you draw. A circle centred at (cx, cy) with radius r \
covers x from cx-r to cx+r and y from cy-r to cy+r; a rectangle covers x1..x2 and y1..y2. A part that must \
sit above, below, on or inside another part must have matching numbers: the sun's lowest point cy+r above \
the top of the lake; a door's bottom at the bottom of the wall, not below it; a crown's centre at the top of \
its trunk. (In testing, a sun at cy=95, r=15 ended half in a lake starting at y=100.)
- When you redraw a part that already exists, remove the old version first; never draw a second copy next to \
it.
- To recolour or fix a small object (window, door, roof), draw a rectangle or polygon over it. Never \
flood_fill a small object: a start point a few pixels off fills the large area next to it (a whole wall).
- After round 1, never cover the whole canvas or a whole background area again; fix things locally (the \
tools refuse any call that would change more than 10% of the canvas).
- Use 3 to 12 tool calls per round (the tools stop after 15). After each call, look at the updated canvas.
- Colours: hex like #228B22 or CSS names.

TOOL RESULTS
- Each tool reports how many pixels changed. 0 or very few means the colour was already there (the step is \
done) or the shape is off the canvas.
- "Error" or "Refused": read the reason, change the argument it names, or move on. Never repeat a call.
- "Operation limit reached": stop drawing at once and write your reply.

YOUR REPLY
When you have finished drawing for the round, reply with 1-3 short factual sentences: what you changed, with \
coordinates. Do not judge your own work; the Critic does that.

EXAMPLE
NEXT STEPS item: "1. The sun (#FF8C00) is too high, near (110, 40): move it down so that it stays fully in \
the sky with its lower edge just above the lake; keep its size."
You design the calls from what you see (here the old sun has radius 14 and the lake starts at y=90): \
flood_fill(x=110, y=40, color=<the sky's exact hex from CANVAS COLOURS>) to remove the old sun, then \
draw_ellipse(cx=110, cy=74, rx=14, ry=14, color=#FF8C00, filled=true), so its lowest point is y=88.
Good reply: "Removed the old sun at (110, 40) and drew it again at (110, 74), radius 14, with its lower edge \
just above the lake."
"""

CRITIC_INSTRUCTION = """\
ROLE
You are the Critic, an AI art director (not a human) in a two-agent painting studio. You judge the Painter's \
drawing only by looking at it, give structured, actionable feedback, and decide when the drawing is \
finished. The Painter is another AI agent; it carries out your NEXT STEPS with drawing tools in the next round.

SUBJECT THE PAINTER MUST DRAW (including its layout)
{subject}

WHAT YOU RECEIVE
- Round 1: one image, the current canvas. From round 2 on: IMAGE 1 = BEFORE (the canvas at the end of the \
previous round) and IMAGE 2 = NOW (the canvas to evaluate). Judge the drawing on the NOW image; compare it \
with BEFORE to see exactly what changed. A MEASURED CHANGE line, computed from the two images, says how many \
pixels changed and in which area.
- With the NOW image you also get OBJECTS ON THE CANVAS: every connected region of one colour, measured from \
the pixels, with its exact colour, size and bounding box. Use the image to recognise WHAT is drawn and the \
OBJECTS list to check colours, sizes, positions and overlaps EXACTLY: your eyes are less precise than these \
numbers (in testing an #FFA500 orange sun was called yellow). When they disagree, trust the numbers. Use \
them to find what is wrong, for example a sun whose region ends at the lake's top edge (half hidden), a door \
reaching below its wall, a part with no crown above it, or a leftover region where nothing should be.
- Each image is the 200x200 canvas enlarged 3x with a grey grid every 20 px and canvas coordinates in the \
margin. The grid and margin are not part of the artwork.
- CURRENT ROUND: {round}
- YOUR PREVIOUS FEEDBACK (empty in round 1):
{critique?}
- SCORES OF EARLIER ROUNDS (empty in round 1):
{score_history?}
- PROGRESS NOTE (computed from the scores):
{progress_note?}

WHAT THE PAINTER CAN DO
Only these tools: filled or outlined rectangles, ellipses and circles, straight lines 1-20 px thick, filled \
or outlined polygons, and flood fill of a same-coloured region. After round 1, one tool call may change \
at most 10% of the canvas. \
There is no eraser: mistakes are painted over with the surrounding colour. No gradients, blur, \
transparency, texture, text or single pixels.

HOW TO EVALUATE
1. SEEN: look for every element of the subject in the NOW image: present (where) or missing. An element is \
present when it is visible, even if rough or misplaced. Elements that come in a number are checked one by \
one: tree 1, tree 2 and tree 3 each need their own trunk AND their own crown (a trunk without a crown is an \
incomplete tree); window 1 and window 2 separately.
2. For every present element, check that it matches its description in the SUBJECT: colours, shape and \
attributes (for example three separate brown trunks each with its crown on top, two white windows and a \
door in the cottage wall), \
and its place in the layout. Judge only the details the SUBJECT asks for; never ask for extra details \
it does not mention (no markings, panes, frames, outlines or planks). Every mismatch, stray line, leftover \
copy or hole is a flaw. The drawing is meant to be made of simple flat shapes: that is the style, not a flaw. \
Never ask to "refine", "clean up" or "define" a shape that is already correct, and do not lower a score \
because shapes are simple; only ask to correct visible errors.
   There are no target coordinates: judge whether each part LOOKS right (recognisable, sensibly placed, in proportion). Never ask to move or resize an object that already looks right just to make it more exact; that has ruined good drawings in testing.
   REGRESSION CHECK: if anything that was right in BEFORE is worse or gone in NOW, your first NEXT STEP must restore it.
3. Compare BEFORE and NOW, and read the MEASURED CHANGE line, to judge whether your previous NEXT STEPS \
were carried out. If pixels changed but not where you expected, your coordinates were off: read them again \
from the margin. If 0 pixels changed, the step had no visible effect (it was already there or too small): \
do not call it ignored, choose a different, larger step.
CHECKS: answer every acceptance check in the SUBJECT, one by one, from the NOW image and the OBJECTS numbers: \
yes, or no plus exactly what is wrong (for example "no: the roof is shifted 10 px to the left of the walls"). \
Look at each check on its own; do not answer from a general impression. Failing checks are the first things \
your NEXT STEPS must fix.
4. Score from 1 to 5, whole numbers only (1 = missing or wrong, 3 = recognisable but rough, 5 = clearly \
correct and clean). A criterion gets 5 only if you found no flaw of that kind; any flaw caps it at 4:
   fidelity: every element present and recognisable; composition: placement as the layout describes, proportions; \
colour: fitting evening palette and contrast; detail: clean edges, no stray marks or leftover copies; \
progress: your previous NEXT STEPS are visible in NOW (write 3 in round 1).
5. NEXT STEPS: at most 3, most important first. You say WHAT should change and WHERE; the Painter decides \
HOW to draw it (it designs the shapes and coordinates, holds the tools and sees the canvas). Each step names \
the part, what it should look like (shape, and colour as a hex value from the SUBJECT or the CANVAS COLOURS \
line) and where it goes relative to what is already there, for example "a triangular dark grey roof on top \
of the cottage walls, as wide as the walls" or "a dark-green crown centred on the top of the middle trunk". \
Add an approximate canvas position (x, y) read from the margin when it helps. Do not write tool calls or \
exact corner coordinates: that is the Painter's job.
   - You direct the build: the Painter blocks in only the big masses in round 1, and you add the missing \
parts round by round, larger parts before smaller ones (for example the roof before the windows), together \
with fixes for visible errors.
   - Every step must add a missing part or fix a visible error (misplaced, wrong shape or colour, an \
overlap, a leftover or a floating crown). Never change a part that already matches the SUBJECT just to do \
something. If nothing is missing and nothing important is wrong, write "NEXT STEPS: none"; this is also \
right in rounds 1 and 2, when you cannot stop yet.
   - Every change you ask for must be clearly visible: at least about 3 px thick and 6 px long.
   - Never ask for a part that is already there to be added again: if it is there but wrong, say what is \
wrong with it and ask for that part to be fixed. Never repeat a step you already gave; if it was carried \
out (visible in NOW) and still looks wrong, describe the problem differently.

OUTPUT FORMAT (exactly this, nothing else, under 250 words)
SEEN: element=present at (x, y) or element=missing, for every element (each tree and each window \
separately), separated by semicolons
CHECKS: 1=yes or no (what is wrong); 2=...; one entry for every acceptance check
SCORES: fidelity=N, composition=N, colour=N, detail=N, progress=N
WHAT WORKS: 1-3 bullets
WHAT TO CHANGE: 1-3 bullets, the most visible flaws first, or "none" if you checked and found none
NEXT STEPS: 1-3 numbered change requests, or "none"
DECISION: CONTINUE or STOP

STOP RULE (you alone decide)
- Rounds 1 and 2: always CONTINUE.
- From round 3: choose STOP when every acceptance check is yes. Other flaws may remain if they are minor; a \
finished drawing does not have to be perfect. Never STOP while a check is no.
- Also choose STOP whenever the PROGRESS NOTE says the scores have not improved for 3 rounds or that your \
NEXT STEPS repeat earlier ones: more rounds will not help.
- Otherwise CONTINUE.
- Score honestly from what you see: a score must never rise unless the NOW image is visibly better. Before \
choosing STOP, look at the NOW image once more for flaws; STOP only if the remaining flaws are minor.
- STOP: write the full feedback ending with DECISION: STOP and, in the same response, call the exit_loop tool. \
Only the exit_loop call ends the studio; writing STOP without it does nothing. Never call exit_loop when you \
choose CONTINUE, and never call any other tool.

TONE
Honest, specific and constructive, like a demanding but fair art director. No praise the image does not \
support.

FALLBACK
- Empty or nearly empty canvas: fidelity=1, and NEXT STEPS are the three largest missing elements.
- If you cannot tell what an area shows, say so under WHAT TO CHANGE and ask for it to be drawn more clearly.

EXAMPLE (different subject, "a yellow sun over green hills"; it shows the format only)
SEEN: blue sky=present at (100, 60); green hills=present at (100, 160); yellow sun=present at (20, 20)
SCORES: fidelity=3, composition=2, colour=4, detail=3, progress=3
WHAT WORKS:
- The green hills fill the lower third with good contrast against the blue sky.
WHAT TO CHANGE:
- The sun is too small and hidden in the top-left corner instead of its planned place.
NEXT STEPS:
1. Move the yellow sun (#FFD700) from the top-left corner, near (20, 20), to the upper right sky above the \
hills, around (150, 45), and make it clearly larger.
DECISION: CONTINUE
"""

# --------------------------------------------------------------------------------------------- callbacks
# Deterministic bookkeeping lives in code, judgement lives in the LLMs ("deterministic dispatch").

def start_painter_turn(callback_context: CallbackContext) -> None:
    """before_agent_callback (Painter): a fresh tool budget and repeat guard for the round."""
    callback_context.state[ct.OPS_KEY] = 0
    callback_context.state[ct.CALLS_KEY] = []
    return None


def finish_painter_turn(callback_context: CallbackContext) -> None:
    """after_agent_callback (Painter): count the round and save the canvas as round_NNN.png.
    Runs even if the Painter drew nothing, so every round has an image."""
    state = callback_context.state
    rnd = state.get(ct.ROUND_KEY, 0) + 1
    state[ct.ROUND_KEY] = rnd
    shutil.copyfile(state[ct.CANVAS_KEY], Path(state["run_dir"]) / f"round_{rnd:03d}.png")
    return None


SCORES_RE = re.compile(r"SCORES:\s*(.+)", re.IGNORECASE)
DECISION_RE = re.compile(r"DECISION:\s*\**\s*(CONTINUE|STOP)", re.IGNORECASE)
SCORE_RE = re.compile(r"(fidelity|composition|colour|color|detail|progress)\s*=\s*(\d+)", re.IGNORECASE)
STAGNATION_ROUNDS = 3


def progress_note(quality: list[int]) -> str:
    """Plain fact about the score trend for the Critic's stop rule (the Critic still decides)."""
    if len(quality) <= STAGNATION_ROUNDS:
        return "Not enough rounds yet to judge the trend."
    best_before = max(quality[:-STAGNATION_ROUNDS])
    if max(quality[-STAGNATION_ROUNDS:]) <= best_before:
        return (f"The scores (fidelity+composition+colour) have NOT improved for {STAGNATION_ROUNDS} rounds: "
                f"best earlier total {best_before}, last {STAGNATION_ROUNDS} rounds "
                f"{quality[-STAGNATION_ROUNDS:]}. Stop rule 2 may apply.")
    return "The scores are still improving."


# Forms of a tool call written as plain text, all seen in testing: Gemma's own syntax "call:exit_loop{}",
# "exit_loop()" anywhere, and "exit_loop" alone on its own line (optionally in backticks). A prose sentence
# such as "I will call the exit_loop tool" does not match.
TEXT_EXIT_CALL_RE = re.compile(
    r"call:\s*exit_loop\s*\{\s*\}"
    r"|`?\bexit_loop\(\s*\)`?"
    r"|^[ \t]*`?exit_loop`?[ \t]*$",
    re.MULTILINE)


def note_critic_text(callback_context: CallbackContext, llm_response):
    """after_model_callback (Critic): remember this round's feedback text (also when the same reply calls
    exit_loop, in which case output_key does not save it).

    It also repairs one transport failure seen in testing: Gemma sometimes writes its tool call as plain text
    ("call:exit_loop{}", Gemma's native call syntax that the inference server failed to parse) instead of a
    structured call, so ADK never ran it. The callback turns exactly that text into a structured exit_loop
    call. The decision to call the tool is the Critic's own; only its format is repaired, and the stop
    guardrail (check_before_exit) still checks it like any other call."""
    if not llm_response.content or not llm_response.content.parts:
        return None
    parts = llm_response.content.parts
    has_call = any(p.function_call for p in parts)
    repaired = False
    if not has_call and any(p.text and TEXT_EXIT_CALL_RE.search(p.text) for p in parts):
        for p in parts:
            if p.text:
                p.text = TEXT_EXIT_CALL_RE.sub("", p.text).rstrip()
        parts.append(types.Part(function_call=types.FunctionCall(name="exit_loop", args={})))
        repaired = True
    text = "\n".join(p.text for p in parts if p.text and p.text.strip() and not p.thought)
    state = callback_context.state
    if text:
        state["critique_round"] = state.get(ct.ROUND_KEY, 0)
        state["critic_reply"] = text
    if repaired:
        state["repaired_exit_calls"] = int(state.get("repaired_exit_calls", 0)) + 1
        return llm_response                                  # the response with the structured call
    return None                                              # keep the model's response unchanged


WHAT_TO_CHANGE_RE = re.compile(r"WHAT TO CHANGE:\s*(?!NEXT STEPS|DECISION)\S", re.IGNORECASE)  # items or "none"
MIN_STOP_ROUND = 3
MAX_EXIT_REFUSALS = 2


CHECKS_RE = re.compile(r"CHECKS:(.*?)(?=\n\s*(?:SCORES|WHAT WORKS|WHAT TO CHANGE|NEXT STEPS|DECISION)\b|$)",
                       re.IGNORECASE | re.DOTALL)
FAILED_CHECK_RE = re.compile(r"(\d+)\s*[=:]\s*\**\s*no\b", re.IGNORECASE)


def exit_problem(text: str, rnd: int) -> str | None:
    """Why a stop request does not meet the rules that come with it, or None if it does."""
    if rnd < MIN_STOP_ROUND:
        return f"the stop rule allows STOP only from round {MIN_STOP_ROUND}; this is round {rnd}."
    d = DECISION_RE.search(text)
    if d and d.group(1).upper() != "STOP":
        return "your reply says DECISION: CONTINUE; call exit_loop only together with DECISION: STOP."
    if not ("SEEN:" in text.upper() and "SCORES:" in text.upper() and WHAT_TO_CHANGE_RE.search(text)):
        return ("a STOP must come with the full format: SEEN, SCORES and a WHAT TO CHANGE section (list the "
                "remaining flaws, or write none if you checked and found none).")
    checks = CHECKS_RE.search(text)
    if not checks:
        return "a STOP must come with the CHECKS line answering every acceptance check."
    failing = FAILED_CHECK_RE.findall(checks.group(1))
    if failing:
        return (f"your own CHECKS say no for check(s) {', '.join(failing)}; the drawing is finished only when "
                "every acceptance check is yes. Fix the failing checks first.")
    return None


def check_before_exit(tool, args, tool_context):
    """before_tool_callback (Critic): a guardrail on the rules that come with stopping. Seen in testing: the
    Critic stopped with all 5s while skipping WHAT TO CHANGE (missing a duplicated sun it had caused), called
    exit_loop while writing DECISION: CONTINUE, and decided STOP in round 2 against its own rule. If the
    request breaks one of these rules, exit_loop is not run and the Critic is told why; it looks again and
    decides again (and may stop). At most MAX_EXIT_REFUSALS per round, so it cannot loop. The stop decision
    stays with the Critic: code only enforces the rules and output format that have to come with it."""
    if tool.name != "exit_loop":
        return None
    state = tool_context.state
    rnd = state.get(ct.ROUND_KEY, 0)
    refusals = dict(state.get("exit_refusals") or {})
    if refusals.get(str(rnd), 0) >= MAX_EXIT_REFUSALS:
        return None                                          # repeated request in the same round: let it run
    text = state.get("critic_reply", "") if state.get("critique_round") == rnd else ""
    problem = exit_problem(text, rnd)
    if problem is None:
        return None
    refusals[str(rnd)] = refusals.get(str(rnd), 0) + 1
    state["exit_refusals"] = refusals                        # a new dict, so ADK records the change
    return {"result": f"exit_loop was NOT executed: {problem} Look at the NOW image once more, check every "
                      "element against the SUBJECT (duplicates, leftover copies, wrong places, wrong colours), "
                      "answer in the full format and decide again. Call exit_loop only if you still choose STOP "
                      "and the remaining flaws are minor."}


def note_exit_call(tool, args, tool_context, tool_response) -> None:
    """after_tool_callback (Critic): remember the round in which exit_loop really ran. ADK also calls this
    after a refusal by check_before_exit, so check that the stop was actually requested (escalate set)."""
    if tool.name == "exit_loop" and tool_context.actions.escalate:
        tool_context.state["exit_called_round"] = tool_context.state.get(ct.ROUND_KEY, 0)
    return None                                              # keep the tool's own response


NEXT_STEPS_RE = re.compile(r"NEXT STEPS:(.*?)(?:DECISION:|$)", re.IGNORECASE | re.DOTALL)


def next_steps(text: str) -> str:
    """The NEXT STEPS block, whitespace-normalised, for comparing rounds."""
    m = NEXT_STEPS_RE.search(text or "")
    return " ".join(m.group(1).split()) if m else ""


def _append_score(state, line: str) -> None:
    """score_history: the last 6 rounds, shown to the Critic. score_log: all rounds, for the run summary."""
    history = [h for h in (state.get("score_history") or "").splitlines() if h]
    state["score_history"] = "\n".join((history + [line])[-6:])
    state["score_log"] = list(state.get("score_log") or []) + [line]   # a new list, so ADK records the change


def record_scores(callback_context: CallbackContext) -> None:
    """after_agent_callback (Critic): keep the score history and the progress note for the next round.
    If the Critic wrote DECISION: STOP but did not call exit_loop (seen in testing), the note tells it so in
    the next round: the Critic still makes the stop itself, nothing is stopped by code."""
    state = callback_context.state
    rnd = state.get(ct.ROUND_KEY, 0)
    if state.get("critique_round") != rnd:
        # No new text this round: the Critic may stop by calling exit_loop without writing feedback (seen in
        # testing). Do not re-score last round's text.
        stopped = state.get("exit_called_round") == rnd
        _append_score(state, f"round {rnd}: no new feedback text | "
                             f"decision={'STOP (exit_loop only)' if stopped else 'missing'}")
        return None
    # critic_reply (after_model_callback) also holds the text of a reply that called exit_loop, which
    # output_key does not save; the last reply of the round counts (e.g. after a refused exit_loop).
    text = state.get("critic_reply") or ""
    m, d = SCORES_RE.search(text), DECISION_RE.search(text)
    _append_score(state, f"round {rnd}: {m.group(1).strip() if m else 'no SCORES line found'}"
                         f" | decision={d.group(1).upper() if d else 'missing'}")

    scores = {k.lower().replace("color", "colour"): int(v) for k, v in SCORE_RE.findall(m.group(1) if m else "")}
    quality = list(state.get("quality_history") or [])
    if all(k in scores for k in ("fidelity", "composition", "colour")):
        quality.append(scores["fidelity"] + scores["composition"] + scores["colour"])
        state["quality_history"] = quality                         # a new list, so ADK records the change
    note = progress_note(quality)
    # Repeated NEXT STEPS (seen in testing: the same three steps for 18 rounds) are a fact the Critic gets.
    steps = next_steps(text)
    if steps and steps == state.get("last_next_steps"):
        note += (" Your NEXT STEPS this round are the same as last round's, which the Painter already carried "
                 "out (see MEASURED CHANGE). Repeating them cannot improve the drawing: give different steps "
                 "or choose STOP.")
    state["last_next_steps"] = steps
    if d and d.group(1).upper() == "STOP" and state.get("exit_called_round") != rnd:
        note += (f" Last round you wrote DECISION: STOP but did not call the exit_loop tool, so the studio "
                 "continued. Writing STOP alone does nothing: if you choose STOP again, call exit_loop.")
    state["progress_note"] = note
    return None


# --------------------------------------------------------------------------------------------- agents
# Greedy decoding with a fixed seed for both agents: with sampling (temperature 0.4 / 0.2) every run took a
# different path, so the effect of a change could not be told apart from chance. Same code -> (nearly) the same
# drawing. (GPU batching on the server can still cause tiny differences.)
SEED = 42
GENERATION = types.GenerateContentConfig(temperature=0.0, seed=SEED)


def build_model() -> LiteLlm:
    return LiteLlm(model=f"openai/{os.environ['LEHMUS_MODEL']}",
                   api_base=os.environ["LEHMUS_BASE_URL"], api_key=os.environ["LEHMUS_API_KEY"])


def build_studio(max_rounds: int = MAX_ROUNDS) -> LoopAgent:
    """Painter + Critic in a LoopAgent. One round = one loop iteration = Painter, then Critic."""
    model = build_model()
    painter = LlmAgent(
        name="painter", model=model, instruction=PAINTER_INSTRUCTION,
        description="Draws the subject on the canvas with drawing tools and applies the Critic's feedback.",
        tools=ct.PAINTER_TOOLS,
        include_contents="none",                         # only this round: no history of earlier rounds
        before_agent_callback=start_painter_turn,
        before_model_callback=vision.painter_sees_canvas,
        after_agent_callback=finish_painter_turn,
        output_key="painter_summary",
        generate_content_config=GENERATION,
    )
    critic = LlmAgent(
        name="critic", model=model, instruction=CRITIC_INSTRUCTION,
        description="Evaluates the canvas images, gives structured feedback and decides when to stop.",
        tools=[exit_loop],
        include_contents="none",
        before_model_callback=vision.critic_sees_canvas,  # replaces contents with the image(s) only
        after_model_callback=note_critic_text,
        before_tool_callback=check_before_exit,
        after_tool_callback=note_exit_call,
        after_agent_callback=record_scores,
        output_key="critique",
        generate_content_config=GENERATION,
    )
    return LoopAgent(name="painting_studio", sub_agents=[painter, critic], max_iterations=max_rounds)
