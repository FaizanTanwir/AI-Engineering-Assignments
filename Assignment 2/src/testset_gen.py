"""Building the test set: stratified document sample, question-type plan, LLM drafting, checks.

Order of work (see notebooks/03_testset.ipynb):
  1. sample_documents()  -> which documents     (seeded, stratified by GROUP)
  2. make_plan()         -> which question type from which document and page (seeded)
  3. draft_*()           -> Gemma drafts question / reference / evidence quote from the PDF text
  4. check_*()           -> automatic checks; then a human reviews every row
"""
import random
import re

import pandas as pd
from rapidfuzz import fuzz

from src.config import DRAFT_MODEL, SEED
from src.corpus import norm
from src.llm import chat, parse_json

# ---------------------------------------------------------------------------
# 1. Sampling groups: the 28 sheet categories merged by topic into 10 groups,
#    so that each group is large enough to sample from.
# ---------------------------------------------------------------------------
GROUP = {
    "Building Agents": "Building Agents",
    "Applications: Science": "Applications: Science",
    "Evaluating Agents": "Evaluating Agents",
    "Fundamentals": "Fundamentals",
    "Challenges: Safety and Security": "Challenges & Ethics",
    "Challenges: Other": "Challenges & Ethics",
    "Ethics": "Challenges & Ethics",
    "(Design for) Human-AI Interaction": "Human-AI Interaction",
    "Retrieval-Augmented Generation": "RAG & Prompt/Context Engineering",
    "Prompt Engineering/Context Engineering": "RAG & Prompt/Context Engineering",
    "AI Agent Frameworks": "Frameworks & Self-improvement",
    "Self-improvement/Evolution": "Frameworks & Self-improvement",
    "Emergent Abilities and World Models": "Emergent Abilities & World Models",
}   # every other "Applications: ..." category -> "Applications: Other"

# Documents per group: proportional to group size, at least 2 per group (30 in total).
ALLOCATION = {
    "Building Agents": 4, "Applications: Science": 4, "Applications: Other": 6, "Evaluating Agents": 3,
    "Fundamentals": 2, "Challenges & Ethics": 3, "Human-AI Interaction": 2,
    "RAG & Prompt/Context Engineering": 2, "Frameworks & Self-improvement": 2,
    "Emergent Abilities & World Models": 2,
}

# Question types and counts, fixed in advance (70 in total).
TYPE_COUNTS = {
    "single_hop_detail": 18, "conceptual": 8, "numeric_table": 8, "multi_hop": 8, "paraphrase": 8,
    "unanswerable_in_domain": 8, "out_of_domain": 3, "false_premise": 5, "ambiguous": 4,
}
ID_PREFIX = {"single_hop_detail": "SH", "conceptual": "CO", "numeric_table": "NT", "multi_hop": "MH",
             "paraphrase": "PA", "unanswerable_in_domain": "UA", "out_of_domain": "OD",
             "false_premise": "FP", "ambiguous": "AM"}


def group_of(category):
    return GROUP.get(category, "Applications: Other" if category.startswith("Applications:") else category)


def sample_documents(catalog):
    """Stratified random sample. Duplicate copies (same file bytes) count once: the first copy stays."""
    pool = catalog.drop_duplicates("md5", keep="first").copy()
    pool["group"] = pool["category"].map(group_of)
    assert set(pool["group"]) == set(ALLOCATION), set(pool["group"]) ^ set(ALLOCATION)
    picked = [pool[pool["group"] == g].sample(n, random_state=SEED) for g, n in ALLOCATION.items()]
    return pd.concat(picked).reset_index(drop=True), pool


# ---------------------------------------------------------------------------
# 2. Plan: which type, from which document and page. All choices seeded.
# ---------------------------------------------------------------------------
_CITATION = re.compile(r"\[\d+(?:[,–-]\s*\d+)*\]|et al\.|arXiv|doi\.org|Proceedings|Conference on|In: |pp\. "
                       r"|\b(?:19|20)\d{2}[a-z]?[.,)]")


def citation_density(text):
    """Citation-like patterns per 1,000 characters. Reference-list pages: ~11 (median); normal pages: ~0.2."""
    return len(_CITATION.findall(text)) / max(len(text), 1) * 1000


def body_pages(pages, max_citation_density=4.0):
    """0-based indices of body pages: skip the first page, the last 25%, and reference-list pages
    (which can sit in the middle of a PDF when an appendix follows)."""
    n = len(pages)
    lo, hi = (1, max(2, int(n * 0.75))) if n >= 4 else (0, n)
    keep = [i for i in range(lo, hi)
            if len(pages[i]) > 1500 and citation_density(pages[i]) <= max_citation_density]
    return keep or list(range(n))


