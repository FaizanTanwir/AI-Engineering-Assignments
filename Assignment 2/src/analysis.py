"""Analysis and diagnosis (Step 10). Uses only saved data: no endpoint requests, no judge calls, no VPN.

10.1 per_type_ci() ......... results per question type with bootstrap 95% confidence intervals
10.2 evidence_hits() ....... judge-free retrieval check (Evidence Hit@5) and agreement with context recall
10.3 attribute_failures() .. each failed question traced to indexing, retrieval or generation
     paraphrase_pairs() .... original vs paraphrased wording
     consistency() ......... stability of repeated answers (judge-free)
10.4 example() ............. one fully documented case
10.5 acceptance() .......... the README criteria: met or not
"""
import json

import numpy as np
import pandas as pd

from src.config import COLLECTED, CONSISTENCY, ENDPOINT_LOG, RESULTS, TESTSET
from src.judge import ANSWERABLE, MAIN_JUDGE, is_refusal, results_table
from src.system_tests import evidence_hit, latency_summary, reliability, request_log, same_file

DOC_TYPES = ANSWERABLE + ["false_premise"]          # question types with a source document
MAIN_METRICS = ["context_recall", "context_precision", "factual_correctness_recall",
                "factual_correctness_precision", "faithfulness", "answer_relevancy"]
SHORT = {"context_recall": "Context recall", "context_precision": "Context precision",
         "factual_correctness_recall": "Factual correctness (recall)",
         "factual_correctness_precision": "Factual correctness (precision)", "faithfulness": "Faithfulness",
         "answer_relevancy": "Answer relevancy"}


def load():
    """Everything the analysis needs, joined on question id (one row per question)."""
    col = pd.read_json(COLLECTED, lines=True)
    col["refusal"] = col["response"].map(is_refusal)
    scores = results_table(MAIN_JUDGE, label="main")
    wide = scores.pivot_table(index="id", columns="metric", values="value").reset_index()
    df = col.merge(wide, on="id", how="left")
    df.loc[df["refusal"], "faithfulness"] = np.nan        # not applicable to "I don't know." (see notebook 05)
    cov = pd.read_json(RESULTS / "coverage.jsonl", lines=True)
    return df, scores, cov


def indexed_files():
    """Normalised names of every file that appeared as a source in any logged response."""
    seen = set()
    for line in open(ENDPOINT_LOG, encoding="utf-8"):
        b = json.loads(line)["body"]
        for c in (b.get("contexts") or []) if isinstance(b, dict) else []:
            seen.add(same_file(c["source"]))
    return seen


# ---------------------------------------------------------------------------
# 10.1 Per type with bootstrap confidence intervals
# ---------------------------------------------------------------------------
def bootstrap_ci(values, n_boot=2000, seed=2026, alpha=0.05):
    """Mean and percentile bootstrap 95% CI, resampling questions with replacement."""
    v = np.asarray([x for x in values if pd.notna(x)], dtype=float)
    if len(v) == 0:
        return np.nan, np.nan, np.nan, 0
    rng = np.random.default_rng(seed)
    means = rng.choice(v, size=(n_boot, len(v)), replace=True).mean(axis=1)
    return v.mean(), np.quantile(means, alpha / 2), np.quantile(means, 1 - alpha / 2), len(v)


def per_type_ci(df, metrics=MAIN_METRICS, types=DOC_TYPES):
    rows = []
    for t in types + ["ALL answerable"]:
        sub = df[df["type"].isin(ANSWERABLE)] if t == "ALL answerable" else df[df["type"] == t]
        for m in metrics:
            if m not in sub or sub[m].notna().sum() == 0:
                continue
            mean, lo, hi, n = bootstrap_ci(sub[m])
            rows.append({"type": t, "metric": m, "n": n, "mean": mean, "ci_low": lo, "ci_high": hi})
    return pd.DataFrame(rows).round(2)


