"""The tools the reviewer agents call.

estimate_value   deterministic arithmetic (LLMs are unreliable calculators, Lecture 3)
search_guidance  keyword retrieval (BM25) over the public-source notes in knowledge/
                 (agentic RAG: the agent decides what to look up, Lecture 2)
"""
from __future__ import annotations

import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field

KNOWLEDGE_DIR = Path(__file__).resolve().parent.parent / "knowledge"


# ------------------------------------------------------------------ calculator --
def estimate_value(
    monthly_cases: Annotated[int, Field(description="How many times per month the task happens")],
    minutes_saved_per_case: Annotated[float, Field(description="Minutes of work saved each time")],
    hourly_cost_eur: Annotated[float, Field(description="Loaded hourly cost of the people doing the task")],
    adoption_rate: Annotated[float, Field(description="Share of cases where the AI is actually used, 0-1")] = 0.7,
    implementation_cost_eur: Annotated[float, Field(description="One-off build cost; 0 if unknown")] = 0.0,
    monthly_running_cost_eur: Annotated[float, Field(description="Model, hosting and support per month")] = 0.0,
) -> dict:
    """Calculate hours saved, annual value and payback period of an AI use case."""
    if monthly_cases < 0 or minutes_saved_per_case < 0 or hourly_cost_eur < 0:
        return {"error": "Inputs must not be negative."}
    adoption = min(1.0, max(0.0, adoption_rate))
    monthly_hours = monthly_cases * minutes_saved_per_case / 60 * adoption
    monthly_value = monthly_hours * hourly_cost_eur
    net_monthly = monthly_value - monthly_running_cost_eur
    payback = round(implementation_cost_eur / net_monthly, 1) if net_monthly > 0 and implementation_cost_eur > 0 else None
    return {
        # Echo the adoption rate actually used: without it a model misreads the result
        # as covering 100% of cases when the 0.7 default was applied (seen 2026-12-17).
        "adoption_rate_used": adoption,
        "monthly_hours_saved": round(monthly_hours, 1),
        "annual_value_eur": round(monthly_value * 12, 2),
        "net_annual_value_eur": round(net_monthly * 12, 2),
        "payback_months": payback,
        "note": "payback is null when build cost is unknown or the use case never pays back",
    }


# ------------------------------------------------------------------- retrieval --
def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


@lru_cache(maxsize=1)
def _sections() -> list[dict]:
    """Every '## ' section of every knowledge file is one retrievable chunk."""
    chunks = []
    for path in sorted(KNOWLEDGE_DIR.glob("*.md")):
        for part in re.split(r"\n(?=## )", path.read_text(encoding="utf-8")):
            lines = part.strip().splitlines()
            if len(lines) < 2 or not lines[0].startswith("## "):
                continue
            chunks.append({"source": path.name, "section": lines[0][3:].strip(),
                           "text": "\n".join(lines[1:]).strip()})
    return chunks


def bm25_rank(query: str, chunks: list[dict], k1: float = 1.5, b: float = 0.75) -> list[tuple[float, dict]]:
    docs = [_tokens(c["section"] + " " + c["text"]) for c in chunks]
    avg = sum(map(len, docs)) / max(1, len(docs))
    df = Counter(term for doc in docs for term in set(doc))
    scored = []
    for chunk, doc in zip(chunks, docs):
        tf, score = Counter(doc), 0.0
        for term in set(_tokens(query)):
            if term not in tf:
                continue
            idf = math.log(1 + (len(docs) - df[term] + 0.5) / (df[term] + 0.5))
            score += idf * tf[term] * (k1 + 1) / (tf[term] + k1 * (1 - b + b * len(doc) / avg))
        scored.append((score, chunk))
    return sorted(scored, key=lambda pair: pair[0], reverse=True)


def search_guidance(
    query: Annotated[str, Field(description="Keywords, e.g. 'emotion recognition workplace' or 'automated decision human review'")],
    top_k: Annotated[int, Field(description="Number of passages to return, 1-5")] = 3,
) -> list[dict]:
    """Search study notes on the EU AI Act, GDPR, OWASP LLM Top 10, NIST AI RMF and delivery feasibility."""
    hits = [(s, c) for s, c in bm25_rank(query, _sections()) if s > 0][: max(1, min(5, top_k))]
    if not hits:
        return [{"source": "none", "section": "no match", "text": "Nothing found. Try other keywords."}]
    return [{"source": c["source"], "section": c["section"], "text": c["text"][:900], "score": round(s, 2)}
            for s, c in hits]


def knowledge_files() -> set[str]:
    return {p.name for p in KNOWLEDGE_DIR.glob("*.md")}
