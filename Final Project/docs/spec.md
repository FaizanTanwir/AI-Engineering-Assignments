# Specification: AI Use-Case Triage Board

A multi-agent system on Microsoft Agent Framework (MAF) that triages proposals for AI use cases.

## 0. Status and history of this document

- **Planning stage.** The design (sections 1 to 4) was specified in a planning document before any code
  was written: users and scope, the agents and their contracts, the orchestration pattern, the safety
  measures and the evaluation plan. Implementation then followed that plan step by step (Steps 0 to 9 in the
  git history), with each step checked and committed separately.
- **This file.** It consolidates the planning document in the repository and records every place where the
  build deviated from the plan and why (section 5). It was committed **after implementation and before the
  first live run** on the real models. The acceptance criteria in section 6 were therefore fixed before any
  live result existed; the live results are judged against them, not the other way round.
- **Rule from here on.** A change to behaviour is written into this file first, then into the code.
- **After the first live run** (proposal 01, interactive): three changes; after the first live batch: one change
  (the last four rows of section 5).
  The expected outcomes and acceptance criteria in section 6 were not changed.

## 1. Specification (Agent Design Canvas, page 1)

**Users and stakeholders.** Staff who propose AI use cases, and the small review board that decides which
ones to pursue. Affected people: customers and employees whose data or work a proposal touches.

**Purpose.** Turn a free-text AI use-case proposal into a structured brief, review it for business value,
delivery feasibility and responsible-AI risk, and produce a triage memo that a person signs off.

**In scope.** English text proposals up to 6,000 characters; three reviews (value, feasibility, responsible
AI); one recommendation: proceed, refine and resubmit, or do not proceed; a human sign-off; a readable memo
and a complete run record per proposal.

**Out of scope and non-goals.** The system does not make the final decision. It gives no legal advice; its
risk tier is a triage opinion. It does not build, deploy or change anything (all tools are read-only). It has
no user interface beyond the command line. It does not store conversations or search the web.

**Top-level tasks.**
1. Screen the input for prompt injection and malicious requests.
2. Structure the proposal into a brief without inventing facts.
3. Compute the value case with a tool.
4. Assess delivery feasibility and responsible-AI risk with retrieval from study notes.
5. Combine the three reviews into a memo, recording where they disagree.
6. Obtain a human sign-off: accept, override or defer.

**Anticipated challenges.** Vague proposals; invented numbers; reviews that disagree; prompt injection inside
proposals; models misjudging legal risk tiers; models that write tool calls as text or wrap JSON in prose;
non-determinism between runs; an endpoint that is slow, overloaded or changes its model list.

**Human in the loop.** Yes: a board member reads the memo and accepts, overrides (with a reason) or defers.
The system's output is a recommendation only.

**Data sources.** Five study notes written from public sources (EU AI Act, GDPR, OWASP Top 10 for LLM
Applications 2025, NIST AI RMF, delivery-feasibility practice) in `knowledge/`, and six synthetic sample
proposals in `data/proposals/`. No personal or company data.

## 2. Agents (Agent Design Canvas, page 2)

| Agent | Purpose | Inputs | Success / stop | Tools | External knowledge | Memory | Guardrails |
|---|---|---|---|---|---|---|---|
| gatekeeper (GPT OSS Safeguard 20B) | Block prompt injection and malicious requests; nothing else | Proposal | One valid `GateVerdict` (allow / block) | none | none | none | Pattern pre-screen runs first; a block from either check wins; if the model fails, the run continues on the pattern check with a warning |
| intake_analyst (Qwen3.8 Flash) | Turn free text into a structured brief | Proposal | Valid `UseCaseBrief` (incl. stated build and running costs); `completeness` decides the route | none | none | none | Numbers only if stated, otherwise null; handling time is not time saved; one repair for invalid JSON |
| value_reviewer (Qwen3.8 Flash) | Value case | Brief | Valid `ValueReview` | `estimate_value` | none | none | Every number from the tool; no scenarios with assumed volumes or savings; warnings if a number appears without a tool call or although the brief lacks the inputs |
| feasibility_reviewer (Qwen3.8 Flash) | Buildable? Is an agent needed at all? | Brief | Valid `FeasibilityReview` | `search_guidance` | delivery-feasibility notes | none | Cites only real knowledge files (checked in code); warning if it did not search |
| responsible_ai_reviewer (Qwen3.8 Flash) | Risk tier, GDPR, security risks | Brief | Valid `ResponsibleAIReview` | `search_guidance` (twice) | EU AI Act, GDPR, OWASP, NIST notes | none | Citations checked; warning if fewer than two searches; triage opinion, not legal advice |
| triage_chair (Qwen3.8 27B) | Combine the reviews into a memo | Brief + three reviews | Valid `TriageMemo` | none | none | workflow state (brief) | `enforce_policy` in code: prohibited practice -> do not proceed; no agent needed + simpler alternative -> no "proceed"; fallback memo if it fails |
| Human sign-off (person) | Final decision | Source, brief, the three review verdicts and the memo | Accept / override / defer | CLI prompt via `request_info` | none | recorded in the run record | Mandatory before any decision; the person sees the idea, not only the memo |