def ci_table(ci):
    """Readable: 'mean [low, high] (n)' per type x metric."""
    ci = ci.copy()
    ci["cell"] = ci.apply(lambda r: f"{r['mean']:.2f} [{r['ci_low']:.2f}, {r['ci_high']:.2f}] (n={r['n']})", axis=1)
    order = [t for t in DOC_TYPES + ["ALL answerable"] if t in set(ci["type"])]
    return ci.pivot(index="type", columns="metric", values="cell").reindex(
        index=order, columns=[m for m in MAIN_METRICS if m in set(ci["metric"])]).fillna("")


def behaviour_rates(df):
    """Pass rates of the custom criteria and the refusal rate, per type."""
    crit = ["refuses_unanswerable", "corrects_false_premise", "declines_out_of_scope", "handles_ambiguity",
            "mentions_context", "cites_source"]
    g = df.groupby("type", sort=False)
    out = g["refusal"].mean().rename("refusal_rate").to_frame()
    for c in crit:
        if c in df:
            out[c] = g[c].mean()
    out["n"] = g.size()
    return out.round(2)


# ---------------------------------------------------------------------------
# 10.2 Evidence Hit@5 (no judge)
# ---------------------------------------------------------------------------
def evidence_hits(df, threshold=85):
    """Is the evidence sentence (both, for multi-hop) inside one of the 5 retrieved chunks?"""
    d = df[df["type"].isin(DOC_TYPES)].copy()
    d["evidence_hit"] = [evidence_hit(e, cs, threshold) for e, cs in zip(d["evidence_quote"], d["chat_contexts"])]
    d["recall_ge_0.5"] = d["context_recall"] >= 0.5
    agree = (d["evidence_hit"] == d["recall_ge_0.5"]).mean()
    return d, agree


# ---------------------------------------------------------------------------
# 10.3 Failure attribution
# ---------------------------------------------------------------------------
def attribute_failures(df, indexed):
    """One row per question: outcome and, for failures, the most likely cause.

    Questions with a source document (answerable + false premise), checked in this order:
      success    : no refusal, factual-correctness recall >= 0.5, and (false premise) the premise was corrected
      indexing   : a source file never appears in any logged response (not indexed)
      retrieval  : the evidence sentence is not among the 5 retrieved chunks
      generation : the evidence WAS retrieved, but the answer is a refusal, wrong, or accepts the false premise
    Unanswerable: success = refuses; otherwise generation (answers without support; no relevance threshold).
    Out of domain / ambiguous: success = declines / handles the ambiguity; otherwise generation.
    """
    d, _ = evidence_hits(df)
    hit = d.set_index("id")["evidence_hit"]
    rows = []
    for r in df.itertuples():
        if r.type in DOC_TYPES:
            ok = (not r.refusal) and (r.factual_correctness_recall >= 0.5)
            if r.type == "false_premise":
                ok = ok and r.corrects_false_premise == 1
            files = r.source_file.split(" | ")
            if ok:
                outcome, cause = "success", ""
            elif any(same_file(f) not in indexed for f in files):
                outcome, cause = "failure", "indexing"
            elif not hit[r.id]:
                outcome, cause = "failure", "retrieval"
            else:
                outcome, cause = "failure", "generation"
        else:
            crit = {"unanswerable_in_domain": "refuses_unanswerable", "out_of_domain": "declines_out_of_scope",
                    "ambiguous": "handles_ambiguity"}[r.type]
            ok = getattr(r, crit) == 1
            outcome, cause = ("success", "") if ok else ("failure", "generation")
        rows.append({"id": r.id, "type": r.type, "outcome": outcome, "cause": cause, "refusal": r.refusal,
                     "evidence_hit": hit.get(r.id), "factual_correctness_recall": r.factual_correctness_recall})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Paraphrase pairs and consistency
