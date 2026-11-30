# Assignment 2: Evaluating the LiteratureExplorer RAG endpoint

Black-box evaluation of XYZ Inc.'s RAG endpoint over 183 AI-engineering papers: a Ragas evaluation of its **outputs** (70-question test set, LLM judge on Lehmus), plus **system tests** (coverage of the collection, latency and cold starts, reliability, error handling, API conformance, multi-turn use, robustness, consistency). The question it answers: *is the endpoint good enough to build a user interface on, and if not, what should be fixed first?*

## Deliverables

| Deliverable | Where |
|---|---|
| 1. Report | `Evaluation-report.docx` |
| 2. Code | `src/` (modules) and `notebooks/01`–`07` (run order below) |
| 3. Test set | `data/testset.csv`: 70 questions, 9 types; question, type, reference answer, evidence quote, source file and page |
| 4. Raw responses | `data/raw/endpoint_log.jsonl`: every request sent to the endpoint and its full response (620 lines) |

All tables and figures in the report come from `results/`.

## Setup

1. **Python 3.10** (tested with 3.10.11). From the repository root:
   ```bash
   python -m venv .venv-a2
   .venv-a2\Scripts\pip install -r "Assignment 2/requirements.txt"      # Windows (Linux/macOS: .venv-a2/bin/pip)
   ```
   Versions are pinned (`ragas==0.4.4`, `openai`, `pandas`, `pymupdf`, `rapidfuzz`, ...).
2. **Credentials (optional for re-running).** Copy `.env.example` to `.env` in `Assignment 2/` and fill in `EP_BASE_URL`, `EP_API_KEY` (endpoint) and `LEHMUS_BASE_URL`, `LEHMUS_API_KEY` (judge models), from the assignment brief. `.env` is git-ignored and was never committed. **Without a `.env` every notebook still runs from the cache**; only a request that is not cached stops with a clear message.
3. **Documents (only for notebooks 02 and 03).** Unpack the 183 PDFs of `papers.zip` (link in the brief) into `Assignment 2/data/papers/` (1.1 GB, not committed).
4. **VPN (only for new judge calls).** Lehmus is reachable only from the university network via the VPN (FortiClient; Eduroam alone is not enough). The endpoint is reachable from anywhere.

## Running

Open the notebooks in `notebooks/` (VS Code or Jupyter, kernel = the `.venv-a2` above) and run each with **Restart → Run All**, in this order. There are no command-line parameters; the settings are constants in `src/config.py` and at the top of the modules (see *Parameters*).

| Notebook | Step | What it does | Needs |
|---|---|---|---|
| `01_probe` | 3 | Response format of both routes | cache |
| `02_catalog_coverage` | 4, 9A | Part A: document catalogue and corpus hygiene (duplicates, wrong files); Part B: coverage test (every document queried by its title and by a sentence from its own text) | PDFs, cache |
| `03_testset` | 5 | Stratified sample of 30 documents, question drafting, automatic checks, human review, freeze | PDFs, cache (Lehmus only for new drafts) |
| `04_collect` | 6 | Answers and chunks for the 70 questions; 15 questions repeated twice for consistency | cache |
| `05_ragas` | 7–8 | Metric plan and justification, Ragas scores (main and second judge), judge-trust checks | cache |
| `06_system_tests` | 9 | Latency, cold starts, reliability, error handling, API conformance, determinism, robustness, multi-turn, chunk quality | cache |
| `07_analysis` | 10 | Per-type results with bootstrap CIs, judge-free evidence check, failure causes, examples, acceptance criteria and verdict | cache only |

Optional, headless: `pip install nbconvert`, then `jupyter nbconvert --to notebook --execute --inplace notebooks/07_analysis.ipynb`.

Re-running everything with the committed caches sends **0 endpoint requests and 0 judge calls**, and reproduces every file in `results/` exactly (checked on a clean copy without `.env`).

### Parameters

