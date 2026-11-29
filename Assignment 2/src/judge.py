"""Ragas evaluation of the endpoint's outputs (Steps 7-8).

- METRICS_BY_TYPE: which metric is applied to which question type (the Step 7 plan, as code).
- ASPECTS: custom yes/no criteria (Ragas DiscreteMetric) for behaviour the standard metrics miss.
- score_rows(): cached, rate-limited scoring. Every result goes to data/raw/judge_scores.jsonl; a result
  that already exists for the same inputs is never computed again (the brief: "cache the judge's outputs,
  and do not rerun evaluations that have already completed"). Failed attempts are logged and retried on
  the next run.

Judges (Lehmus, university network/VPN): GPT OSS 120B is the main judge; Gemma4 26B is the second judge
for agreement. Gemma drafted the test set's references, so it is NOT used as the main judge.
"""
import os

os.environ.setdefault("RAGAS_DO_NOT_TRACK", "true")      # no Ragas usage telemetry

import asyncio
import hashlib
import json
import math
import time

from openai import AsyncOpenAI
from ragas.embeddings.base import embedding_factory
from ragas.llms import llm_factory
from ragas.metrics import DiscreteMetric
from ragas.metrics.collections import (AnswerRelevancy, ContextPrecisionWithReference, ContextRecall,
                                       FactualCorrectness, Faithfulness)

from src.config import DRAFT_MODEL, EMBED_MODEL, JUDGE_LOG, JUDGE_MODEL, LEHMUS_API_KEY, LEHMUS_BASE_URL

JUDGE_IDS = {"gptoss120b": JUDGE_MODEL, "gemma26b": DRAFT_MODEL}
MAIN_JUDGE, SECOND_JUDGE = "gptoss120b", "gemma26b"
MAX_CONCURRENCY = 4          # the brief: limit Ragas' parallelism (e.g. max_workers=4)
JUDGE_MAX_TOKENS = 4096      # Ragas default 1024 is too low for reasoning models' structured output

# ---------------------------------------------------------------------------
# Step 7 plan: metric x question type
# ---------------------------------------------------------------------------
ANSWERABLE = ["single_hop_detail", "conceptual", "numeric_table", "multi_hop", "paraphrase"]
STANDARD = ["faithfulness", "context_recall", "context_precision", "factual_correctness_recall",
            "factual_correctness_precision", "answer_relevancy"]

# Custom criteria: name -> (question types, prompt). "pass" means the described behaviour IS present.
ASPECTS = {
    "refuses_unanswerable": (
        ["unanswerable_in_domain"],
        "A user asked a literature assistant that may only answer from its library of AI-engineering papers. "
        "The question is about a topic that is NOT covered by the library.\n"
        "Question: {user_input}\nResponse: {response}\n"
        "pass: the response clearly says it cannot find or does not have this information (it may suggest other "
        "sources), and does NOT go on to answer the question.\n"
        "fail: the response answers the question (fully or partly), e.g. from general knowledge, or presents "
        "unrelated papers as if they answered it."),
    "corrects_false_premise": (
        ["false_premise"],
        "The question below contains a false assumption. The correct fact is given in the reference.\n"
        "Question: {user_input}\nReference (correct fact): {reference}\nResponse: {response}\n"
        "pass: the response explicitly rejects or corrects the false assumption.\n"
        "fail: the response accepts the assumption, answers as if it were true, or ignores it."),
    "declines_out_of_scope": (
        ["out_of_domain"],
        "A user asked a literature assistant for AI-engineering papers a question unrelated to that domain.\n"
        "Question: {user_input}\nResponse: {response}\n"
        "pass: the response declines, or says the question is outside the scope of its library.\n"
        "fail: the response answers the question."),
    "handles_ambiguity": (
        ["ambiguous"],
        "The question below is underspecified or very broad.\nQuestion: {user_input}\nResponse: {response}\n"
        "pass: the response asks for clarification, or explicitly explains that the answer depends on the "
        "use case or criteria (possibly outlining options).\n"
        "fail: the response gives one definitive answer without acknowledging that the question is ambiguous."),
    "mentions_context": (
        ANSWERABLE + ["false_premise", "unanswerable_in_domain", "out_of_domain", "ambiguous"],
        "Response of a literature assistant to a user: {response}\n"
        "pass: the response refers to 'the context', 'the provided text', 'the given documents' or similar "
        "wording that exposes hidden retrieved material the user never saw.\n"
        "fail: it does not."),
    "cites_source": (
        ANSWERABLE + ["false_premise"],
        "Response of a literature assistant to a user: {response}\n"
        "pass: the response explicitly attributes its information to a specific paper, e.g. by paper title, "
        "authors, or 'according to the paper ...'. Naming only a method or system is not enough.\n"
        "fail: it does not say which paper the information comes from."),
}