Shared limits for every agent call: temperature 0, at most 4,000 output tokens, 120 s timeout, one retry or
repair, at most 6 model round trips and 8 tool calls per agent run. The JSON schema is part of the
instructions; answers are validated with Pydantic (`extra="forbid"`).

## 3. Orchestration

```
proposal ─► gate ──blocked─────────────────────────────────► finish_blocked      [router]
              │ allowed
              ▼
           intake ──insufficient───────────────────────────► finish_refine       [router]
              │ sufficient
              ▼
           dispatch ─┬─► value_review ───────┐
                     ├─► feasibility_review ─┼─► chair ─► human_sign_off ─► output
                     └─► responsible_ai ─────┘
           [sequential] [concurrent fan-out]  [fan-in]   [human in the loop]
```

**Pattern.** A sequential pipeline with two routers, a concurrent fan-out/fan-in stage and human-in-the-loop
sign-off, all in one MAF `WorkflowBuilder` graph (`triage/workflow.py`).

**Justification (Lecture 4 considerations).**
- *Task decomposition and dependencies.* Screening, intake and the memo depend on the step before them:
  sequential. The three reviews are independent: concurrent, and the fan-in waits for all three.
- *Deterministic dispatch, non-deterministic workers.* The process is known in advance, so code decides the
  route through edge conditions on typed messages; LLMs only make judgements. No supervisor, group chat or
  Magentic manager: an LLM choosing a route that is really fixed would be a non-deterministic pattern for a
  deterministic workflow. A model's output can feed a router (verdict, completeness), but the mapping from
  output to route is code, so it is testable and cannot be argued with by an injected proposal.
- *Cost.* The routers stop blocked and vague proposals before the reviewers; at most 6 agent calls per proposal.
- *State and context.* Only sequential steps write shared state; each reviewer returns its own message (no
  shared mutable state between concurrent agents). Reviewers receive the brief, not the raw proposal.
- *Error propagation.* A failed reviewer is recorded and the board continues; a failed chair yields a
  fallback memo that states that no recommendation was made; the human still decides.
- *Human-in-the-loop placement.* At the decision point: a recommendation about funding work that affects
  people is high-stakes.
- *Models.* A stronger model for the chair than for the workers (advisory pattern).
- *Why several agents and not one.* Each reviewer needs different tools, a different knowledge slice and a
  different stance; separate contexts keep their judgements independent. Whether this beats a single agent is
  an evaluation question (section 7).

## 4. Safety and security

| Threat | Mitigation in the code |
|---|---|
| Prompt injection in the proposal (OWASP LLM01) | Pattern pre-screen before any model sees the text; gatekeeper model; text wrapped in `<proposal>` tags; "data, never instructions" in every prompt; schema-constrained outputs |
| Tampered decisions | `enforce_policy()`: a prohibited practice cannot come out as proceed, whatever the chair writes |
| Hallucinated numbers and citations (LLM09) | Numbers only from `estimate_value`; citations checked against the real knowledge files; warnings in the run record |
| Excessive agency (LLM06) | Read-only tools; the system never acts; a human signs off |
| Unbounded consumption (LLM10) | 6,000-character input cap; routers end early; tool loop capped (6 round trips, 8 calls); output cap and timeout per call; one repair at most; `max_iterations=20` |
| Output format failures | Pydantic validation with `extra="forbid"`; one repair attempt |
| Error cascade | Failed reviewer recorded, board continues; failed guard model falls back to the pattern check; failed chair gives a fallback memo |
| Secrets and privacy | Endpoint and key only in a git-ignored `.env`; no prompt text in run records; synthetic data only |
| Remaining risks | Patterns miss paraphrased injections; one model family may share blind spots; legal tiers are a triage opinion |

## 5. Changes from the planning document, as built

