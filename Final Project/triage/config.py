"""Settings and model clients. The only module that reads endpoints and keys.

Any OpenAI-compatible server works: Lehmus AI (university network or VPN),
a local Ollama server, or the offline fake model used in the tests.
"""
from __future__ import annotations

import os
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parents[1]
# The project's own .env, wherever the program is started from.
# Real environment variables win over the file (override=False).
load_dotenv(PROJECT_DIR / ".env", override=False)

ROLES = ("guard", "worker", "chair")


def env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    return value if value not in (None, "") else default


def model_for(role: str) -> str:
    """The model id for one role.

    The chair may use a stronger model than the workers (Lecture 4, advisory
    pattern); the gatekeeper uses a dedicated guardrail model. Guard and chair
    fall back to the worker model when not set.
    """
    if role not in ROLES:
        raise ValueError(f"Unknown role {role!r}; expected one of {ROLES}.")
    worker = env("WORKER_MODEL")
    if not worker:
        raise RuntimeError("WORKER_MODEL is not set. Copy .env.example to .env and fill it in.")
    return {
        "guard": env("GUARD_MODEL", worker),
        "worker": worker,
        "chair": env("CHAIR_MODEL", worker),
    }[role]


def api_style() -> str:
    style = env("LLM_API", "responses")
    if style not in ("responses", "chat_completions"):
        raise RuntimeError(f"LLM_API must be 'responses' or 'chat_completions', not {style!r}.")
    return style


def make_client(role: str):
    """A Microsoft Agent Framework chat client for one role."""
    base_url, api_key = env("LLM_BASE_URL"), env("LLM_API_KEY")
    if not base_url:
        raise RuntimeError("LLM_BASE_URL is not set. Copy .env.example to .env and fill it in.")
    if api_style() == "responses":
        from agent_framework.openai import OpenAIChatClient as Client  # /v1/responses
    else:
        from agent_framework.openai import OpenAIChatCompletionClient as Client  # /v1/chat/completions
    client = Client(model=model_for(role), base_url=base_url, api_key=api_key or "none")
    # Bound the tool loop (OWASP LLM10, unbounded consumption). MAF allows 40 model
    # round trips per request by default; a reviewer needs 2-4.
    client.function_invocation_configuration["max_iterations"] = MAX_TOOL_ROUNDS
    client.function_invocation_configuration["max_function_calls"] = MAX_TOOL_CALLS
    return client


def default_options() -> dict:
    """Chat options shared by every agent (temperature 0 by default for repeatable runs).

    On the responses API, MAF by default lets the server keep the conversation
    and continues it with previous_response_id. Lehmus does not support that
    (HTTP 501, found 2026-12-17), so the whole conversation is sent each time.
    """
    options: dict = {}
    temperature = env("LLM_TEMPERATURE")
    if temperature is not None:
        options["temperature"] = float(temperature)
    # Cap every model call: a model stuck in a loop (seen with Gemma4 31B emitting
    # whitespace) then stops instead of running until the timeout.
    options["max_tokens"] = MAX_OUTPUT_TOKENS
    if api_style() == "responses":
        options["store"] = False
    return options


def today() -> str:
    """Injected into every prompt: models have no clock."""
    return date.today().isoformat()


MAX_PROPOSAL_CHARS = int(env("MAX_PROPOSAL_CHARS", "6000"))
MAX_OUTPUT_TOKENS = int(env("MAX_OUTPUT_TOKENS", "4000"))   # per model call
CALL_TIMEOUT_S = float(env("CALL_TIMEOUT_S", "120"))         # per agent run, tool calls included
MAX_TOOL_ROUNDS = 6   # model round trips per agent run when tools are used
MAX_TOOL_CALLS = 8    # tool executions per agent run
