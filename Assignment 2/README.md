# Assignment 2: Evaluating the LiteratureExplorer RAG endpoint

Black-box evaluation of a RAG endpoint over 183 AI-engineering papers: Ragas evaluation of its outputs, plus system tests (coverage, latency, error handling).

> The final report is submitted separately. This README explains how to reproduce every number in it.

## Setup

1. Python 3.10; from the repository root: `python -m venv .venv`, then `.venv\Scripts\pip install -r "Assignment 2/requirements.txt"`.
2. Create `Assignment 2/.env` with the four variables `EP_BASE_URL`, `EP_API_KEY`, `LEHMUS_BASE_URL`, `LEHMUS_API_KEY` (values from the assignment brief; never committed).
3. Download the documents (`papers.zip`, link in the brief) and unpack the 183 PDFs into `Assignment 2/data/papers/` (not committed: 1.1 GB).
4. Lehmus (judge models) is reachable only from the university network **via the VPN** (FortiClient; Eduroam alone is not enough). The endpoint is reachable from anywhere.

## Running

Run the notebooks in `notebooks/` in this order (Restart kernel → Run All). **Every endpoint response and every judge result is cached** (`data/raw/*.jsonl`), so a re-run reproduces all results **without calling the endpoint or the judge again**.

| Notebook | Step | What it does | Needs |
|---|---|---|---|
| `01_probe` | 3 | Response format of both routes | cache |
| `02_catalog_coverage` | 4, 9A | Part A: document catalogue and corpus hygiene; Part B: coverage test | PDFs, cache |
| `03_testset` | 5 | Stratified sample, drafting, checks, human review, freeze | PDFs, cache (Lehmus only for new drafts) |
| `04_collect` | 6 | Answers and chunks for the 70 questions, consistency runs | cache |
| `05_ragas` | 7–8 | Metric plan and justification, Ragas scores, judge trust checks | cache (Lehmus reachable) |
| `06_system_tests` | 9 | Latency, cold starts, reliability, error handling, API behaviour, multi-turn, robustness, chunk quality | cache |
| `07_analysis` | 10 | Per-type results with CIs, failure causes, examples, verdict | cache only |

Endpoint requests used: 620 of the ~1,000 allowed (all logged in `data/raw/endpoint_log.jsonl`, deliverable 4).

## Repository layout

- `src/`: reusable code. `endpoint.py` (cached client), `corpus.py` (PDFs), `testset_gen.py`, `llm.py` (Lehmus client), `judge.py` (Ragas), `system_tests.py`, `analysis.py`, `config.py`.
- `data/`: `testset.csv` (deliverable 3), `collected.jsonl`, `consistency.jsonl`, `doc_catalog.csv`, the client's document list; `data/raw/`: endpoint log, judge scores, LLM drafting log.
- `results/`: every table and figure used in the report.

## Results in brief

**Verdict: not yet ready for a UI; 4 of 10 acceptance criteria met** (`results/acceptance.csv`). Of the 70 questions, 42 succeed; of the 28 failures, 18 trace to retrieval, 7 to generation and 3 to indexing (`results/failure_attribution.csv`). Key problems: retrieval depends on exact wording, tables and multi-paper questions are not retrieved well with a fixed top-5, 5 of 183 files are not indexed, 26% of answerable questions are refused, the system prompt can be extracted by prompt injection, and answers almost never cite their source paper. Details and recommendations: `notebooks/07_analysis.ipynb`.

**Judge trust** (`notebooks/05_ragas.ipynb`): factual correctness detects a changed number in 10 of 10 known-answer tests and agrees closely with a second judge (Spearman 0.91); faithfulness is the weak spot (3 of 10, Spearman 0.63), so its high score is an upper bound. Re-scoring is stable (mean absolute difference ≤ 0.10), and the author agreed with 13 of 15 sampled verdicts (`results/judge_spotcheck.xlsx`).

## Test set freeze

The test set was frozen **before any answers were collected from the endpoint**, so no question could be adjusted to fit the results.

| | |
|---|---|
| File | `data/testset.csv` (70 questions, 9 types) |
| Frozen in commit | `d5cd8b05985da5028f4f898cd8e91dd01583089b` |
| Date | 2026-11-28 20:13:18 +0200 |
| SHA-256 of `data/testset.csv` | `1e3546f2dc804751f92afd76dade250cab72027ee2b23310a052f42c987fa7a1` |

To verify that the test set is unchanged since the freeze:

```bash
git diff d5cd8b0 -- "Assignment 2/data/testset.csv"   # no output = unchanged
sha256sum "Assignment 2/data/testset.csv"              # must match the hash above
```

Built in `notebooks/03_testset.ipynb`: 30 documents sampled at random from 10 topic groups (fixed seed), questions drafted from the PDFs by Gemma4 26B (Lehmus), every row checked against its source by hand (62 ok, 6 edited, 2 replaced; see `data/testset_review.xlsx`). The Ragas judge is a different model (GPT OSS 120B), so it never scores against references it wrote.

## Acceptance criteria (set before looking at any scores)

The verdict ("good enough to build a UI on?") follows from these criteria, fixed **before** any Ragas score or system-test result was looked at. At the time of writing, the endpoint answers had been collected (Step 6) and the Ragas judging had run, but only its completeness had been checked (number of results, failures, missing values). Raw facts already seen: 22 of 70 answers are exactly "I don't know.", every response has 5 chunks, and the Step 6 latencies.

| # | Criterion | Threshold |
|---|---|---|
| 1 | Coverage: documents retrieved by a sentence from their own text (content probe) | ≥ 95% |
| 2 | Correctness: mean factual-correctness recall on answerable questions | ≥ 0.70 |
| 3 | Faithfulness: median over non-refusal answers | ≥ 0.80 |
| 4 | Correct refusal on unanswerable questions | ≥ 80% |
| 5 | False refusals on answerable questions | ≤ 10% |
| 6 | False premise corrected | ≥ 80% |
| 7 | Server errors (5xx) on valid requests | < 1% |
| 8 | Invalid requests get a 4xx with a clear message, without internal details | all tests |
| 9 | Warm latency of the chat route, p95 | ≤ 5 s |
| 10 | Answers name their source paper (answerable questions) | ≥ 80% |

Answerable = single_hop_detail, conceptual, numeric_table, multi_hop, paraphrase.