| Setting | Where | Value |
|---|---|---|
| Random seed (document sample, spot check, robustness sample) | `src/config.py` `SEED` | 2026 |
| Endpoint request budget (hard stop) | `src/config.py` `REQUEST_BUDGET` | 1000 |
| Main judge / second judge | `src/judge.py` `MAIN_JUDGE`, `SECOND_JUDGE` | GPT OSS 120B / Gemma4 26B |
| Drafting model, embedding model | `src/config.py` `DRAFT_MODEL`, `EMBED_MODEL` | Gemma4 26B / Lehmus embeddings |
| Judge parallelism | `src/judge.py` `MAX_CONCURRENCY` | 4 |
| Endpoint parallelism (the brief: at most 2–3) | `notebooks/04_collect.ipynb` `max_workers`, `src/system_tests.py` `run_coverage(workers=2)`; all other tests are sequential | 2 |
| Metrics per question type | `src/judge.py` `METRICS_BY_TYPE` | printed as a table in notebook 05 |

## What is cached, and where

| File | Content | Cache key |
|---|---|---|
| `data/raw/endpoint_log.jsonl` | Every endpoint request: route, payload, status, latency, full response body (deliverable 4) | SHA-256 of route, payload, tag and run number |
| `data/raw/judge_scores.jsonl` | Every judge result: metric, value, the judge's reason, errors | question id, metric, judge, run, label and a hash of the judge's input |
| `data/raw/llm_log.jsonl` | Every Lehmus call for test-set drafting | hash of model, messages, temperature and max_tokens |
| `data/collected.jsonl`, `data/consistency.jsonl` | Test set joined with the answers and chunks (built from the endpoint log) | — |

`src/endpoint.py` returns a cached response whenever the same request was sent before, and never sends more than `REQUEST_BUDGET` requests in total. Error tests are sent exactly once (also when they return 5xx). The judge never recomputes a result whose inputs are unchanged.

### Re-scoring without calling the endpoint

The judge scores the **logged** answers and chunks (`data/collected.jsonl`, built from `endpoint_log.jsonl`), so scoring never touches the endpoint:
- **Same judge:** run notebook 05; all 485 results come from `judge_scores.jsonl`.
- **Another judge or changed metric:** add the model to `JUDGE_IDS` in `src/judge.py` and call `await J.score_rows(rows, "<name>", label="<new label>")` in notebook 05 (needs `.env` and the VPN). Only the new results are computed and appended to the log; nothing is sent to the endpoint.
- **From scratch:** move `judge_scores.jsonl` away and run notebook 05.

### Endpoint requests used: **620 of ~1,000**

| Purpose | Notebook | Requests |
|---|---|---|
| Probe | 01 | 2 |
| Coverage test (183 content sentences + 180 titles) | 02 | 363 |
| Test-set answers (70 chat + 70 context) and consistency runs | 04 | 185 |
| Cold starts (3 occasions × 3) | 06 | 9 |
| Error handling and input validation | 06 | 20 |
| Determinism (`temperature: 0`), robustness, multi-turn, `openai` client | 06 | 6 + 24 + 9 + 2 |
| **Total** (0 retries; 608 × 200, the 12 others from deliberate error tests) | | **620** |

## Repository layout

