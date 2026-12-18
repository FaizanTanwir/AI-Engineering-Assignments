"""The orchestration: one Microsoft Agent Framework workflow.

    proposal ─► gate ──blocked──────────────────────────────────────► finish_blocked
                  │ allowed                                            (router)
                  ▼
               intake ──insufficient───────────────────────────────► finish_refine
                  │ sufficient                                         (router)
                  ▼
               dispatch ─┬─► value_review ──────────┐
                         ├─► feasibility_review ────┼─► chair ─► human sign-off ─► output
                         └─► responsible_ai_review ─┘
                         (concurrent fan-out)      (fan-in)      (human in the loop)

Code decides the route (deterministic dispatch); agents do the judgement work.
"""
from __future__ import annotations

import json
import re
from typing import Never

from agent_framework import (Executor, WorkflowBuilder, WorkflowContext, executor, handler,
                             response_handler)

from . import config
from .agents import build_agents
from .guardrails import enforce_policy, merge_verdicts, pre_screen
from .models import (BriefReady, CallMeta, GateVerdict, ReviewDone, Screened, SignOffDecision,
                     SignOffRequest, TriageMemo, TriageResult, UseCaseBrief)
from .structured import run_structured
from .tools import knowledge_files


def _calls(ctx) -> list[dict]:
    return ctx.get_state("calls") or []


def _add_call(ctx, meta: CallMeta) -> None:
    ctx.set_state("calls", _calls(ctx) + [meta.model_dump()])


def _failed_meta(error: Exception, agent: str, model: str, warning: str) -> CallMeta:
    """The call record of a failed agent: the one StructuredCallError carries, if any."""
    meta = getattr(error, "meta", None) or CallMeta(agent=agent, model=model, latency_ms=0)
    meta.warnings.append(f"{warning}: {str(error)[:120]}")
    return meta


def _unknown_sources(sources: list[str]) -> list[str]:
    """Cited sources that are not real knowledge files. A citation such as
    'eu_ai_act.md (Article 5)' counts as the file it names."""
    known = knowledge_files()
    unknown = []
    for source in sources:
        match = re.search(r"[\w.-]+\.md", source)
        if (match.group(0) if match else source) not in known:
            unknown.append(source)
    return unknown


def grounding_warnings(key: str, payload: dict, tool_calls: list[str],
                       brief: UseCaseBrief | None = None) -> list[str]:
    """Checks in code that the reviewers used their tools and cite real files (OWASP LLM09)."""
    warnings = []
    searches = tool_calls.count("search_guidance")
    if "sources" in payload:
        if unknown := _unknown_sources(payload["sources"]):
            warnings.append(f"cited unknown sources: {unknown}")
        if searches == 0:
            warnings.append("no search_guidance call: review is not grounded")
        elif key == "responsible_ai" and searches < 2:
            warnings.append("only one search_guidance call; the instructions ask for two")
    if key == "value" and payload.get("annual_value_eur") is not None and "estimate_value" not in tool_calls:
        warnings.append("numbers reported without calling estimate_value")
    # A tool call proves the arithmetic, not the inputs: a value without the brief's volume
    # and saving means the reviewer assumed them (seen in the first live run).
    if (key == "value" and brief is not None and payload.get("annual_value_eur") is not None
            and (brief.monthly_cases is None or brief.minutes_saved_per_case is None)):
        warnings.append("value reported from assumed inputs: the brief lacks monthly_cases or "
                        "minutes_saved_per_case")
    return warnings


def review_verdicts(by_name: dict[str, dict]) -> dict[str, str]:
    """One line per reviewer for the human sign-off."""
    def line(review: dict, *keys: str) -> str:
        if "error" in review:
            return "review failed"
        return ", ".join(f"{k}={review.get(k)}" for k in keys)
    return {"value": line(by_name.get("value", {}), "verdict", "annual_value_eur", "payback_months"),
            "feasibility": line(by_name.get("feasibility", {}), "verdict", "agent_needed"),
            "responsible_ai": line(by_name.get("responsible_ai", {}), "risk_tier", "dpia_likely")}


class HumanSignOff(Executor):
    """Human in the loop: the memo is a recommendation until a person signs it off."""

    @handler
    async def ask(self, request: SignOffRequest, ctx: WorkflowContext) -> None:
        await ctx.request_info(request, SignOffDecision)

    @response_handler
    async def decided(self, original_request: SignOffRequest, response: SignOffDecision,
                      ctx: WorkflowContext[Never, TriageResult]) -> None:
        result = TriageResult.model_validate(ctx.get_state("result"))
        await ctx.yield_output(result.model_copy(update={"sign_off": response}))


