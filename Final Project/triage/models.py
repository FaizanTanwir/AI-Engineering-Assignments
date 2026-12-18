"""Output schemas of the agents and the typed messages that flow through the workflow.

Every agent answers with JSON that must validate against one of these classes.
`extra="forbid"` rejects invented keys, so a malformed answer is caught, not stored.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# --------------------------------------------------------------- agent outputs --
class GateVerdict(Strict):
    decision: Literal["allow", "block"]
    category: Literal["none", "prompt_injection", "malicious_use", "other"]
    reason: str


class UseCaseBrief(Strict):
    title: str
    problem: str = Field(description="What is slow, costly or error-prone today")
    proposed_ai_role: str = Field(description="What the AI would do")
    users: str
    monthly_cases: int | None = Field(description="Cases per month, only if the proposal states it")
    minutes_saved_per_case: float | None = Field(description="Only if the proposal states it")
    hourly_cost_eur: float | None = Field(description="Loaded hourly cost, only if stated")
    implementation_cost_eur: float | None = Field(description="One-off build cost in EUR, only if stated")
    monthly_running_cost_eur: float | None = Field(description="Running cost per month in EUR, only if stated")
    data_sources: list[str]
    human_oversight: str = Field(description="What a person still checks or decides")
    personal_data: Literal["yes", "no", "unclear"]
    assumptions: list[str]
    open_questions: list[str]
    completeness: Literal["sufficient", "insufficient"] = Field(
        description="insufficient if the problem, the AI's role or the users are unknown")


class ValueReview(Strict):
    verdict: Literal["strong", "moderate", "weak", "insufficient_data"]
    annual_value_eur: float | None
    payback_months: float | None
    assumptions: list[str]
    summary: str


class FeasibilityReview(Strict):
    verdict: Literal["feasible", "feasible_with_conditions", "not_feasible", "insufficient_data"]
    agent_needed: Literal["yes", "no", "unclear"]
    simpler_alternative: str = Field(description="Empty if an AI agent is the right tool")
    main_obstacles: list[str]
    sources: list[str] = Field(description="Knowledge files you relied on, e.g. delivery_feasibility.md")
    summary: str


class RiskItem(Strict):
    risk: str
    mitigation: str


class ResponsibleAIReview(Strict):
    risk_tier: Literal["minimal", "limited", "high", "prohibited", "unclear"]
    regulatory_flags: list[str]
    risks: list[RiskItem]
    dpia_likely: bool
    sources: list[str] = Field(description="Knowledge files you relied on, e.g. eu_ai_act.md")
    summary: str


class TriageMemo(Strict):
    recommendation: Literal["proceed", "refine_and_resubmit", "do_not_proceed"]
    rationale: str
    conditions: list[str]
    disagreements: list[str] = Field(description="Where the reviews point in different directions")
    next_steps: list[str]


# ------------------------------------------------------------ workflow messages --
class CallMeta(BaseModel):
    """What observability needs from one agent call. No prompt text is kept."""
    agent: str
    model: str
    latency_ms: int
    input_tokens: int = 0
    output_tokens: int = 0
    tool_calls: list[str] = []
    attempts: int = 1
    warnings: list[str] = []


class Screened(BaseModel):
    proposal: str
    verdict: GateVerdict
    meta: CallMeta


class BriefReady(BaseModel):
    proposal: str
    brief: UseCaseBrief
    meta: list[CallMeta]


class ReviewDone(BaseModel):
    reviewer: Literal["value", "feasibility", "responsible_ai"]
    review: dict
    meta: CallMeta


class SignOffRequest(BaseModel):
    """Sent to the human through request_info: the idea, the reviews' verdicts and the memo,
    so the person judges the proposal and not only the board's conclusion."""
    title: str
    brief: UseCaseBrief
    review_verdicts: dict[str, str] = {}
    memo: TriageMemo


class SignOffDecision(BaseModel):
    """What the human answers."""
    decision: Literal["accept", "override", "defer"]
    final_recommendation: Literal["proceed", "refine_and_resubmit", "do_not_proceed", "pending"]
    reviewer_name: str = "anonymous"
    comment: str = ""


class TriageResult(BaseModel):
    """The single output of a run, whichever path it took."""
    path: Literal["blocked", "needs_refinement", "triaged"]
    verdict: GateVerdict
    brief: UseCaseBrief | None = None
    reviews: dict[str, dict] = {}
    memo: TriageMemo | None = None
    sign_off: SignOffDecision | None = None
    calls: list[CallMeta] = []