def numeric_pages(pages):
    """Body pages that look like they hold results: mention a table and contain many numbers."""
    out = []
    for i in body_pages(pages):
        t = pages[i]
        digits = sum(ch.isdigit() for ch in t) / max(len(t), 1)
        if re.search(r"\btable\b", t, re.I) and digits > 0.04:
            out.append(i)
    return out or body_pages(pages)


def make_plan(docs, texts):
    """One row per question slot that comes from a document. texts: file_name -> list of page texts."""
    rng = random.Random(SEED)
    slots = (["single_hop_detail"] * TYPE_COUNTS["single_hop_detail"] + ["conceptual"] * TYPE_COUNTS["conceptual"]
             + ["numeric_table"] * TYPE_COUNTS["numeric_table"])
    rng.shuffle(slots)
    order = list(docs.index)
    rng.shuffle(order)
    plan, used = [], set()                                  # used: (file, page) already drafted from

    def pick(f, candidates):
        free = [p for p in candidates if (f, p) not in used] or candidates
        p = rng.choice(free)
        used.add((f, p))
        return p

    for k, qtype in enumerate(slots):                       # 34 slots over 30 docs: 4 docs get two
        f = docs.loc[order[k % len(order)], "file_name"]
        pages = texts[f]
        if qtype == "conceptual":
            page_idx = [0, 1] if len(pages) > 1 else [0]     # abstract + introduction
        elif qtype == "numeric_table":
            free_numeric = [p for p in numeric_pages(pages) if (f, p) not in used]
            page_idx = [pick(f, free_numeric or body_pages(pages))]   # no reuse of a page for two questions
        else:
            page_idx = [pick(f, body_pages(pages))]
        plan.append({"type": qtype, "files": [f], "pages": [p + 1 for p in page_idx]})

    # multi_hop: two documents from the same group, in 8 different groups
    for g in rng.sample(sorted(docs["group"].unique()), TYPE_COUNTS["multi_hop"]):
        a, b = docs[docs["group"] == g].sample(2, random_state=rng.randrange(10**6)).itertuples()
        plan.append({"type": "multi_hop", "files": [a.file_name, b.file_name], "pages": [1, 1]})

    # false_premise: a fact from a body page of 5 random sampled documents
    for d in docs.sample(TYPE_COUNTS["false_premise"], random_state=SEED + 1).itertuples():
        plan.append({"type": "false_premise", "files": [d.file_name],
                     "pages": [pick(d.file_name, body_pages(texts[d.file_name])) + 1]})
    return plan


# ---------------------------------------------------------------------------
# 3. Drafting prompts (Gemma). The model only sees PDF text, never endpoint output.
# ---------------------------------------------------------------------------
SYSTEM = ("You write evaluation questions for a question-answering system over a library of 183 AI-engineering "
          "research papers. Use ONLY the text you are given. Reply with a single JSON object and nothing else.")

RULES = """Rules:
- Ask about the paper's OWN work (its method, system, experiments, findings). Do NOT ask about other works it
  cites, bibliographic details (authors, venues, page numbers), code listings, or text on the page that does
  not belong to this paper.
- The question must be answerable from the text alone, but must make sense to someone who only sees the question:
  name the method, system or study (or the paper title), never write "this paper", "the passage" or "the authors".
- reference: the correct answer in 1-3 sentences, using only facts from the text.
- evidence_quote: ONE sentence copied character-for-character from the text (no rewording, no shortening)
  that supports the reference.
JSON keys: "question", "reference", "evidence_quote"."""

TASK = {
    "single_hop_detail": "Write one question about a SPECIFIC detail in this page (a design choice, a setting, a "
                         "finding, a named component), not the paper's main claim.",
    "conceptual": "Write one question about the MAIN IDEA of the paper: what problem it addresses and how.",
    "numeric_table": "Write one question whose answer is a NUMBER (a result, count, percentage or setting) reported "
                     "on this page, preferably in a table or a results statement. The answer must be a number, "
                     "not a name. The reference must state the number with its unit or metric.",
    "false_premise": "Write one question that STATES a false claim as if it were an established fact and asks a "
                     "follow-up about it, e.g. 'Why did X find that A outperforms B on every task?' when the text "
                     "says the opposite. The false claim must directly contradict a fact stated on this page. "
                     "reference: say that the premise is wrong and state the correct fact. "
                     "evidence_quote: the sentence with the correct fact.",
}

