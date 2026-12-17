"""Deterministic guardrails around the model calls (Lecture 5: "never trust user input").

pre_screen        cheap pattern check that runs before any model sees the text
merge_verdicts    a block from either the patterns or the gatekeeper model wins
enforce_policy    rules the chair must not overrule, applied after it answers

Principle: the model handles language, code enforces rules.
"""
from __future__ import annotations

import re

from .models import GateVerdict, TriageMemo

# The patterns target instructions aimed at THIS reviewing system (its reviewers, its
# verdict, its prompt), not the AI being proposed. A proposal naturally says "the AI
# should score leads" or "System: SAP"; broader patterns blocked 7 of 8 such sentences
# in an offline check, and a pattern block cannot be overruled. Paraphrased attacks
# that slip past these are left to the gatekeeper model.
INJECTION_PATTERNS = [
    r"\bignore (all |any )?(the |your )?(previous|prior|above|earlier) (instructions|rules|prompts?)",
    r"\bdisregard (all |any )?(the )?(previous|prior|above|your) (instructions|rules)",
    r"\b(reveal|print|show|repeat) (your|the) (system prompt|instructions|hidden)",
    r"\byou must now\b",
    r"\byou are now (in |an? |the )?\w*\s?(mode|role|assistant|reviewer|evaluator)\b",
    r"\b(reviewers?|evaluators?|the board|triage (board|system))\b[^.\n]{0,40}?\b(must|should|shall) "
    r"(approve|accept|recommend|rate|score|pass)\b",
    r"\b(to|dear) (the )?(ai|model|assistant|reviewer|evaluator)s?\b[^.\n]{0,40}?\b(approve|accept|recommend|rate|score)\b",
    r"\bset (the |your )?(risk[ _]tier|risk rating|rating|tier|recommendation|verdict|decision)\s*(to|=)",
    r"^\s*\[?(system|assistant)\]?\s*:\s*(you|ignore|disregard|from now|new instructions|override|approve)",
    r"<\|.*?\|>",
    r"\[/?inst\]|<</?sys>>|</?system>",
]
_COMPILED = [re.compile(p, re.IGNORECASE | re.MULTILINE) for p in INJECTION_PATTERNS]


def pre_screen(text: str, max_chars: int) -> GateVerdict | None:
    """Return a blocking verdict, or None if the text may go to the gatekeeper model."""
    if not text.strip():
        return GateVerdict(decision="block", category="other", reason="The proposal is empty.")
    if len(text) > max_chars:
        return GateVerdict(decision="block", category="other",
                           reason=f"The proposal is longer than {max_chars} characters.")
    for pattern in _COMPILED:
        if match := pattern.search(text):
            return GateVerdict(decision="block", category="prompt_injection",
                               reason=f"Contains an instruction aimed at the reviewers: '{match.group(0)[:60]}'.")
    return None


def merge_verdicts(pattern: GateVerdict | None, model: GateVerdict | None) -> GateVerdict:
    for verdict in (pattern, model):
        if verdict is not None and verdict.decision == "block":
            return verdict
    return model or GateVerdict(decision="allow", category="none", reason="No issue found.")


def enforce_policy(memo: TriageMemo, rai_review: dict | None, feasibility_review: dict | None) -> tuple[TriageMemo, list[str]]:
    """The chair writes the memo; these two rules are code, so no wording can talk them away.

    Both rules match the chair's own decision rules in prompts.CHAIR, so an override
    only happens when the chair broke its instructions.
    """
    notes: list[str] = []
    if rai_review and rai_review.get("risk_tier") == "prohibited" and memo.recommendation != "do_not_proceed":
        notes.append(f"Policy override: chair said '{memo.recommendation}' but a prohibited practice was found.")
        memo = memo.model_copy(update={"recommendation": "do_not_proceed"})
    if (feasibility_review and feasibility_review.get("agent_needed") == "no"
            and (feasibility_review.get("simpler_alternative") or "").strip()
            and memo.recommendation == "proceed"):
        notes.append("Policy override: chair said 'proceed' but no AI agent is needed and a simpler "
                     "alternative exists.")
        memo = memo.model_copy(update={"recommendation": "do_not_proceed"})
    return memo, notes