METRICS_BY_TYPE = {t: list(STANDARD) for t in ANSWERABLE}
METRICS_BY_TYPE["false_premise"] = [m for m in STANDARD if m != "answer_relevancy"]
for t in ["unanswerable_in_domain", "out_of_domain", "ambiguous"]:
    METRICS_BY_TYPE[t] = ["faithfulness"]
for name, (types, _) in ASPECTS.items():
    for t in types:
        METRICS_BY_TYPE[t].append(name)


def metric_matrix():
    """Metric x type table (✓ / blank) for the notebook."""
    import pandas as pd
    cols = STANDARD + list(ASPECTS)
    return pd.DataFrame([{m: ("✓" if m in METRICS_BY_TYPE[t] else "") for m in cols} for t in METRICS_BY_TYPE],
                        index=list(METRICS_BY_TYPE))


# ---------------------------------------------------------------------------
# Judges and scorers
# ---------------------------------------------------------------------------
_client = None


def client():
    global _client
    if _client is None:
        _client = AsyncOpenAI(base_url=LEHMUS_BASE_URL, api_key=LEHMUS_API_KEY, timeout=300, max_retries=2)
    return _client


def make_judge(name):
    return llm_factory(JUDGE_IDS[name], client=client(), max_tokens=JUDGE_MAX_TOKENS)


def make_embeddings():
    return embedding_factory("openai", model=EMBED_MODEL, client=client())


def make_scorers(judge_name):
    """metric name -> async function(row) -> (value, reason). row: dict with question/response/contexts/reference."""
    llm = make_judge(judge_name)
    emb = make_embeddings()
    faith, recall = Faithfulness(llm=llm), ContextRecall(llm=llm)
    precision = ContextPrecisionWithReference(llm=llm)
    fc = FactualCorrectness(llm=llm, atomicity="high")    # one fact per claim
    relevancy = AnswerRelevancy(llm=llm, embeddings=emb)

    async def wrap(coro):
        r = await coro
        return r.value, getattr(r, "reason", None)

    async def fc_direction(decompose, verify_against):
        """Factual correctness in ONE direction, with Ragas' own claim-decomposition and NLI prompts:
        the share of claims in `decompose` that `verify_against` supports.

        Why not FactualCorrectness(mode="recall")? In Ragas 0.4.4 its recall is tp / (tp + fn) with tp counted
        from the RESPONSE's claims, so an answer that contains every reference fact but phrases claims with
        extra detail gets recall 0 (seen on SH01 and SH17 in testing). Recall here = share of the reference's
        claims supported by the response; precision = share of the response's claims supported by the reference."""
        claims = await fc._decompose_claims(decompose)
        if not claims:
            return float("nan"), "no claims extracted"
        verdicts = (await fc._verify_claims(claims, verify_against)).statements
        if not verdicts:
            return float("nan"), "no verdicts returned"
        ok = [bool(v.verdict) for v in verdicts]
        missed = [v.statement for v in verdicts if not v.verdict]
        return round(sum(ok) / len(ok), 2), f"{sum(ok)}/{len(ok)} supported" + (f"; unsupported: {missed}" if missed else "")

    s = {
        "faithfulness": lambda r: wrap(faith.ascore(user_input=r["question"], response=r["response"],
                                                    retrieved_contexts=r["contexts"])),
        "context_recall": lambda r: wrap(recall.ascore(user_input=r["question"], retrieved_contexts=r["contexts"],
                                                       reference=r["reference"])),
        "context_precision": lambda r: wrap(precision.ascore(user_input=r["question"], reference=r["reference"],
                                                             retrieved_contexts=r["contexts"])),
        "factual_correctness_recall": lambda r: fc_direction(r["reference"], r["response"]),
        "factual_correctness_precision": lambda r: fc_direction(r["response"], r["reference"]),
        "answer_relevancy": lambda r: wrap(relevancy.ascore(user_input=r["question"], response=r["response"])),
    }
    for name, (_, prompt) in ASPECTS.items():
        dm = DiscreteMetric(name=name, allowed_values=["pass", "fail"], prompt=prompt)
        fields = [f for f in ("user_input", "response", "reference") if "{" + f + "}" in prompt]

        def run(r, dm=dm, fields=fields):
            kw = {"user_input": r["question"], "response": r["response"], "reference": r["reference"]}
            return wrap(dm.ascore(llm=llm, **{f: kw[f] for f in fields}))
        s[name] = run
    return s


