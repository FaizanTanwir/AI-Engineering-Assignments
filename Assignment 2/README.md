# Assignment 2: Evaluating the LiteratureExplorer RAG endpoint

Black-box evaluation of a RAG endpoint over 183 AI-engineering papers: Ragas evaluation of its outputs, plus system tests (coverage, latency, error handling).

> Work in progress. Setup and run instructions will be completed at the end of the project.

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