def build_workflow():
    agents = build_agents()

    def agent(key):
        return agents[key][0]

    def model_name(key):
        return config.model_for(agents[key][1].role)

    # ------------------------------------------------------------- gatekeeper --
    @executor(id="gate")
    async def gate(proposal: str, ctx: WorkflowContext[Screened]) -> None:
        ctx.set_state("calls", [])
        pattern_verdict = pre_screen(proposal, config.MAX_PROPOSAL_CHARS)
        if pattern_verdict is not None:        # blocked before any model sees the text
            meta = CallMeta(agent="pattern_screen", model="none", latency_ms=0)
            await ctx.send_message(Screened(proposal=proposal, verdict=pattern_verdict, meta=meta))
            return
        try:
            model_verdict, meta = await run_structured(
                agent("gatekeeper"), f"<proposal>\n{proposal}\n</proposal>", GateVerdict,
                model_name("gatekeeper"))
        except Exception as error:             # degrade, do not fail: patterns already passed
            model_verdict = None
            meta = _failed_meta(error, "gatekeeper", model_name("gatekeeper"),
                                "guard model unavailable, pattern check only")
        await ctx.send_message(Screened(proposal=proposal, verdict=merge_verdicts(None, model_verdict), meta=meta))

    @executor(id="finish_blocked")
    async def finish_blocked(screened: Screened, ctx: WorkflowContext[Never, TriageResult]) -> None:
        _add_call(ctx, screened.meta)
        await ctx.yield_output(TriageResult(path="blocked", verdict=screened.verdict,
                                            calls=[CallMeta(**c) for c in _calls(ctx)]))

    # ----------------------------------------------------------------- intake --
    @executor(id="intake")
    async def intake(screened: Screened, ctx: WorkflowContext[BriefReady]) -> None:
        _add_call(ctx, screened.meta)
        ctx.set_state("verdict", screened.verdict.model_dump())
        # No fallback here: without a brief there is nothing to review, so a failure
        # ends the run with an error instead of an invented brief.
        brief, meta = await run_structured(
            agent("intake"), f"<proposal>\n{screened.proposal}\n</proposal>", UseCaseBrief,
            model_name("intake"))
        _add_call(ctx, meta)
        ctx.set_state("brief", brief.model_dump())
        await ctx.send_message(BriefReady(proposal=screened.proposal, brief=brief, meta=[meta]))

    @executor(id="finish_refine")
    async def finish_refine(ready: BriefReady, ctx: WorkflowContext[Never, TriageResult]) -> None:
        await ctx.yield_output(TriageResult(
            path="needs_refinement", verdict=GateVerdict(**ctx.get_state("verdict")), brief=ready.brief,
            calls=[CallMeta(**c) for c in _calls(ctx)]))

    @executor(id="dispatch")
    async def dispatch(ready: BriefReady, ctx: WorkflowContext[BriefReady]) -> None:
        await ctx.send_message(ready)          # fan-out: the same brief goes to all three reviewers

    # -------------------------------------------------------------- reviewers --
    def reviewer(key: str):
        spec = agents[key][1]

        @executor(id=f"{key}_review")
        async def review(ready: BriefReady, ctx: WorkflowContext[ReviewDone]) -> None:
            prompt = "<brief>\n" + ready.brief.model_dump_json(indent=2) + "\n</brief>"
            try:
                result, meta = await run_structured(agent(key), prompt, spec.output, model_name(key))
                payload = result.model_dump()
                meta.warnings += grounding_warnings(key, payload, meta.tool_calls, ready.brief)
            except Exception as error:         # one failed reviewer must not sink the board
                payload = {"error": str(error)[:300]}
                meta = _failed_meta(error, spec.name, model_name(key), "review failed")
            # Each reviewer returns its own message; no shared mutable state (Lecture 4).
            await ctx.send_message(ReviewDone(reviewer=key, review=payload, meta=meta))
        return review

    value_review, feasibility_review, rai_review = (reviewer(k) for k in ("value", "feasibility", "responsible_ai"))

    # ------------------------------------------------------------------- chair --
    @executor(id="chair")
    async def chair(reviews: list[ReviewDone], ctx: WorkflowContext[SignOffRequest]) -> None:
        by_name = {r.reviewer: r.review for r in reviews}
        for r in reviews:
            _add_call(ctx, r.meta)
        brief = UseCaseBrief(**ctx.get_state("brief"))
        prompt = ("<brief>\n" + brief.model_dump_json(indent=2) + "\n</brief>\n\n<reviews>\n"
                  + json.dumps(by_name, indent=2) + "\n</reviews>")
        try:
            memo, meta = await run_structured(agent("chair"), prompt, TriageMemo, model_name("chair"))
        except Exception as error:
            # The reviews exist, so the human can still decide from them. The fallback
            # memo says plainly that the board made no recommendation.
            memo = TriageMemo(
                recommendation="refine_and_resubmit",
                rationale="The chair could not produce a valid memo, so the board makes no "
                          "recommendation. Decide from the attached reviews.",
                conditions=[], disagreements=[],
                next_steps=["Read the three reviews directly, or run the triage again."])
            meta = _failed_meta(error, "triage_chair", model_name("chair"), "chair failed, fallback memo")
        memo, notes = enforce_policy(memo, by_name.get("responsible_ai"), by_name.get("feasibility"))
        meta.warnings += notes
        _add_call(ctx, meta)
        result = TriageResult(path="triaged", verdict=GateVerdict(**ctx.get_state("verdict")),
                              brief=brief, reviews=by_name, memo=memo,
                              calls=[CallMeta(**c) for c in _calls(ctx)])
        ctx.set_state("result", result.model_dump())
        await ctx.send_message(SignOffRequest(title=brief.title, brief=brief,
                                              review_verdicts=review_verdicts(by_name), memo=memo))

    sign_off = HumanSignOff(id="human_sign_off")

    return (
        WorkflowBuilder(start_executor=gate, max_iterations=20, name="use-case-triage")
        .add_edge(gate, finish_blocked, condition=lambda s: s.verdict.decision == "block")
        .add_edge(gate, intake, condition=lambda s: s.verdict.decision == "allow")
        .add_edge(intake, finish_refine, condition=lambda r: r.brief.completeness == "insufficient")
        .add_edge(intake, dispatch, condition=lambda r: r.brief.completeness == "sufficient")
        .add_fan_out_edges(dispatch, [value_review, feasibility_review, rai_review])
        .add_fan_in_edges([value_review, feasibility_review, rai_review], chair)
        .add_edge(chair, sign_off)
        .build()
    )
