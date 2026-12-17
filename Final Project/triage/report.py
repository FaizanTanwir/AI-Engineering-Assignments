"""Turns a TriageResult into a readable memo (Markdown) and a full run record (JSON)."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from .config import PROJECT_DIR
from .models import TriageResult

LABELS = {"proceed": "PROCEED", "refine_and_resubmit": "REFINE AND RESUBMIT",
          "do_not_proceed": "DO NOT PROCEED", "pending": "PENDING HUMAN DECISION"}
RUNS_DIR = PROJECT_DIR / "runs"           # git-ignored; the same place wherever run.py is started


def _items(values) -> str:
    return "\n".join(f"- {v}" for v in values) or "- none"


def _cell(text: str) -> str:
    """Table cells must not contain a bare '|' or a line break."""
    return str(text).replace("|", "\\|").replace("\n", " ")


def render_markdown(result: TriageResult, source: str) -> str:
    lines = [f"# Triage memo: {result.brief.title if result.brief else source}", "",
             f"Source: `{source}` | Path: **{result.path}** | Gate: {result.verdict.decision} "
             f"({result.verdict.category})", ""]
    if result.path == "blocked":
        lines += ["## Blocked at the gate", result.verdict.reason]
    if result.brief:
        b = result.brief
        lines += ["## Brief", f"**Problem:** {b.problem}", f"**AI role:** {b.proposed_ai_role}",
                  f"**Users:** {b.users}", f"**Human oversight:** {b.human_oversight}",
                  f"**Personal data:** {b.personal_data}", "", "**Open questions**", _items(b.open_questions)]
    if result.path == "needs_refinement":
        lines += ["", "## Not reviewed", "The brief lacks the problem, the AI's role or the users. "
                  "Answer the open questions and resubmit."]
    if result.memo:
        m = result.memo
        lines += ["", f"## Board recommendation: {LABELS[m.recommendation]}", m.rationale, "",
                  "**Conditions**", _items(m.conditions), "", "**Disagreements between reviewers**",
                  _items(m.disagreements), "", "**Next steps**", _items(m.next_steps)]
        for name, review in result.reviews.items():
            lines += ["", f"### {name.replace('_', ' ').title()} review", "```json",
                      json.dumps(review, indent=2, ensure_ascii=False), "```"]
    if result.sign_off:
        s = result.sign_off
        lines += ["", "## Human sign-off", f"Decision: **{s.decision}**, final: "
                  f"**{LABELS[s.final_recommendation]}** by {s.reviewer_name}. {s.comment}"]
    lines += ["", "## Run facts", "| agent | model | ms | tokens in/out | tools | attempts | warnings |",
              "|---|---|---|---|---|---|---|"]
    lines += [f"| {c.agent} | {c.model} | {c.latency_ms} | {c.input_tokens}/{c.output_tokens} | "
              f"{_cell(', '.join(c.tool_calls) or '-')} | {c.attempts} | {_cell('; '.join(c.warnings) or '-')} |"
              for c in result.calls]
    return "\n".join(lines) + "\n"


def save_run(result: TriageResult, source: str, out_dir: str | Path | None = None) -> Path:
    slug = re.sub(r"[^a-z0-9]+", "-", Path(source).stem.lower()).strip("-")[:40] or "proposal"
    base = Path(out_dir or RUNS_DIR) / f"{datetime.now():%Y%m%d-%H%M%S}_{slug}"
    folder, n = base, 1
    while folder.exists():                 # repeated runs within one second keep separate folders
        n += 1
        folder = base.with_name(f"{base.name}-{n}")
    folder.mkdir(parents=True)
    (folder / "record.json").write_text(result.model_dump_json(indent=2), encoding="utf-8")
    (folder / "memo.md").write_text(render_markdown(result, source), encoding="utf-8")
    return folder