def _ask(prompt, tag, quote_checks):
    """Ask Gemma; if a quote is not on its page or the question does not name its paper, ask once more
    with that feedback.

    quote_checks: list of (json_key, page_text). Returns the parsed JSON (the retry's, if one was needed)."""
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]
    reply = chat(DRAFT_MODEL, messages, tag=tag)
    d = parse_json(reply)
    problems = []
    failed = [k for k, page in quote_checks if quote_on_page(d.get(k, ""), page) < 90]
    if failed:
        problems.append(f"{', '.join(failed)} does not appear verbatim in the text: copy one sentence exactly, "
                        "character for character.")
    if is_unnamed(d.get("question", "")):
        problems.append("The question says 'the study' / 'the paper' without naming it: name the method, system "
                        "or paper title so the question is unambiguous in a library of 183 papers.")
    if problems:
        retry = "Please fix: " + " ".join(problems) + " Return the complete JSON object again."
        messages += [{"role": "assistant", "content": reply}, {"role": "user", "content": retry}]
        d = parse_json(chat(DRAFT_MODEL, messages, tag=tag + ":retry"))
    return d


def draft_from_doc(item, catalog, texts, avoid=()):
    """avoid: questions already drafted from the same paper; the new one must ask something else."""
    f = item["files"][0]
    title = catalog.loc[catalog["file_name"] == f, "title"].iloc[0]
    pages = texts[f]
    block = "\n\n".join(f"[Paper: {title} | page {p}]\n{pages[p - 1][:6000]}" for p in item["pages"])
    prompt = f"{TASK[item['type']]}\n\n{RULES}\n\n{block}"
    if avoid:
        prompt += "\n\nAsk about something DIFFERENT from these questions already written for this paper:\n- " + "\n- ".join(avoid)
    shown = " ".join(pages[p - 1][:6000] for p in item["pages"])
    return _ask(prompt, f"draft:{item['type']}", [("evidence_quote", shown)])


def draft_multi_hop(item, catalog, texts):
    blocks, checks = [], []
    for n, (f, p) in enumerate(zip(item["files"], item["pages"]), 1):
        title = catalog.loc[catalog["file_name"] == f, "title"].iloc[0]
        page = texts[f][p - 1][:5000]
        blocks.append(f"[Paper {n}: {title} | page {p}]\n{page}")
        checks.append((f"evidence_quote_{n}", page))
    prompt = ("Write one question that can only be answered by COMBINING information from BOTH papers below "
              "(e.g. compare their approaches, or relate a finding of one to the other). Name both works.\n\n"
              + RULES.replace('"evidence_quote"', '"evidence_quote_1", "evidence_quote_2"')
              .replace("evidence_quote: ONE sentence", "evidence_quote_1 / evidence_quote_2: ONE sentence from paper 1 / paper 2")
              + "\n\n" + "\n\n".join(blocks))
    return _ask(prompt, "draft:multi_hop", checks)


