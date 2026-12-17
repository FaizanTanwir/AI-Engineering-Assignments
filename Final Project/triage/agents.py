"""Builds the six agents. Each one: a model client for its role, its instructions,
its JSON schema, today's date, and (for three reviewers) its tools."""
from __future__ import annotations

from dataclasses import dataclass

from agent_framework import Agent

from . import config, prompts
from .models import (FeasibilityReview, GateVerdict, ResponsibleAIReview, TriageMemo,
                     UseCaseBrief, ValueReview)
from .structured import schema_block
from .tools import estimate_value, search_guidance


@dataclass
class Spec:
    name: str
    role: str                 # which model: guard | worker | chair
    instructions: str
    output: type
    tools: tuple = ()


# One place that states every agent's role; it maps onto the agents table (PPTX).
SPECS = {
    "gatekeeper": Spec("gatekeeper", "guard", prompts.GATEKEEPER, GateVerdict),
    "intake": Spec("intake_analyst", "worker", prompts.INTAKE, UseCaseBrief),
    "value": Spec("value_reviewer", "worker", prompts.VALUE, ValueReview, (estimate_value,)),
    "feasibility": Spec("feasibility_reviewer", "worker", prompts.FEASIBILITY, FeasibilityReview,
                        (search_guidance,)),
    "responsible_ai": Spec("responsible_ai_reviewer", "worker", prompts.RESPONSIBLE_AI,
                           ResponsibleAIReview, (search_guidance,)),
    "chair": Spec("triage_chair", "chair", prompts.CHAIR, TriageMemo),
}


def build_agents() -> dict[str, tuple[Agent, Spec]]:
    """One MAF Agent per spec. When an agent has tools, MAF runs the tool loop itself:
    the model asks for a call, MAF runs the Python function and returns the result."""
    clients = {role: config.make_client(role) for role in config.ROLES}
    agents = {}
    for key, spec in SPECS.items():
        instructions = f"{spec.instructions}\n\nToday's date: {config.today()}."
        if spec.output is not GateVerdict:          # the guard model gets the short JSON format only
            instructions += "\n\n" + schema_block(spec.output)
        agents[key] = (Agent(client=clients[spec.role], name=spec.name, instructions=instructions,
                             tools=list(spec.tools) or None,
                             default_options=config.default_options() or None), spec)
    return agents