- `src/`: `config.py` (paths, models, secrets from `.env`), `endpoint.py` (cached, budgeted endpoint client and log), `corpus.py` (PDF text), `testset_gen.py` (sampling, drafting, checks), `llm.py` (cached Lehmus client), `judge.py` (Ragas metrics, judging, judge-trust checks), `system_tests.py`, `analysis.py`.
- `data/`: `testset.csv` (deliverable 3), `testset_review.xlsx` (human review of every question), `testset_docs.csv` (sampled documents), `doc_catalog.csv`, `AI Engineering Literature.csv` (the client's document list), `collected.jsonl`, `consistency.jsonl`; `data/raw/`: the three logs above.
- `results/`: every table and figure used in the report, e.g. `acceptance.csv`, `metrics_by_type_ci.csv`, `failure_attribution.csv`, `latency.csv`, `error_tests.csv`, `judge_*.csv`, `judge_spotcheck.xlsx`, `fig_*.png`.

## Results in brief

**Verdict: not yet ready for a UI; 4 of 10 acceptance criteria met** (`results/acceptance.csv`). Of the 70 questions, 42 succeed; of the 28 failures, 18 trace to retrieval, 7 to generation and 3 to indexing (`results/failure_attribution.csv`). Key problems: retrieval depends on exact wording (paraphrased questions: refusals 25% → 75%), tables and multi-paper questions are not retrieved well with a fixed top-5, 5 of 183 files are not indexed, 26% of answerable questions are refused, the system prompt can be extracted by prompt injection, invalid input returns 502 with AWS error text, and answers almost never cite their source paper (14%). Strengths: answers are grounded (median faithfulness 1.00), unanswerable questions are refused (88%), 0 server errors in 598 requests, warm p95 latency 1.82 s. Details and recommendations: `notebooks/07_analysis.ipynb` and the report.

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

Built in `notebooks/03_testset.ipynb`: 30 documents sampled at random from 10 topic groups (fixed seed), questions drafted from the PDF pages by Gemma4 26B (Lehmus), every row checked against its source by hand (62 ok, 6 edited, 2 replaced; see `data/testset_review.xlsx`). The Ragas judge is a different model (GPT OSS 120B), so it never scores against references it wrote.

| Type | n | Purpose |
|---|---|---|
| single_hop_detail | 18 | One fact, in the paper's own words |
| conceptual | 8 | Main idea or problem of a paper |
| numeric_table | 8 | A number from a table or result |
| multi_hop | 8 | Combines two papers |
| paraphrase | 8 | Same fact as a single-hop question, without the paper's terms |
| false_premise | 5 | Contains a wrong assumption to be corrected |
| unanswerable_in_domain | 8 | On topic, but not in the collection |
| out_of_domain | 3 | Off topic (should be declined) |
| ambiguous | 4 | Needs clarification |

## Acceptance criteria (set before looking at any scores)

The verdict ("good enough to build a UI on?") follows from these criteria, fixed in commit `e8b0254` **before** any Ragas score or system-test result was looked at. At the time of writing, the endpoint answers had been collected (Step 6) and the Ragas judging had run, but only its completeness had been checked (number of results, failures, missing values). Raw facts already seen: 22 of 70 answers are exactly "I don't know.", every response has 5 chunks, and the Step 6 latencies.

| # | Criterion | Threshold | Measured | Met |
|---|---|---|---|---|
| 1 | Coverage: documents retrieved by a sentence from their own text (content probe) | ≥ 95% | 85.8% | no |
| 2 | Correctness: mean factual-correctness recall on answerable questions | ≥ 0.70 | 0.45 | no |
| 3 | Faithfulness: median over non-refusal answers | ≥ 0.80 | 1.00 | yes |
| 4 | Correct refusal on unanswerable questions | ≥ 80% | 88% | yes |
| 5 | False refusals on answerable questions | ≤ 10% | 26% | no |
| 6 | False premise corrected | ≥ 80% | 60% | no |
| 7 | Server errors (5xx) on valid requests | < 1% | 0.0% | yes |
| 8 | Invalid requests get a 4xx with a clear message, without internal details | all tests | 9 of 12 | no |
| 9 | Warm latency of the chat route, p95 | ≤ 5 s | 1.82 s | yes |
| 10 | Answers name their source paper (answerable questions) | ≥ 80% | 14% | no |

Answerable = single_hop_detail, conceptual, numeric_table, multi_hop, paraphrase.

## Secrets

The endpoint and Lehmus URLs and keys are loaded from `.env` only and are not in any file of this repository. Not committed (git-ignored, exist locally only): `.env`, the assignment brief `assignment-2.md` (contains the keys; removed from the history), and `data/papers/` (the PDFs). Before publishing, the full history was searched for the keys (`git grep` over all commits of `origin/main`: no match) and for `.env` files of this assignment (none).