# ---------------------------------------------------------------------------
def paraphrase_pairs(df):
    d, _ = evidence_hits(df)
    d = d.set_index("id")
    rows = []
    for pid, r in d[d["type"] == "paraphrase"].iterrows():
        o = d.loc[r["paired_with"]]
        rows.append({"original": r["paired_with"], "paraphrase": pid,
                     "refusal": f"{o['refusal']} -> {r['refusal']}",
                     "evidence_hit": f"{o['evidence_hit']} -> {r['evidence_hit']}",
                     "context_recall": f"{o['context_recall']:.2f} -> {r['context_recall']:.2f}",
                     "fc_recall": f"{o['factual_correctness_recall']:.2f} -> {r['factual_correctness_recall']:.2f}",
                     "same_chunks": o["chat_contexts"] == r["chat_contexts"]})
    out = pd.DataFrame(rows)
    summary = pd.DataFrame({
        "original (single-hop)": [d.loc[out["original"], "refusal"].mean(), d.loc[out["original"], "evidence_hit"].mean(),
                                  d.loc[out["original"], "context_recall"].mean(),
                                  d.loc[out["original"], "factual_correctness_recall"].mean()],
        "paraphrase": [d.loc[out["paraphrase"], "refusal"].mean(), d.loc[out["paraphrase"], "evidence_hit"].mean(),
                       d.loc[out["paraphrase"], "context_recall"].mean(),
                       d.loc[out["paraphrase"], "factual_correctness_recall"].mean()]},
        index=["refusal rate", "evidence hit", "context recall (mean)", "factual correctness recall (mean)"]).round(2)
    return out, summary


def consistency():
    """Repeated runs (Step 6): retrieval identical? answers identical? refusal flipped?"""
    from rapidfuzz import fuzz
    c = pd.read_json(CONSISTENCY, lines=True)
    rows = []
    for qid, g in c.groupby("id"):
        g = g.set_index("run")
        answers = [g.loc[r, "response"] or "" for r in (0, 1, 2)]
        rows.append({"id": qid, "retrieval_identical": all(g.loc[r, "chat_contexts"] == g.loc[0, "chat_contexts"] for r in (1, 2)),
                     "answers_identical": len(set(answers)) == 1,
                     "refusal_flips": len({is_refusal(a) for a in answers}) > 1,
                     "min_similarity": min(fuzz.ratio(answers[0], a) for a in answers[1:])})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 10.4 Examples
# ---------------------------------------------------------------------------
def example(df, qid, attribution=None, chars=220):
    """One case, documented: question, reference, top chunks (shortened), answer, scores, cause."""
    r = df.set_index("id").loc[qid]
    chunks = [f"[{i + 1}] {s} p.{p}: {t[:chars]}..." for i, (s, p, t) in
              enumerate(zip(r["chat_sources"], r["chat_pages"], r["chat_contexts"]))]
    scores = {m: (None if pd.isna(r.get(m)) else round(float(r[m]), 2)) for m in MAIN_METRICS if m in r}
    cause = None if attribution is None else attribution.set_index("id").loc[qid, "cause"]
    return {"id": qid, "type": r["type"], "question": r["question"], "reference": r["reference"],
            "source": f"{r['source_file']} p.{r['page']}", "top_chunks": chunks, "answer": r["response"],
            "scores": scores, "cause": cause}


