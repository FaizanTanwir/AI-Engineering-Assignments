"""Command-line entry point.

    python run.py data/proposals/01_customer_email_triage.md          # one proposal, you sign off
    python run.py "data/proposals/*.md" --no-input                    # batch, sign-off deferred
    python run.py --text "Our support team ..."                       # proposal as text
    python run.py "data/proposals/*.md" --no-input --fake             # offline: no model, no VPN
"""
from __future__ import annotations

import argparse
import asyncio
import glob
import logging
import sys
from pathlib import Path

from triage.models import SignOffDecision, SignOffRequest, TriageResult
from triage.report import LABELS, save_run
from triage.workflow import build_workflow


def _ask(prompt: str) -> str:
    """input() that treats a closed input stream as an empty answer (defer)."""
    try:
        return input(prompt)
    except EOFError:
        return ""


def _figure(value, unit: str) -> str:
    return "not stated" if value is None else f"{value:,.0f} {unit}"


def show_proposal(request: SignOffRequest, source: str) -> None:
    """What the person must see before deciding: the idea itself, then the reviews' verdicts."""
    b = request.brief
    print(f"\n=== Proposal for sign-off: '{b.title}'  (source: {source})")
    print(f"Problem:         {b.problem}")
    print(f"What the AI does: {b.proposed_ai_role}")
    print(f"Users:           {b.users}")
    print(f"Human oversight: {b.human_oversight}")
    print(f"Personal data:   {b.personal_data}")
    print(f"Figures:         {_figure(b.monthly_cases, 'cases/month')}; saving "
          f"{_figure(b.minutes_saved_per_case, 'min/case')}; {_figure(b.hourly_cost_eur, 'EUR/h')}; "
          f"build {_figure(b.implementation_cost_eur, 'EUR')}; running {_figure(b.monthly_running_cost_eur, 'EUR/month')}")
    for question in b.open_questions:
        print("  open question:", question)
    print("\n--- Reviews")
    for name, verdict in request.review_verdicts.items():
        print(f"  {name:<15} {verdict}")


def ask_human(request: SignOffRequest, reviewer: str, source: str = "-") -> SignOffDecision:
    show_proposal(request, source)
    memo = request.memo
    print(f"\n=== Board recommendation: {LABELS[memo.recommendation]}")
    print(memo.rationale)
    for condition in memo.conditions:
        print("  condition:", condition)
    for disagreement in memo.disagreements:
        print("  disagreement:", disagreement)
    answer = _ask("\nAccept [a], override [o] or defer [d]? ").strip().lower()[:1] or "d"
    if answer == "a":
        return SignOffDecision(decision="accept", final_recommendation=memo.recommendation, reviewer_name=reviewer)
    if answer == "o":
        choice = _ask("Final recommendation [proceed / refine_and_resubmit / do_not_proceed]: ").strip()
        if choice not in ("proceed", "refine_and_resubmit", "do_not_proceed"):
            choice = "refine_and_resubmit"
        comment = _ask("Reason for the override: ").strip()
        return SignOffDecision(decision="override", final_recommendation=choice,
                               reviewer_name=reviewer, comment=comment)
    return SignOffDecision(decision="defer", final_recommendation="pending", reviewer_name=reviewer)


async def triage(text: str, interactive: bool, reviewer: str, source: str = "-") -> TriageResult:
    workflow = build_workflow()                  # a fresh workflow per proposal: no shared state
    result = await workflow.run(text)
    requests = result.get_request_info_events()
    if requests:                                 # the workflow paused for the human sign-off
        request = requests[0]
        decision = (ask_human(request.data, reviewer, source) if interactive else
                    SignOffDecision(decision="defer", final_recommendation="pending", reviewer_name=reviewer,
                                    comment="Non-interactive run: waiting for a human decision."))
        result = await workflow.run(responses={request.request_id: decision})
    outputs = result.get_outputs()
    if not outputs:
        raise RuntimeError("The workflow ended without an output.")
    return outputs[-1]


async def main() -> int:
    parser = argparse.ArgumentParser(description="AI use-case triage board (Microsoft Agent Framework)")
    parser.add_argument("files", nargs="*", help="proposal files (.md or .txt)")
    parser.add_argument("--text", help="a proposal given directly as text")
    parser.add_argument("--no-input", action="store_true", help="do not ask for sign-off; record it as pending")
    parser.add_argument("--reviewer", default="human-reviewer", help="name recorded with the sign-off")
    parser.add_argument("--out", default=None, help="folder for memos and run records (default: runs/)")
    parser.add_argument("-v", "--verbose", action="store_true", help="show workflow progress (supersteps)")
    parser.add_argument("--fake", action="store_true",
                        help="use the offline fake model (tests/fake_llm.py): checks the plumbing, judges nothing")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING, format="%(message)s")
    if args.fake:                                # set before any client is built; env wins over .env
        from tests import fake_llm
        fake_llm.activate(fake_llm.start())
        print("OFFLINE FAKE MODEL: the answers are placeholders, only routes, tools and rules are real.")

    files = [f for pattern in args.files for f in sorted(glob.glob(pattern)) or [pattern]]  # Windows shells do not expand *
    jobs = [("--text", args.text)] if args.text else [(f, Path(f).read_text(encoding="utf-8")) for f in files]
    if not jobs:
        parser.error("give at least one proposal file or --text")
    failures = 0
    for source, text in jobs:
        print(f"\n### Triage: {source}")
        try:
            result = await triage(text, interactive=not args.no_input, reviewer=args.reviewer, source=source)
        except Exception as error:               # one failed proposal must not stop a batch
            failures += 1
            print(f"FAILED: {type(error).__name__}: {str(error)[:300]}")
            continue
        folder = save_run(result, source, args.out)
        board = result.memo.recommendation if result.memo else "-"
        human = result.sign_off.final_recommendation if result.sign_off else "-"
        print(f"path={result.path} | board={board} | human={human} | calls={len(result.calls)} | saved to {folder}")
    return 1 if failures else 0


if __name__ == "__main__":
    # Memos contain characters such as the euro sign; the Windows console default (cp1252) cannot print all of them.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(asyncio.run(main()))