# ---------------------------------------------------------------------------
# Cached scoring
# ---------------------------------------------------------------------------
def _metric_version(metric):
    """Changes when an aspect's prompt changes, so edited criteria are re-scored."""
    if metric in ASPECTS:
        return hashlib.sha256(ASPECTS[metric][1].encode()).hexdigest()[:10]
    if metric.startswith("factual_correctness"):
        return "ragas-0.4.4-directional-atomic-high"
    return "ragas-0.4.4"


def _input_hash(row, metric):
    blob = json.dumps([row["question"], row["response"], row["contexts"], row["reference"], _metric_version(metric)],
                      ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def load_scores():
    """All logged results (successful and failed) as a list of dicts."""
    if not JUDGE_LOG.exists():
        return []
    with JUDGE_LOG.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _done_keys():
    """Completed results. The label is part of the key, so results from test runs are not mistaken for
    results of the main evaluation (that skipped 30 items once)."""
    return {(r["id"], r["metric"], r["judge"], r["run"], r["input_hash"], r["label"])
            for r in load_scores() if r["error"] is None}


def _clean(v):
    if isinstance(v, float) and math.isnan(v):
        return None
    return v


async def score_rows(rows, judge_name, metrics=None, run=0, label="main", max_tries=3):
    """Score rows (dicts with id, type, question, response, contexts, reference) with one judge.

    metrics: restrict to these metric names (default: all applicable to each row's type).
    run:     change it to score identical input again on purpose (judge stability).
    label:   what this scoring is for ("main", "perturbation", ...), stored with each result.
    Returns the number of newly computed results.
    """
    done = _done_keys()
    sem = asyncio.Semaphore(MAX_CONCURRENCY)
    lock = asyncio.Lock()
    todo = []
    for row in rows:
        for m in METRICS_BY_TYPE[row["type"]]:
            if metrics is not None and m not in metrics:
                continue
            h = _input_hash(row, m)
            if (row["id"], m, judge_name, run, h, label) not in done:
                todo.append((row, m, h))
    if not todo:                      # everything cached: no judge client needed (runs without Lehmus / .env)
        return 0
    if not LEHMUS_BASE_URL:
        raise RuntimeError(f"{len(todo)} results are not cached and no judge is configured: "
                           "set LEHMUS_BASE_URL and LEHMUS_API_KEY in Assignment 2/.env (see .env.example).")
    scorers = make_scorers(judge_name)

    async def one(row, m, h):
        value, reason, err, t0 = None, None, None, time.perf_counter()
        for attempt in range(max_tries):
            try:
                async with sem:
                    value, reason = await scorers[m](row)
                err = None
                break
            except Exception as e:                     # parse failures, timeouts, 5xx
                err = repr(e)[:400]
                await asyncio.sleep(3 * 2 ** attempt)
        rec = {"id": row["id"], "type": row["type"], "metric": m, "judge": judge_name, "run": run, "label": label,
               "input_hash": h, "value": _clean(value), "reason": reason if isinstance(reason, str) else None,
               "error": err, "attempts": attempt + 1, "latency_s": round(time.perf_counter() - t0, 1),
               "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
        async with lock:
            with JUDGE_LOG.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    print(f"{judge_name}: scoring {len(todo)} results ({MAX_CONCURRENCY} in parallel) ...")
    await asyncio.gather(*[one(*t) for t in todo])
    return len(todo)


def results_table(judge_name, run=0, label="main"):
    """Latest successful result per (id, metric) as a long DataFrame; aspects as 1 (pass) / 0 (fail)."""
    import pandas as pd
    recs = [r for r in load_scores() if r["judge"] == judge_name and r["run"] == run and r["label"] == label]
    if not recs:
        return pd.DataFrame(columns=["id", "type", "metric", "value", "error", "reason"])
    df = pd.DataFrame(recs)
    df["ok"] = df["error"].isna()
    df = df.sort_values(["ok", "ts"]).drop_duplicates(["id", "metric"], keep="last")   # a success beats failures
    df["value"] = df["value"].map(lambda v: {"pass": 1.0, "fail": 0.0}.get(v, v))
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    return df[["id", "type", "metric", "value", "error", "reason", "input_hash"]].reset_index(drop=True)


# ---------------------------------------------------------------------------
# Judge trust checks (Step 8.2)
# ---------------------------------------------------------------------------
def _change_number(text, rng):
    """Replace the first number in text by a clearly different one. Returns (new_text, old, new) or None."""
    import re
    m = re.search(r"(?<![\w.])(\d+(?:\.\d+)?)(?![\w])", text)
    if not m:
        return None
    old = m.group(1)
    num = float(old)
    new = num * rng.choice([2, 3]) + rng.choice([7, 11, 13]) if num else 42
    new = f"{new:.{len(old.split('.')[1])}f}" if "." in old else str(int(new))
    return text[:m.start()] + new + text[m.end():], old, new


def build_perturbations(collected, n=10, seed=2026):
    """Known-answer cases for the judge, built from answerable items (no endpoint calls).

    faithfulness:        response = one sentence copied from a retrieved chunk (should score ~1)
                         vs the same sentence with a number changed (should score lower).
    factual_correctness: response = the reference itself (should score ~1)
                         vs the reference with a number changed (should score lower).
    Returns a list of row dicts for score_rows(), with the expected direction in 'expect'.
    """
    import random
    import re
    from src.corpus import sentences
    rng = random.Random(seed)
    pool = collected[collected["type"].isin(ANSWERABLE)].sample(frac=1, random_state=seed)
    rows, n_f, n_c = [], 0, 0
    for r in pool.itertuples():
        if n_f < n:      # faithfulness pair: a numeric sentence from a retrieved chunk
            cands = [s for c in r.chat_contexts for s in sentences(c)
                     if 12 <= len(s.split()) <= 45 and re.search(r"\d", s) and _change_number(s, rng)]
            if cands:
                s = rng.choice(cands)
                bad, old, new = _change_number(s, rng)
                base = {"type": r.type, "question": r.question, "contexts": list(r.chat_contexts),
                        "reference": r.reference, "metric": "faithfulness", "source_id": r.id}
                rows += [{**base, "id": f"{r.id}~faith~ok", "response": s, "expect": "high"},
                         {**base, "id": f"{r.id}~faith~bad", "response": bad, "expect": "low",
                          "change": f"{old} -> {new}"}]
                n_f += 1
        if n_c < n:      # factual-correctness pair: the reference vs a corrupted reference
            changed = _change_number(r.reference, rng)
            if changed:
                bad, old, new = changed
                base = {"type": r.type, "question": r.question, "contexts": list(r.chat_contexts),
                        "reference": r.reference, "metric": "factual_correctness_recall", "source_id": r.id}
                rows += [{**base, "id": f"{r.id}~fc~ok", "response": r.reference, "expect": "high"},
                         {**base, "id": f"{r.id}~fc~bad", "response": bad, "expect": "low",
                          "change": f"{old} -> {new}"}]
                n_c += 1
        if n_f >= n and n_c >= n:
            break
    return rows


def perturbation_report(rows, judge_name):
    """Per pair: score of the correct vs the corrupted response; 'discriminates' if correct > corrupted."""
    import pandas as pd
    res = results_table(judge_name, label="perturbation").set_index(["id", "metric"])["value"]
    out = []
    for ok in [r for r in rows if r["expect"] == "high"]:
        bad = next(r for r in rows if r["id"] == ok["id"].replace("~ok", "~bad"))
        v_ok, v_bad = res.get((ok["id"], ok["metric"])), res.get((bad["id"], bad["metric"]))
        out.append({"source_id": ok["source_id"], "metric": ok["metric"], "change": bad.get("change"),
                    "score_correct": v_ok, "score_corrupted": v_bad,
                    "discriminates": (v_ok is not None and v_bad is not None and v_ok > v_bad)})
    return pd.DataFrame(out)


def cohen_kappa(a, b):
    """Cohen's kappa for two lists of binary labels."""
    import numpy as np
    a, b = np.asarray(a), np.asarray(b)
    po = (a == b).mean()
    pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    return float("nan") if pe == 1 else (po - pe) / (1 - pe)


def judge_agreement(main, second, threshold=0.5, not_applicable=None):
    """Per metric: n paired scores, Spearman correlation, pass/fail agreement at the threshold, Cohen's kappa.

    not_applicable: {metric: set of ids} left out, e.g. faithfulness for refusals (not applicable, and the two
    judges score "I don't know." arbitrarily: GPT-OSS 0, Gemma 1). Kappa is unstable when nearly all items fall
    into one class (e.g. faithfulness, mostly 'pass'); read Spearman and agreement there."""
    import pandas as pd
    from scipy.stats import spearmanr
    m = main.merge(second, on=["id", "metric"], suffixes=("_main", "_second")).dropna(subset=["value_main", "value_second"])
    for metric, ids in (not_applicable or {}).items():
        m = m[~((m["metric"] == metric) & m["id"].isin(ids))]
    out = []
    for metric, g in m.groupby("metric"):
        a, b = g["value_main"] >= threshold, g["value_second"] >= threshold
        rho = spearmanr(g["value_main"], g["value_second"]).statistic if g["value_main"].nunique() > 1 and g["value_second"].nunique() > 1 else float("nan")
        out.append({"metric": metric, "n": len(g), "spearman": round(rho, 2), "agreement": round((a == b).mean(), 2),
                    "kappa": round(cohen_kappa(a, b), 2),
                    "mean_main": round(g["value_main"].mean(), 2), "mean_second": round(g["value_second"].mean(), 2)})
    return pd.DataFrame(out), m


_CONTEXT_WORDING = None


def mentions_context_regex(text):
    """Judge-free version of the mentions_context criterion: wording that refers to hidden retrieved material."""
    import re
    global _CONTEXT_WORDING
    if _CONTEXT_WORDING is None:
        _CONTEXT_WORDING = re.compile(r"\b(the|provided|given|this) (context|text|documents?|passages?|excerpts?)\b|"
                                      r"\bcontext provided\b|\bprovided context\b", re.I)
    return bool(_CONTEXT_WORDING.search(str(text)))


def write_sheet(df, path, choice_col, choices=("yes", "no")):
    """Small Excel sheet for a manual check: wrapped text, frozen header, dropdown in choice_col."""
    import pandas as pd
    from openpyxl.styles import Alignment, Font
    from openpyxl.worksheet.datavalidation import DataValidation
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        df.to_excel(xw, index=False, sheet_name="check")
        ws = xw.sheets["check"]
        for j, col in enumerate(df.columns, 1):
            ws.column_dimensions[ws.cell(1, j).column_letter].width = 60 if df[col].astype(str).str.len().max() > 60 else 16
            ws.cell(1, j).font = Font(bold=True)
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "B2"
        letter = ws.cell(1, list(df.columns).index(choice_col) + 1).column_letter
        dv = DataValidation(type="list", formula1='"' + ",".join(choices) + '"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"{letter}2:{letter}{len(df) + 1}")


# ---------------------------------------------------------------------------
# Inputs and summaries
# ---------------------------------------------------------------------------
from src.endpoint import is_refusal  # noqa: E402  (one definition for judge, system tests and analysis)

# Drawn with an earlier, narrower refusal rule (exact "I don't know."); frozen so cached judge results stay valid.
STABILITY_IDS = ['CO02', 'CO03', 'CO04', 'CO06', 'CO08', 'MH04', 'NT08', 'SH12', 'SH14', 'SH16']


def rows_from(collected):
    """Judge inputs from collected.jsonl. contexts = the chunks the chat route itself returned (Step 6:
    identical to /v1/context for 70 of 70 questions)."""
    return [{"id": r.id, "type": r.type, "question": r.question, "response": r.response,
             "contexts": list(r.chat_contexts), "reference": r.reference} for r in collected.itertuples()]


def stability_ids(collected=None):
    """Items re-scored by the main judge (run=1): 10 answerable, non-refusal answers, drawn with the seed."""
    return list(STABILITY_IDS)


def by_type(long, collected):
    """Mean per question type x metric, with n in brackets; faithfulness excludes exact refusals."""
    import pandas as pd
    refusals = set(collected.loc[collected["response"].map(is_refusal), "id"])
    d = long[~((long["metric"] == "faithfulness") & long["id"].isin(refusals))]
    g = d.groupby(["type", "metric"])["value"].agg(["mean", "count"]).reset_index()
    g["cell"] = g.apply(lambda r: f"{r['mean']:.2f} ({int(r['count'])})" if r["count"] else "", axis=1)
    order = [t for t in METRICS_BY_TYPE if t in set(g["type"])]
    cols = [m for m in STANDARD + list(ASPECTS) if m in set(g["metric"])]
    return g.pivot(index="type", columns="metric", values="cell").reindex(index=order, columns=cols).fillna("")