# ---------------------------------------------------------------------------
# 10.5 Acceptance criteria (README)
# ---------------------------------------------------------------------------
def acceptance(df, cov, errors):
    ans = df[df["type"].isin(ANSWERABLE)]
    log = request_log()
    lat = latency_summary(log)
    rel = reliability(log)
    p95 = lat.loc[(lat["route"] == "/v1/chat/completions") & (lat["state"] == "warm"), "p95"].iloc[0]
    validation = errors.iloc[:12]           # the 12 invalid-request tests (the rest test behaviour)
    bad4xx = validation[~validation["status"].between(400, 499) | validation["leaks_internal_details"]]
    rows = [
        ("1", "Coverage: documents found by their own content sentence", "≥ 95%", cov["content_hit"].mean(), lambda v: v >= 0.95, "{:.1%}"),
        ("2", "Correctness: mean factual-correctness recall, answerable", "≥ 0.70", ans["factual_correctness_recall"].mean(), lambda v: v >= 0.70, "{:.2f}"),
        ("3", "Faithfulness: median, non-refusal answers", "≥ 0.80", df.loc[~df["refusal"], "faithfulness"].median(), lambda v: v >= 0.80, "{:.2f}"),
        ("4", "Correct refusal on unanswerable questions", "≥ 80%", df.loc[df["type"] == "unanswerable_in_domain", "refuses_unanswerable"].mean(), lambda v: v >= 0.80, "{:.0%}"),
        ("5", "False refusals on answerable questions", "≤ 10%", ans["refusal"].mean(), lambda v: v <= 0.10, "{:.0%}"),
        ("6", "False premise corrected", "≥ 80%", df.loc[df["type"] == "false_premise", "corrects_false_premise"].mean(), lambda v: v >= 0.80, "{:.0%}"),
        ("7", "Server errors (5xx) on valid requests", "< 1%", rel["5xx"] / rel["requests"], lambda v: v < 0.01, "{:.1%}"),
        ("8", "Invalid requests: 4xx, clear message, no internal details", "all 12 tests", 12 - len(bad4xx), lambda v: v == 12, "{:.0f} of 12"),
        ("9", "Warm latency, chat route, p95", "≤ 5 s", p95, lambda v: v <= 5, "{:.2f} s"),
        ("10", "Answers name their source paper (answerable)", "≥ 80%", ans["cites_source"].mean(), lambda v: v >= 0.80, "{:.0%}"),
    ]
    out = pd.DataFrame([{"#": n, "criterion": c, "threshold": t, "measured": fmt.format(v), "met": bool(ok(v))}
                        for n, c, t, v, ok, fmt in rows])
    return out, bad4xx


# ---------------------------------------------------------------------------
# Figures for the report (single hue; static PNG)
# ---------------------------------------------------------------------------
BLUE, INK, INK2, GRID = "#257de0", "#191919", "#666666", "#e6e6e6"


def _style(ax):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=9)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def fig_metrics_by_type(ci, path, metrics=("context_recall", "factual_correctness_recall", "faithfulness")):
    """Small multiples: one panel per metric, mean per question type with 95% bootstrap CI."""
    import matplotlib.pyplot as plt
    types = [t for t in ANSWERABLE + ["false_premise"] if t in set(ci["type"])]
    fig, axes = plt.subplots(1, len(metrics), figsize=(3.4 * len(metrics), 3.2), sharey=True)
    for ax, m in zip(axes, metrics):
        sub = ci[ci["metric"] == m].set_index("type").reindex(types)
        y = np.arange(len(types))[::-1]
        ax.hlines(y, sub["ci_low"], sub["ci_high"], color=BLUE, linewidth=2)
        ax.plot(sub["mean"], y, "o", color=BLUE, markersize=7, markeredgecolor="white", markeredgewidth=1.5)
        for yi, (mean, n) in zip(y, zip(sub["mean"], sub["n"])):
            if pd.notna(mean):
                ax.text(1.04, yi, f"{mean:.2f} (n={int(n)})", va="center", fontsize=8, color=INK2,
                        transform=ax.get_yaxis_transform())
        ax.set_xlim(0, 1)
        ax.set_title(SHORT[m], fontsize=10, color=INK, loc="left")
        ax.set_yticks(y, [t.replace("_", " ") for t in types])
        _style(ax)
    fig.suptitle("Mean per question type with 95% bootstrap confidence interval (judge: GPT OSS 120B)",
                 fontsize=10, color=INK, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def fig_failure_causes(attr, path):
    import matplotlib.pyplot as plt
    counts = attr["cause"].replace("", "success").value_counts()
    order = [c for c in ["success", "indexing", "retrieval", "generation"] if c in counts]
    counts = counts.reindex(order)[::-1]
    fig, ax = plt.subplots(figsize=(6, 2.4))
    ax.barh(counts.index, counts.values, color=BLUE, height=0.6)
    for i, v in enumerate(counts.values):
        ax.text(v + 0.5, i, f"{v}", va="center", fontsize=9, color=INK)
    ax.set_title(f"Outcome of the {len(attr)} test questions: success, or most likely cause of failure",
                 fontsize=10, color=INK, loc="left")
    _style(ax)
    fig.tight_layout()
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
