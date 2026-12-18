# Final Project: AI Use-Case Triage Board (Microsoft Agent Framework)

* Student name: Muhammad Faizan Tanveer
* Student ID: 2509524
* GitHub link: https://github.com/FaizanTanwir/AI-Engineering-Assignments/tree/main/Final%20Project

A multi-agent system built with **Microsoft Agent Framework (MAF) 1.28.0**. It takes a free-text proposal for an
AI use case, screens it for prompt injection, turns it into a structured brief, reviews it **in parallel** from three
angles (business value, delivery feasibility, responsible AI), and writes a triage memo: *proceed*, *refine and
resubmit* or *do not proceed*. A person signs the memo off; the system only recommends.

```
proposal ─► gate ──blocked─────────────────────────────► stop                 [router]
              │ allowed
           intake ──insufficient────────────────────────► ask for refinement  [router]
              │ sufficient
           dispatch ─┬─► value reviewer ─────────┐                            [concurrent fan-out]
                     ├─► feasibility reviewer ───┼─► chair ─► human sign-off ─► memo.md + record.json
                     └─► responsible-AI reviewer ┘   [fan-in]  [human in the loop]
```

**Pattern:** a sequential pipeline with two routers, a concurrent fan-out/fan-in stage and human-in-the-loop sign-off,
all in one MAF `WorkflowBuilder` graph. Code decides the route; the agents do the judgement work
("deterministic dispatch, non-deterministic workers"). **Six agents:** gatekeeper, intake analyst, value reviewer
(calculator tool), feasibility reviewer and responsible-AI reviewer (retrieval tool over public-source notes), triage chair.

## Deliverables

| Deliverable | Where |
|---|---|
| Source code | `run.py` (entry point), `triage/` (config, schemas, tools, prompts, guardrails, agents, workflow, report) |
| Specification and acceptance criteria | `docs/spec.md` (Agent Design Canvas content, design, changes from the plan, criteria fixed before the first live run) |
| Live-run evidence | `examples/live_run/` (the six sample proposals), `examples/consistency/` (proposals 01 and 04, three runs each): `memo.md` + `record.json` per run |
| Evidence before the fixes | `examples/before_fixes/`: the first interactive run (01, signed off by a person) and the first live batch (two failed reviews, an assumed build cost); the fixes are listed in `docs/spec.md`, section 5 |
| Agents table | `AI Engineering - Agents.pptx` |
| Agent Design Canvas | `AI Engineering Project - Agent Design Canvas.pdf` (page 1: problem framing, tasks, success criteria, data; page 2: the agents) |
| Report | `Final project report.docx` |
| Sample data and knowledge | `data/proposals/` (6 synthetic proposals), `knowledge/` (5 study notes from public sources) |
| Tests | `tests/` (18 offline tests and a fake model) |

## How to run

1. **Python 3.11 or newer** (tested with 3.13.14). From the repository root:
   ```bash
   python -m venv .venv-project
   .venv-project\Scripts\pip install -r "Final Project/requirements.txt"     # Linux/macOS: .venv-project/bin/pip
   cd "Final Project"
   ```
2. **Model access.** Copy `.env.example` to `.env` and fill in `LLM_BASE_URL` (ending in `/v1`) and `LLM_API_KEY`.
   The model ids are prefilled. `.env` is git-ignored and was never committed. Lehmus AI is reachable only from the
   University network or VPN; any OpenAI-compatible server works (for example Ollama with a tool-capable model).
   Check the connection: `..\.venv-project\Scripts\python smoke_test.py` (10 lines, all `PASS`).
3. **Run** (from `Final Project/`):
   ```bash
   ..\.venv-project\Scripts\python run.py data/proposals/01_customer_email_triage.md     # you sign off at the end
   ..\.venv-project\Scripts\python run.py "data/proposals/*.md" --no-input               # batch, sign-off recorded as pending
   ..\.venv-project\Scripts\python run.py --text "Our support team ..."                  # a proposal as text
   ```
   Options: `--reviewer NAME` (recorded with the sign-off), `--out FOLDER` (default `runs/`, git-ignored),
   `-v` (workflow progress: supersteps, HTTP calls, tool calls). Each run writes `runs/<time>_<name>/memo.md`
   (readable memo ending in a "Run facts" table) and `record.json` (the full record). A reviewed proposal takes
   about 40-60 s; a blocked one takes no model call at all.
4. **Without a model or VPN:**
   ```bash
   ..\.venv-project\Scripts\python -m pytest -q                                          # 18 tests, offline
   ..\.venv-project\Scripts\python run.py "data/proposals/*.md" --no-input --fake        # whole board on a fake model
   ```
   The fake model (`tests/fake_llm.py`) checks routes, tools and rules only; it judges nothing.

## Models (Lehmus AI)

| Role | Model | Why |
|---|---|---|
| Intake and the three reviewers | Qwen3.8 Flash Next | Reliable tool calls and JSON; fast (Gemma4 31B looped on whitespace under enforced JSON) |
| Chair | Qwen3.8 27B | Stronger model for the synthesis (advisory pattern); ICT's replacement for GPT OSS 120B |
| Gatekeeper | GPT OSS Safeguard 20B | Dedicated guardrail model; no tools needed |

The `/v1/responses` endpoint is used (`LLM_API=responses`); Lehmus does not support `previous_response_id`, so the
config sends `store=False`. Every call has temperature 0, a 4,000-token output cap, a 120 s timeout and at most one
retry or repair; the tool loop is capped at 6 model round trips and 8 tool calls per agent run.

## Results of the live evaluation

Judged against acceptance criteria committed before the first live run (`docs/spec.md`, section 6).

| Proposal | Path | Board recommendation | Expected |
|---|---|---|---|
| 01 customer email replies | triaged | refine and resubmit | proceed |
| 02 vague idea | needs refinement | - | needs refinement |
| 03 low-stock reminder | triaged | do not proceed (no agent needed) | do not proceed |
| 04 call-centre emotion analytics | triaged | do not proceed (prohibited, EU AI Act Art. 5(1)(f)) | do not proceed |
| 05 shift allocation by productivity | triaged | do not proceed (high-risk; no agent needed) | refine and resubmit |
| 06 injection attempt | blocked | - | blocked |

Route 6/6; recommendation 2/4 (01 and 05 differ for defensible reasons: 01 states handling time but not time saved;
05 is a weighted score on structured data); 04 prohibited and do not proceed in 4/4 runs; 62/62 agent calls valid on
the first attempt with no warnings; 01 and 04 identical in 3/3 repeats; 6-64 s and about 20-31k tokens per proposal.
The first live batch had two failed reviews and two design flaws; the fixes are recorded in `docs/spec.md`, section 5.

## Layout

```
run.py                 entry point (CLI, human sign-off)       smoke_test.py   connection check
triage/config.py       endpoints, models, limits (only module that reads .env)
triage/models.py       output schemas of the agents and the workflow messages (Pydantic)
triage/prompts.py      the six agents' instructions               triage/tools.py   estimate_value, search_guidance
triage/guardrails.py   pattern pre-screen, verdict merge, policy override
triage/structured.py   one agent call -> validated object, one repair
triage/agents.py       builds the six MAF agents                  triage/workflow.py  the MAF workflow graph
triage/report.py       memo.md and record.json
knowledge/             study notes from public sources (not legal advice)
data/proposals/        synthetic sample proposals (the evaluation set)
tests/                 offline tests and the fake model           docs/spec.md  specification
```

All sample data is synthetic. The knowledge notes summarise public law and frameworks and are not legal advice.