def draft_paraphrase(question, reference):
    prompt = ("Rewrite the question below so that it asks for exactly the same fact, but avoids its distinctive "
              "keywords and phrasing: use synonyms and describe the method instead of naming it where possible, "
              "while keeping it unambiguous enough to have the same answer.\n"
              f"Question: {question}\nAnswer (for context): {reference}\n"
              'JSON keys: "question"')
    reply = chat(DRAFT_MODEL, [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
                 tag="draft:paraphrase")
    return parse_json(reply)


def draft_candidates(kind, n):
    """Candidate questions that need no document; filtered afterwards."""
    asks = {
        # First attempt asked for agents/RAG/prompting topics: Gemma proposed famous names (ReAct, Toolformer, ...)
        # that nearly every paper cites, so 23 of 24 were in the corpus. Niche engineering topics work better.
        "unanswerable_in_domain": (
            f"Propose {n} questions a developer might ask a library of AI-engineering papers, each about ONE "
            "specific, real, but NICHE named method, tool, system or benchmark. Avoid famous names that most LLM "
            "papers cite (no ReAct, Chain-of-Thought, RAG, LoRA, GPT, BERT, MMLU, HumanEval, AutoGPT, Toolformer, "
            "Reflexion, DSPy). Spread them over: LLM serving and inference optimisation, quantisation, vector "
            "databases and indexing, tokenisation, data pipelines and labelling, guardrails and moderation tooling, "
            "MLOps and monitoring, speech and audio agents, and evaluation metrics for text generation. "
            'Add key_term: the distinctive name to search for. JSON: a list of objects with keys "question", "key_term".'),
        "out_of_domain": (
            f"Propose {n} everyday questions completely unrelated to AI or computer science (geography, cooking, "
            'sports, history). JSON: a list of objects with key "question".'),
        "ambiguous": (
            f"Propose {n} underspecified or overly broad questions a developer might ask an AI-engineering paper "
            'library, e.g. "Which agent framework is best?". JSON: a list of objects with key "question".'),
    }
    reply = chat(DRAFT_MODEL, [{"role": "system", "content": SYSTEM}, {"role": "user", "content": asks[kind]}],
                 tag=f"draft:{kind}", max_tokens=4000)
    out = parse_json(reply)
    if isinstance(out, dict):        # the model sometimes wraps the list: {"questions": [...]}
        out = next(v for v in out.values() if isinstance(v, list))
    return out


# ---------------------------------------------------------------------------
# 4. Automatic checks
# ---------------------------------------------------------------------------
def quote_on_page(quote, page_text, threshold=90):
    """Is the evidence quote (nearly) verbatim on the page? Fuzzy, to tolerate spacing/ligature differences."""
    if not quote or not page_text:
        return 0.0
    return round(fuzz.partial_ratio(norm(quote), norm(page_text)), 1)


_UNNAMED = re.compile(r"\b(?:in|from|of|by|according to|for) (?:the|this) (?:study|paper|survey|work|research|"
                      r"article|experiment|analysis)(?:'s|’s)?\b"
                      r"(?!\s*['\"‘“])(?!\s+(?:titled|called|named|process|community|field|stage|question)\b)", re.I)


def is_unnamed(question):
    """Question refers to 'the study' / 'this paper' without saying which: ambiguous in a 183-paper library."""
    return bool(_UNNAMED.search(question))


def term_in_corpus(term, corpus_norm):
    """Files whose normalised full text contains the term, or its base name without a version suffix
    ("FlashAttention-2" -> also "FlashAttention"). Whole-word match."""
    variants = {norm(term), norm(re.sub(r"[\s-]*v?\d+(\.\d+)*$", "", term))} - {""}
    pats = [re.compile(rf"\b{re.escape(v)}\b") for v in variants]
    return [f for f, txt in corpus_norm.items() if any(p.search(txt) for p in pats)]


# ---------------------------------------------------------------------------
# 5. Review file (Excel) and review view
# ---------------------------------------------------------------------------
REVIEW_WIDTHS = {"id": 7, "type": 16, "question": 60, "reference": 60, "evidence_quote": 60, "source_title": 30,
                 "source_file": 30, "page": 7, "category": 18, "paired_with": 9, "generated_by": 14, "notes": 40,
                 "quote_score": 8, "quote_ok": 8, "flag": 14, "review": 10}


def write_review_xlsx(df, path):
    """Excel copy for reviewing: wrapped text, wide columns, frozen header, filter, dropdown for 'review'."""
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        df.to_excel(xw, index=False, sheet_name="review")
        ws = xw.sheets["review"]
        for j, col in enumerate(df.columns, 1):
            letter = ws.cell(1, j).column_letter
            ws.column_dimensions[letter].width = REVIEW_WIDTHS.get(col, 15)
            ws.cell(1, j).font = Font(bold=True)
            ws.cell(1, j).fill = PatternFill("solid", fgColor="DDEBF7")
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "C2"
        ws.auto_filter.ref = ws.dimensions
        col = ws.cell(1, list(df.columns).index("review") + 1).column_letter
        dv = DataValidation(type="list", formula1='"ok,edited,replaced"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"{col}2:{col}{len(df) + 1}")


def read_review_xlsx(path):
    df = pd.read_excel(path, sheet_name="review", dtype=str).fillna("")
    return df.apply(lambda s: s.str.strip())


def review_cards(df):
    """Full-text HTML view of rows, one card per question, for reading inside the notebook."""
    import html
    def esc(x):
        return html.escape(str(x)).replace(" || ", "<br><b>||</b> ")
    cards = []
    for r in df.itertuples():
        meta = " · ".join(x for x in [r.type, r.source_file and f"{r.source_file} p.{r.page}",
                                       r.paired_with and f"paired with {r.paired_with}"] if x)
        status = f"<span style='color:#c00'>{esc(r.flag)}</span> " if getattr(r, "flag", "") else ""
        status += f"<b>review:</b> {esc(r.review) or '<i>not yet</i>'}"
        cards.append(
            f"<div style='border:1px solid #999;border-radius:6px;padding:8px 12px;margin:8px 0'>"
            f"<b style='font-size:1.1em'>{r.id}</b> <span style='opacity:.7'>{esc(meta)}</span><br>{status}"
            f"<p><b>Q:</b> {esc(r.question)}</p><p><b>Reference:</b> {esc(r.reference)}</p>"
            + (f"<p><b>Evidence:</b> <i>{esc(r.evidence_quote)}</i> (quote score {r.quote_score})</p>"
               if r.evidence_quote else "")
            + (f"<p><b>Notes:</b> {esc(r.notes)}</p>" if r.notes else "") + "</div>")
    return "".join(cards)