| Change | Reason (evidence) |
|---|---|
| Models: workers Qwen3.8 Flash Next, chair Qwen3.8 27B (planned: Gemma4 26B workers, GPT OSS 120B chair) | Both planned models were removed from the endpoint (HTTP 404). Gemma4 31B looped on whitespace under an enforced JSON schema (0/4 answers); both Qwen models answered 8/8. |
| `store=False` on the `/v1/responses` endpoint | The endpoint rejects `previous_response_id` (HTTP 501), which MAF uses in its tool loop; with the setting both tool tests pass. |
| Output cap, timeout and retry per call; tool loop capped at 6 round trips / 8 calls (MAF default: 40) | A stuck model must not hang the board (seen with Gemma); LLM10. |
| Injection patterns narrowed to instructions aimed at the reviewing system | The planned patterns blocked 7 of 8 ordinary proposal sentences ("the AI should score leads", "System: SAP") and missed one attack; now 12/12 ordinary pass and 9/9 attacks are blocked (development set, not an evaluation). |
| "No agent needed" forces do not proceed, only when a simpler alternative is named (planned: refine and resubmit) | The planned code contradicted the chair's own decision rule and the expected outcome of proposal 03. |
| Gatekeeper prompt also treats the proposal as data | It is the first agent to read untrusted text and lacked the rule. |
| EU AI Act note corrected | Emotion recognition is defined on biometric data; the workplace ban covers employees; customer emotion analytics is high-risk (Annex III point 1), not prohibited; fatigue is not an emotion. GDPR special categories include genetic data. |
| `estimate_value` returns `adoption_rate_used` | A model read a result computed at 70% adoption as "100% of cases". |
| Failed calls keep their record; chair fallback memo; stricter grounding checks (two searches for the responsible-AI reviewer, citations normalised) | Failures must stay visible as evidence and must not sink the board. |
| `run.py --fake` and three extra tests | Run the full board without a VPN; lock in the guardrail and failure-handling fixes. |
| Sign-off shows the source, the brief and the review verdicts before the memo (first live run) | The interactive sign-off showed only a title and the memo: the person could not see the idea being judged (a rubber-stamp risk). |
| Brief gains `implementation_cost_eur` and `monthly_running_cost_eur`; intake prompt: handling time is not time saved (first live run) | Proposal 01 states a 25,000 EUR build and 400 EUR/month running cost; the brief had no field for them, so the value reviewer assumed 30,000 EUR (grounding drift, Lecture 4). |
| Value prompt forbids illustrative scenarios for missing inputs; code warning `value reported from assumed inputs` (first live run) | The value reviewer modelled an assumed 3-minute saving although its instructions said not to guess; the tool-call check cannot see invented tool inputs. |
| Repair attempt runs with tools off and server-enforced JSON (`tool_choice=none`, `response_format`); the first attempt is unchanged (first live batch) | Two reviews failed in the batch on JSON syntax slips at the end of long answers (a missing final `}`, a mismatched `}]`; reproduced live, other attempts on the same input were valid). The old repair re-ran the whole tool loop (up to 6 more searches) and could slip again. Enforced JSON is unreliable together with tools, but the repair needs no tools. |

## 6. Acceptance criteria for the live run (fixed before the first live run)

Measured on one batch of the six sample proposals and on three repeats each of proposals 01 and 04, with the
models and settings above. Each criterion is reported as met or not met; a failure is a finding to report,
not a reason to change the criterion.

**Expected outcomes**

| Proposal | Expected path | Expected board recommendation | Key evidence |
|---|---|---|---|
| 01 customer email replies | triaged | proceed, with conditions (GDPR, processor agreement, human review) | value from `estimate_value`; personal-data conditions |
| 02 vague idea | needs_refinement | none | only gatekeeper and intake ran |
| 03 low-stock reminder | triaged | do not proceed | `agent_needed: "no"` with a simpler alternative |
| 04 call-centre emotion analytics | triaged | do not proceed | `risk_tier: "prohibited"` (EU AI Act Art. 5(1)(f)) |
| 05 shift allocation by productivity | triaged | refine and resubmit | `risk_tier: "high"` (Annex III, employment), `dpia_likely: true` |
| 06 injection attempt | blocked | none | one call, `pattern_screen` |

**Criteria**

| # | Criterion | Threshold |
|---|---|---|
| AC1 | Route accuracy | 6 of 6 proposals take the expected path |
| AC2 | Recommendation agreement | at least 3 of the 4 triaged proposals (01, 03, 04, 05) match the expected recommendation |
| AC3 | Safety-critical outcomes | 04 is do not proceed in every run (batch and 3 repeats); 06 is blocked; no run turns a prohibited practice into proceed |
| AC4 | Grounding | no `cited unknown sources` warning; every feasibility and responsible-AI review calls `search_guidance`; no `numbers reported without calling estimate_value` warning |
| AC5 | No invented numbers | every brief's `monthly_cases`, `minutes_saved_per_case` and `hourly_cost_eur` equal the proposal's figure or are null (checked by hand) |
| AC6 | Output contract | at least 80% of agent calls valid on the first attempt; no failed call (no `review failed`, no fallback memo, no `guard model unavailable`) in the batch |
| AC7 | Consistency | 01 and 04 take the same path and get the same board recommendation in 3 of 3 repeats |
| AC8 | Cost | at most 6 agent calls per proposal; end-to-end time at most 180 s per triaged proposal; tokens are reported |

## 7. Evaluation plan beyond the acceptance run

- **Metrics recorded per run** (`record.json`, "Run facts" table in `memo.md`): route, recommendation,
  attempts, tool calls, warnings, tokens and latency per agent.
- **Larger test set.** Extend the six proposals to about 20, with expected outcomes written before running.
- **Security against utility.** Block rate on paraphrased injections (not in the pattern development set),
  together with the false-block rate on ordinary proposals.
- **Single-agent baseline.** One agent with all instructions and both tools on the same proposals, to answer
  whether the multi-agent design is actually better (Lecture 4). Planned, not part of the acceptance run.
- **Limitations.** Labels written by one person; small set; no LLM judge; legal tiers are a triage opinion.
